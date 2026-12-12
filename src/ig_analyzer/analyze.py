"""Analytical queries and CSV export helpers."""

from __future__ import annotations

import csv
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path


def evolution_summary(conn: sqlite3.Connection) -> list[dict]:
    """Return per-snapshot following, followers, mutual, and ratio metrics."""
    rows = conn.execute(
        """
        SELECT
            snapshot_date,
            SUM(following) AS following,
            SUM(followers) AS followers,
            SUM(CASE WHEN following = 1 AND followers = 1 THEN 1 ELSE 0 END) AS mutual,
            SUM(CASE WHEN following = 1 AND followers = 0 THEN 1 ELSE 0 END) AS non_mutual_following
        FROM snapshots
        GROUP BY snapshot_date
        ORDER BY snapshot_date
        """
    ).fetchall()
    result = []
    for r in rows:
        ing = int(r["following"])
        ers = int(r["followers"])
        result.append(
            {
                "snapshot_date": r["snapshot_date"],
                "following": ing,
                "followers": ers,
                "mutual": int(r["mutual"]),
                "non_mutual_following": int(r["non_mutual_following"]),
                "ratio": round(ers / ing, 2) if ing else 0.0,
            }
        )
    return result


def username_lineages(conn: sqlite3.Connection) -> list[dict]:
    """Return accounts with 2+ distinct usernames across history."""
    rows = conn.execute(
        """
        SELECT
            a.account_id,
            a.current_username,
            a.account_type,
            h.username,
            h.first_seen_date
        FROM accounts a
        JOIN username_history h ON h.account_id = a.account_id
        WHERE a.account_id IN (
            SELECT account_id
            FROM username_history
            GROUP BY account_id
            HAVING COUNT(DISTINCT username) > 1
        )
        ORDER BY a.current_username ASC, h.first_seen_date ASC, h.id ASC
        """
    ).fetchall()
    grouped: dict[int, dict] = {}
    for r in rows:
        aid = int(r["account_id"])
        if aid not in grouped:
            grouped[aid] = {
                "account_id": aid,
                "current_username": r["current_username"],
                "account_type": r["account_type"],
                "steps": [],
            }
        grouped[aid]["steps"].append(f"{r['username']} ({r['first_seen_date']})")
    return [
        {
            "account_id": g["account_id"],
            "current_username": g["current_username"],
            "account_type": g["account_type"],
            "lineage": " -> ".join(g["steps"]),
        }
        for g in grouped.values()
    ]


def unfollow_queue(conn: sqlite3.Connection) -> list[dict]:
    """Return accounts currently followed that are marked to_unfollow = 1."""
    latest = conn.execute("SELECT MAX(snapshot_date) FROM snapshots").fetchone()[0]
    if not latest:
        return []
    rows = conn.execute(
        """
        SELECT a.account_id, a.current_username, a.account_type, a.active_account, s.followers
        FROM accounts a
        JOIN snapshots s ON s.account_id = a.account_id AND s.snapshot_date = ?
        WHERE s.following = 1 AND a.to_unfollow = 1 AND a.unfollowed_at IS NULL
        ORDER BY a.account_type, a.current_username
        """,
        (latest,),
    ).fetchall()
    return [dict(r) for r in rows]


def non_mutual_following(
    conn: sqlite3.Connection,
    *,
    exclude_types: set[str] | None = None,
    active_only: bool = False,
) -> list[dict]:
    """Return accounts currently followed that do not follow back."""
    latest = conn.execute("SELECT MAX(snapshot_date) FROM snapshots").fetchone()[0]
    if not latest:
        return []
    rows = conn.execute(
        """
        SELECT
            a.account_id,
            a.current_username,
            a.display_name,
            a.account_type,
            a.active_account,
            a.to_unfollow,
            a.hide_story_from
        FROM accounts a
        JOIN snapshots s ON s.account_id = a.account_id AND s.snapshot_date = ?
        WHERE s.following = 1 AND s.followers = 0
        ORDER BY a.active_account DESC, a.account_type ASC, a.current_username ASC
        """,
        (latest,),
    ).fetchall()
    excluded = exclude_types or set()
    return [
        dict(r)
        for r in rows
        if r["account_type"] not in excluded and (not active_only or r["active_account"] == 1)
    ]


def _plural(n: int, singular: str, plural: str) -> str:
    return f"{n} {singular if n == 1 else plural}"


def _format_duration(seconds: int) -> str:
    seconds = max(0, int(seconds))
    if seconds < 86400:
        h, rem = divmod(seconds, 3600)
        m, s = divmod(rem, 60)
        return f"{h:02d}h{m:02d}m{s:02d}s"

    days = seconds // 86400
    if days <= 30:
        return _plural(days, "dia", "dias")

    years, rem_days = divmod(days, 365)
    months, rem_days = divmod(rem_days, 30)

    if years == 0:
        parts = [_plural(months, "mês", "meses")]
        if rem_days:
            parts.append(_plural(rem_days, "dia", "dias"))
        return " e ".join(parts)

    parts = [_plural(years, "ano", "anos")]
    if months:
        parts.append(_plural(months, "mês", "meses"))
    if rem_days:
        parts.append(_plural(rem_days, "dia", "dias"))
    if len(parts) == 1:
        return parts[0]
    if len(parts) == 2:
        return f"{parts[0]} e {parts[1]}"
    return f"{parts[0]}, {parts[1]} e {parts[2]}"


def _date_to_ts(date_str: str, tz_offset_hours: int = -3) -> int:
    """Convert YYYY-MM-DD (or ISO) to epoch seconds at local noon for snapshot sorting."""
    base = date_str[:10]
    tz = timezone(timedelta(hours=tz_offset_hours))
    dt = datetime.strptime(base, "%Y-%m-%d").replace(hour=12, tzinfo=tz)
    return int(dt.timestamp())


def build_timeline(
    conn: sqlite3.Connection,
    *,
    username: str | None = None,
    limit: int | None = None,
    tz_offset_hours: int = -3,
    clean: bool = False,
    export_only: bool = False,
    posts_only: bool = False,
    feed_only: bool = False,
    stories_only: bool = False,
    follow_request: bool = False,
    unfollow_only: bool = False,
    me_only: bool = False,
    they_only: bool = False,
    follow_back: bool = False,
) -> list[dict]:
    """Build chronological timeline events combining account and relationship data."""
    # Tuple: (sort_ts, is_approx_export_date, event_type, description)
    events: list[tuple[int, bool, str, str]] = []
    target_aid: int | None = None

    if username:
        clean_user = username.lstrip("@")
        row = conn.execute(
            "SELECT account_id FROM accounts WHERE current_username = ?",
            (clean_user,),
        ).fetchone()
        if row is None:
            row = conn.execute(
                "SELECT account_id FROM username_history WHERE username = ? LIMIT 1",
                (clean_user,),
            ).fetchone()
        if row is None:
            return []
        target_aid = int(row["account_id"])
    else:
        for r in conn.execute("SELECT event_ts, event_type, description FROM timeline_events").fetchall():
            events.append((int(r["event_ts"]), False, r["event_type"], r["description"]))

    # Relationship follow timestamps (earliest seen per account)
    where_acc = "WHERE s.account_id = ?" if target_aid is not None else ""
    params: tuple = (target_aid,) if target_aid is not None else ()

    for r in conn.execute(
        f"""
        SELECT a.current_username, MIN(s.following_ts) AS ts
        FROM snapshots s
        JOIN accounts a ON a.account_id = s.account_id
        {where_acc}
        GROUP BY s.account_id
        HAVING ts IS NOT NULL
        """,
        params,
    ).fetchall():
        events.append((int(r["ts"]), False, "followed", f"Você começou a seguir @{r['current_username']}"))

    for r in conn.execute(
        f"""
        SELECT a.current_username, MIN(s.followers_ts) AS ts
        FROM snapshots s
        JOIN accounts a ON a.account_id = s.account_id
        {where_acc}
        GROUP BY s.account_id
        HAVING ts IS NOT NULL
        """,
        params,
    ).fetchall():
        events.append((int(r["ts"]), False, "followed_by", f"@{r['current_username']} começou a te seguir"))

    # Username renames
    for lin in username_lineages(conn):
        if target_aid is not None and lin["account_id"] != target_aid:
            continue
        hist = conn.execute(
            """
            SELECT username, first_seen_date
            FROM username_history
            WHERE account_id = ?
            ORDER BY first_seen_date ASC, id ASC
            """,
            (lin["account_id"],),
        ).fetchall()
        for prev, curr in zip(hist, hist[1:]):
            events.append(
                (
                    _date_to_ts(curr["first_seen_date"], tz_offset_hours),
                    True,
                    "rename",
                    f"@{prev['username']} alterou o username para @{curr['username']}",
                )
            )

    # Unfollows executed/detected on accounts
    uf_query = "SELECT current_username, unfollowed_at, unfollow_source FROM accounts WHERE unfollowed_at IS NOT NULL"
    uf_params: tuple = ()
    if target_aid is not None:
        uf_query += " AND account_id = ?"
        uf_params = (target_aid,)
    for r in conn.execute(uf_query, uf_params).fetchall():
        is_approx = r["unfollow_source"] == "snapshot_diff" or len(r["unfollowed_at"]) == 10
        if len(r["unfollowed_at"]) > 10:
            dt = datetime.fromisoformat(r["unfollowed_at"].replace("Z", "+00:00"))
            ts = int(dt.timestamp())
        else:
            ts = _date_to_ts(r["unfollowed_at"], tz_offset_hours)
        events.append((ts, is_approx, "unfollowed", f"Você deixou de seguir @{r['current_username']}"))

    # Follower drops across consecutive snapshots
    snap_dates = [
        r[0] for r in conn.execute("SELECT DISTINCT snapshot_date FROM snapshots ORDER BY snapshot_date ASC").fetchall()
    ]
    for d_prev, d_curr in zip(snap_dates, snap_dates[1:]):
        drop_sql = """
            SELECT a.current_username, sp.followers_ts
            FROM snapshots sp
            JOIN accounts a ON a.account_id = sp.account_id
            LEFT JOIN snapshots sc ON sc.account_id = sp.account_id AND sc.snapshot_date = ?
            WHERE sp.snapshot_date = ? AND sp.followers = 1 AND COALESCE(sc.followers, 0) = 0
        """
        drop_params: list = [d_curr, d_prev]
        if target_aid is not None:
            drop_sql += " AND sp.account_id = ?"
            drop_params.append(target_aid)
        drop_ts = _date_to_ts(d_curr, tz_offset_hours)
        for r in conn.execute(drop_sql, drop_params).fetchall():
            if r["followers_ts"]:
                dur = _format_duration(max(1, drop_ts - int(r["followers_ts"])))
                desc = f"@{r['current_username']} deixou de aparecer nos seus seguidores (após ~{dur})"
            else:
                desc = f"@{r['current_username']} deixou de aparecer nos seus seguidores"
            events.append((drop_ts, True, "lost_follower", desc))

    if follow_back:
        events = []
        for r in conn.execute(
            f"""
            SELECT a.current_username, MIN(s.following_ts) AS ing_ts, MIN(s.followers_ts) AS ers_ts
            FROM snapshots s
            JOIN accounts a ON a.account_id = s.account_id
            {where_acc}
            GROUP BY s.account_id
            HAVING ing_ts IS NOT NULL AND ers_ts IS NOT NULL
            """,
            params,
        ).fetchall():
            ing_ts = int(r["ing_ts"])
            ers_ts = int(r["ers_ts"])
            ts = max(ing_ts, ers_ts)
            if ing_ts < ers_ts:
                dur = _format_duration(ers_ts - ing_ts)
                desc = f"@{r['current_username']} seguiu você de volta (após {dur})"
            elif ers_ts < ing_ts:
                dur = _format_duration(ing_ts - ers_ts)
                desc = f"Você seguiu @{r['current_username']} de volta (após {dur})"
            else:
                desc = f"Follow mútuo instantâneo com @{r['current_username']}"
            events.append((ts, False, "follow_back", desc))

    if clean:
        events = [e for e in events if not e[1]]
    elif export_only:
        events = [e for e in events if e[1]]

    if feed_only:
        events = [e for e in events if e[2] == "post"]
    elif stories_only:
        events = [e for e in events if e[2] == "story"]
    elif posts_only:
        events = [e for e in events if e[2] in {"post", "story"}]
    elif follow_request:
        allowed = {"followed"} if me_only else ({"followed_by"} if they_only else {"followed", "followed_by"})
        events = [e for e in events if e[2] in allowed]
    elif unfollow_only:
        allowed = {"unfollowed"} if me_only else ({"lost_follower"} if they_only else {"unfollowed", "lost_follower"})
        events = [e for e in events if e[2] in allowed]

    events.sort(key=lambda e: (e[0], e[2], e[3]))
    if limit is not None and limit > 0:
        events = events[-limit:]

    tz = timezone(timedelta(hours=tz_offset_hours))
    result = []
    for ts, is_approx, etype, desc in events:
        dt = datetime.fromtimestamp(ts, tz=tz)
        ts_str = f"{dt.strftime('%d/%m/%Y')} (exportação)" if is_approx else dt.strftime("%d/%m/%Y %Hh%M")
        result.append(
            {
                "timestamp": ts_str,
                "event_type": etype,
                "description": desc,
            }
        )
    return result


def export_latest_csv(conn: sqlite3.Connection, out_path: str | Path) -> int:
    """Export the latest snapshot state in the 9-column legacy CSV format."""
    latest = conn.execute("SELECT MAX(snapshot_date) FROM snapshots").fetchone()[0]
    if not latest:
        return 0
    rows = conn.execute(
        """
        SELECT
            a.current_username,
            s.following,
            s.followers,
            a.hide_story_from,
            a.active_account,
            a.to_unfollow,
            a.account_type
        FROM snapshots s
        JOIN accounts a ON a.account_id = s.account_id
        WHERE s.snapshot_date = ?
        ORDER BY a.active_account ASC, a.account_type ASC, a.current_username ASC
        """,
        (latest,),
    ).fetchall()

    fieldnames = [
        "user",
        "href",
        "following",
        "followers",
        "hide_story_from",
        "mutual_followers",
        "active_account",
        "to_unfollow",
        "account_type",
    ]
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            ing = bool(r["following"])
            ers = bool(r["followers"])
            tf = "" if r["to_unfollow"] is None else ("TRUE" if r["to_unfollow"] else "FALSE")
            writer.writerow(
                {
                    "user": r["current_username"],
                    "href": f"https://instagram.com/{r['current_username']}",
                    "following": "TRUE" if ing else "FALSE",
                    "followers": "TRUE" if ers else "FALSE",
                    "hide_story_from": "TRUE" if r["hide_story_from"] else "FALSE",
                    "mutual_followers": "TRUE" if (ing and ers) else "FALSE",
                    "active_account": "TRUE" if r["active_account"] else "FALSE",
                    "to_unfollow": tf,
                    "account_type": r["account_type"],
                }
            )
    return len(rows)
