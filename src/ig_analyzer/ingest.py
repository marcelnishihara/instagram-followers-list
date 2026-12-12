"""ZIP ingestion and timestamp-based identity resolution."""

from __future__ import annotations

import json
import re
import sqlite3
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .db import utc_now_iso

DEFAULT_ALIASES: dict[str, str] = {
    "poodim_sc": "poodim.sc",
}


@dataclass
class IngestStats:
    """Summary of an ingested export archive."""

    snapshot_date: str
    following_count: int
    followers_count: int
    renames_detected: int
    new_accounts: int


def extract_snapshot_date(zip_path: Path) -> str:
    """Parse YYYY-MM-DD from an Instagram export filename."""
    match = re.search(r"(\d{4}-\d{2}-\d{2})", zip_path.name)
    if not match:
        raise ValueError(f"Cannot infer snapshot date from filename: {zip_path.name}")
    return match.group(1)


def _read_zip_json(zf: zipfile.ZipFile, inner_path: str) -> object | None:
    if inner_path not in zf.namelist():
        return None
    return json.loads(zf.read(inner_path).decode("utf-8"))


def _fix_mojibake(text: str) -> str:
    """Decode Instagram's UTF-8-encoded-as-latin1 strings when applicable."""
    if not text:
        return ""
    try:
        return text.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text


def _insert_timeline_event(
    conn: sqlite3.Connection,
    event_ts: int | None,
    event_type: str,
    description: str,
    source: str,
) -> None:
    if not event_ts:
        return
    conn.execute(
        """
        INSERT OR IGNORE INTO timeline_events (event_ts, event_type, description, source)
        VALUES (?, ?, ?, ?)
        """,
        (int(event_ts), event_type, description, source),
    )


def _extract_string_list_entries(items: list[dict]) -> dict[str, int | None]:
    """Return {username: timestamp} from Instagram relationship JSON items."""
    result: dict[str, int | None] = {}
    for item in items:
        sld = item.get("string_list_data") or []
        username = (sld[0].get("value") if sld else None) or item.get("title")
        ts = sld[0].get("timestamp") if sld else item.get("timestamp")
        if username:
            result[username] = ts
    return result


def _extract_label_value_users(items: list[dict]) -> dict[str, str]:
    """Return {username: display_name} from Instagram label_values JSON items."""
    users: dict[str, str] = {}
    for item in items:
        lv_map = {
            lv.get("label"): lv.get("value", "")
            for lv in item.get("label_values", [])
            if isinstance(lv, dict)
        }
        # Handle nested dict structures (e.g., note_and_repost_interactions)
        for lv in item.get("label_values", []):
            if isinstance(lv, dict) and "dict" in lv:
                for sub in lv["dict"]:
                    if isinstance(sub, dict) and "dict" in sub:
                        sub_map = {x.get("label"): x.get("value", "") for x in sub["dict"] if isinstance(x, dict)}
                        if sub_map.get("Username"):
                            users[sub_map["Username"]] = sub_map.get("Name", "")
        if lv_map.get("Username"):
            users[lv_map["Username"]] = lv_map.get("Name", "")
    return users


def _resolve_account(
    conn: sqlite3.Connection,
    username: str,
    snapshot_date: str,
    ing_ts: int | None,
    ers_ts: int | None,
    aliases: dict[str, str],
    current_users: set[str],
) -> tuple[int, bool, bool]:
    """Resolve account_id by exact username, alias, or prior-snapshot timestamp.

    Returns (account_id, created_new, renamed).
    """
    row = conn.execute(
        "SELECT account_id FROM accounts WHERE current_username = ?",
        (username,),
    ).fetchone()
    if row is None:
        row = conn.execute(
            "SELECT account_id FROM username_history WHERE username = ? LIMIT 1",
            (username,),
        ).fetchone()
    if row is None and username in aliases:
        row = conn.execute(
            "SELECT account_id FROM accounts WHERE current_username = ?",
            (aliases[username],),
        ).fetchone()
    if row is None and ing_ts is not None:
        candidates = conn.execute(
            """
            SELECT s.account_id, a.current_username
            FROM snapshots s
            JOIN accounts a ON a.account_id = s.account_id
            WHERE s.following_ts = ? AND s.snapshot_date < ?
            LIMIT 5
            """,
            (ing_ts, snapshot_date),
        ).fetchall()
        for c in candidates:
            if c["current_username"] not in current_users:
                row = c
                break
    if row is None and ers_ts is not None:
        candidates = conn.execute(
            """
            SELECT s.account_id, a.current_username
            FROM snapshots s
            JOIN accounts a ON a.account_id = s.account_id
            WHERE s.followers_ts = ? AND s.snapshot_date < ?
            LIMIT 5
            """,
            (ers_ts, snapshot_date),
        ).fetchall()
        for c in candidates:
            if c["current_username"] not in current_users:
                row = c
                break

    now = utc_now_iso()
    if row is None:
        cur = conn.execute(
            """
            INSERT INTO accounts (current_username, account_type, active_account, created_at, updated_at)
            VALUES (?, 'unknown', 1, ?, ?)
            """,
            (username, now, now),
        )
        return int(cur.lastrowid), True, False

    account_id = int(row["account_id"])
    acc = conn.execute(
        "SELECT current_username FROM accounts WHERE account_id = ?",
        (account_id,),
    ).fetchone()
    renamed = acc is not None and acc["current_username"] != username
    if renamed:
        conn.execute(
            "UPDATE accounts SET current_username = ?, updated_at = ? WHERE account_id = ?",
            (username, now, account_id),
        )
    return account_id, False, renamed


def _upsert_username_history(
    conn: sqlite3.Connection,
    account_id: int,
    username: str,
    snapshot_date: str,
) -> None:
    existing = conn.execute(
        "SELECT id, first_seen_date, last_seen_date FROM username_history WHERE account_id = ? AND username = ?",
        (account_id, username),
    ).fetchone()
    if existing is None:
        conn.execute(
            """
            INSERT INTO username_history (account_id, username, first_seen_date, last_seen_date)
            VALUES (?, ?, ?, ?)
            """,
            (account_id, username, snapshot_date, snapshot_date),
        )
    else:
        first_dt = min(existing["first_seen_date"], snapshot_date)
        last_dt = max(existing["last_seen_date"], snapshot_date)
        conn.execute(
            "UPDATE username_history SET first_seen_date = ?, last_seen_date = ? WHERE id = ?",
            (first_dt, last_dt, existing["id"]),
        )


def _upsert_signal(
    conn: sqlite3.Connection,
    account_id: int,
    signal_type: str,
    ts: int | None,
    count: int,
) -> None:
    iso = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if ts else None
    conn.execute(
        """
        INSERT INTO interaction_signals (account_id, signal_type, last_interaction_at, total_count)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(account_id, signal_type) DO UPDATE SET
            last_interaction_at = CASE
                WHEN excluded.last_interaction_at IS NOT NULL
                     AND (interaction_signals.last_interaction_at IS NULL
                          OR excluded.last_interaction_at > interaction_signals.last_interaction_at)
                THEN excluded.last_interaction_at
                ELSE interaction_signals.last_interaction_at
            END,
            total_count = MAX(interaction_signals.total_count, excluded.total_count)
        """,
        (account_id, signal_type, iso, count),
    )


def ingest_zip(
    conn: sqlite3.Connection,
    zip_path: str | Path,
    aliases: dict[str, str] | None = None,
) -> IngestStats:
    """Ingest a single Instagram export .zip archive into SQLite."""
    zpath = Path(zip_path)
    snapshot_date = extract_snapshot_date(zpath)
    alias_map = {**DEFAULT_ALIASES, **(aliases or {})}

    with zipfile.ZipFile(zpath) as zf:
        ing_raw = _read_zip_json(zf, "connections/followers_and_following/following.json") or {}
        ers_raw = _read_zip_json(zf, "connections/followers_and_following/followers_1.json") or []
        hide_raw = _read_zip_json(zf, "connections/followers_and_following/hide_story_from.json") or []
        block_raw = _read_zip_json(zf, "connections/followers_and_following/blocked_profiles.json")
        notes_raw = _read_zip_json(zf, "personal_information/personal_information/note_and_repost_interactions.json") or []

        ing_map = _extract_string_list_entries(ing_raw.get("relationships_following", []))
        ers_map = _extract_string_list_entries(ers_raw if isinstance(ers_raw, list) else [])
        hide_users = _extract_label_value_users(hide_raw if isinstance(hide_raw, list) else [])
        note_users = _extract_label_value_users(notes_raw if isinstance(notes_raw, list) else [])

        blocked_items = (
            block_raw.get("relationships_blocked_users", [])
            if isinstance(block_raw, dict)
            else (block_raw or [])
        )
        blocked_users = set(_extract_string_list_entries(blocked_items).keys()) | set(
            _extract_label_value_users(blocked_items).keys()
        )

        # Optional activity signals
        liked_posts_raw = _read_zip_json(zf, "your_instagram_activity/likes/liked_posts.json") or {}
        story_likes_raw = _read_zip_json(zf, "your_instagram_activity/story_interactions/story_likes.json") or {}

        # Optional timeline events
        signup_raw = _read_zip_json(zf, "security_and_login_information/login_and_profile_creation/signup_details.json") or {}
        profile_changes_raw = _read_zip_json(zf, "personal_information/personal_information/profile_changes.json") or {}
        posts_raw = _read_zip_json(zf, "your_instagram_activity/media/posts_1.json") or []
        stories_raw = _read_zip_json(zf, "your_instagram_activity/media/stories.json") or {}

    all_users_set = set(ing_map) | set(ers_map)
    all_users = sorted(all_users_set)
    renames = 0
    new_accounts = 0
    seen_ids: set[int] = set()

    for username in all_users:
        ing_ts = ing_map.get(username)
        ers_ts = ers_map.get(username)
        account_id, created, renamed = _resolve_account(
            conn, username, snapshot_date, ing_ts, ers_ts, alias_map, all_users_set
        )
        if created:
            new_accounts += 1
        if renamed:
            renames += 1
        seen_ids.add(account_id)

        _upsert_username_history(conn, account_id, username, snapshot_date)

        display_name = hide_users.get(username) or note_users.get(username)
        if display_name:
            conn.execute(
                "UPDATE accounts SET display_name = COALESCE(NULLIF(?, ''), display_name) WHERE account_id = ?",
                (display_name, account_id),
            )

        conn.execute(
            """
            INSERT INTO snapshots (snapshot_date, account_id, following, followers, following_ts, followers_ts)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(snapshot_date, account_id) DO UPDATE SET
                following = excluded.following,
                followers = excluded.followers,
                following_ts = COALESCE(excluded.following_ts, snapshots.following_ts),
                followers_ts = COALESCE(excluded.followers_ts, snapshots.followers_ts)
            """,
            (
                snapshot_date,
                account_id,
                1 if username in ing_map else 0,
                1 if username in ers_map else 0,
                ing_ts,
                ers_ts,
            ),
        )

    # Update hide_story_from and is_blocked for latest snapshot state
    latest_date = conn.execute("SELECT MAX(snapshot_date) FROM snapshots").fetchone()[0]
    if snapshot_date == latest_date:
        conn.execute("UPDATE accounts SET hide_story_from = 0, is_blocked = 0")
        for u in hide_users:
            conn.execute(
                "UPDATE accounts SET hide_story_from = 1 WHERE current_username = ?",
                (u,),
            )
        for u in blocked_users:
            conn.execute(
                "UPDATE accounts SET is_blocked = 1 WHERE current_username = ?",
                (u,),
            )

    # Record interaction signals if present
    liked_entries = (
        liked_posts_raw.get("likes_media_likes", [])
        if isinstance(liked_posts_raw, dict)
        else (liked_posts_raw if isinstance(liked_posts_raw, list) else [])
    )
    story_entries = (
        story_likes_raw.get("story_activities_story_likes", [])
        if isinstance(story_likes_raw, dict)
        else (story_likes_raw if isinstance(story_likes_raw, list) else [])
    )
    signal_counts: dict[tuple[str, str], tuple[int, int | None]] = {}
    for entry in liked_entries:
        if not isinstance(entry, dict):
            continue
        author = entry.get("title")
        sld = entry.get("string_list_data") or []
        ts = sld[0].get("timestamp") if sld else None
        if author:
            cnt, max_ts = signal_counts.get((author, "like_post"), (0, None))
            signal_counts[(author, "like_post")] = (cnt + 1, max(ts or 0, max_ts or 0) or None)

    for entry in story_entries:
        if not isinstance(entry, dict):
            continue
        author = entry.get("title")
        sld = entry.get("string_list_data") or []
        ts = sld[0].get("timestamp") if sld else None
        if author:
            cnt, max_ts = signal_counts.get((author, "story_like"), (0, None))
            signal_counts[(author, "story_like")] = (cnt + 1, max(ts or 0, max_ts or 0) or None)

    for (author, sig_type), (cnt, max_ts) in signal_counts.items():
        acc = conn.execute(
            "SELECT account_id FROM accounts WHERE current_username = ?",
            (author,),
        ).fetchone()
        if acc:
            _upsert_signal(conn, int(acc["account_id"]), sig_type, max_ts, cnt)

    # Ingest account-level timeline events (signup, profile changes, posts, stories)
    for item in signup_raw.get("account_history_registration_info", []) if isinstance(signup_raw, dict) else []:
        smd = item.get("string_map_data", {})
        ts = (smd.get("Time") or {}).get("timestamp")
        uname = _fix_mojibake((smd.get("Username") or {}).get("value", ""))
        desc = f"Conta criada ({uname})" if uname else "Conta criada"
        _insert_timeline_event(conn, ts, "signup", desc, "signup_details.json")

    for item in profile_changes_raw.get("profile_profile_change", []) if isinstance(profile_changes_raw, dict) else []:
        smd = item.get("string_map_data", {})
        ts = (smd.get("Change date") or {}).get("timestamp")
        changed = _fix_mojibake((smd.get("Changed") or {}).get("value", "perfil"))
        new_val = _fix_mojibake((smd.get("New value") or {}).get("value", ""))
        preview = (new_val[:80] + "...") if len(new_val) > 80 else new_val
        desc = f"Alteração de perfil ({changed}): \"{preview}\"" if preview else f"Alteração de perfil ({changed})"
        _insert_timeline_event(conn, ts, "profile_change", desc, "profile_changes.json")

    for post in posts_raw if isinstance(posts_raw, list) else []:
        media = post.get("media") or []
        ts = post.get("creation_timestamp") or (media[0].get("creation_timestamp") if media else None)
        title = _fix_mojibake(post.get("title") or (media[0].get("title", "") if media else ""))
        preview = (title[:80] + "...") if len(title) > 80 else title
        desc = f"Você postou no feed com a legenda \"{preview}\"" if preview else "Você postou no feed (sem legenda)"
        _insert_timeline_event(conn, ts, "post", desc, "posts_1.json")

    for story in stories_raw.get("ig_stories", []) if isinstance(stories_raw, dict) else []:
        ts = story.get("creation_timestamp")
        _insert_timeline_event(conn, ts, "story", "Você publicou um story", "stories.json")

    # Detect unfollows relative to previous snapshot
    prev_row = conn.execute(
        "SELECT MAX(snapshot_date) FROM snapshots WHERE snapshot_date < ?",
        (snapshot_date,),
    ).fetchone()
    if prev_row and prev_row[0]:
        prev_date = prev_row[0]
        gone_rows = conn.execute(
            """
            SELECT s.account_id
            FROM snapshots s
            WHERE s.snapshot_date = ? AND s.following = 1
              AND s.account_id NOT IN (
                  SELECT account_id FROM snapshots WHERE snapshot_date = ? AND following = 1
              )
            """,
            (prev_date, snapshot_date),
        ).fetchall()
        for r in gone_rows:
            conn.execute(
                """
                UPDATE accounts
                SET unfollowed_at = COALESCE(unfollowed_at, ?),
                    unfollow_source = COALESCE(unfollow_source, 'snapshot_diff')
                WHERE account_id = ?
                """,
                (snapshot_date, r["account_id"]),
            )
        # Clear unfollowed_at if re-followed in this snapshot
        conn.execute(
            """
            UPDATE accounts
            SET unfollowed_at = NULL, unfollow_source = NULL
            WHERE account_id IN (
                SELECT account_id FROM snapshots WHERE snapshot_date = ? AND following = 1
            )
            """,
            (snapshot_date,),
        )

    conn.commit()
    return IngestStats(
        snapshot_date=snapshot_date,
        following_count=len(ing_map),
        followers_count=len(ers_map),
        renames_detected=renames,
        new_accounts=new_accounts,
    )


def ingest_directory(
    conn: sqlite3.Connection,
    data_dir: str | Path,
    *,
    force: bool = False,
) -> list[IngestStats]:
    """Ingest Instagram export .zip archives in data_dir sorted by date.

    Skips snapshot dates already present in the database unless force=True.
    """
    existing_dates = (
        set()
        if force
        else {r[0] for r in conn.execute("SELECT DISTINCT snapshot_date FROM snapshots").fetchall()}
    )
    zips = sorted(Path(data_dir).glob("instagram-*.zip"), key=extract_snapshot_date)
    return [
        ingest_zip(conn, zp)
        for zp in zips
        if extract_snapshot_date(zp) not in existing_dates
    ]
