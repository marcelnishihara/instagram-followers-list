"""Account inspection and metadata management helpers."""

from __future__ import annotations

import sqlite3

from .db import utc_now_iso


def list_account_types(conn: sqlite3.Connection) -> list[dict]:
    """Return distinct account_type values and their counts."""
    rows = conn.execute(
        """
        SELECT account_type, COUNT(*) AS count
        FROM accounts
        GROUP BY account_type
        ORDER BY count DESC, account_type ASC
        """
    ).fetchall()
    return [dict(r) for r in rows]


def show_account(conn: sqlite3.Connection, username: str) -> dict | None:
    """Return full account record, username history, and latest snapshot."""
    acc = conn.execute(
        "SELECT * FROM accounts WHERE current_username = ?",
        (username,),
    ).fetchone()
    if acc is None:
        acc = conn.execute(
            """
            SELECT a.*
            FROM username_history h
            JOIN accounts a ON a.account_id = h.account_id
            WHERE h.username = ?
            LIMIT 1
            """,
            (username,),
        ).fetchone()
    if acc is None:
        return None

    aid = int(acc["account_id"])
    history = conn.execute(
        """
        SELECT username, first_seen_date, last_seen_date
        FROM username_history
        WHERE account_id = ?
        ORDER BY first_seen_date ASC, id ASC
        """,
        (aid,),
    ).fetchall()
    snaps = conn.execute(
        """
        SELECT snapshot_date, following, followers
        FROM snapshots
        WHERE account_id = ?
        ORDER BY snapshot_date ASC
        """,
        (aid,),
    ).fetchall()
    return {
        "account": dict(acc),
        "username_history": [dict(h) for h in history],
        "snapshots": [dict(s) for s in snaps],
    }


def update_account(
    conn: sqlite3.Connection,
    username: str,
    *,
    account_type: str | None = None,
    to_unfollow: int | None | object = ...,
    active_account: int | None = None,
    muted_options: str | None = None,
    notes: str | None = None,
    unfollowed_at: str | None = None,
    unfollow_source: str | None = None,
) -> bool:
    """Update mutable metadata fields on an account. Returns True if found."""
    acc = conn.execute(
        "SELECT account_id FROM accounts WHERE current_username = ?",
        (username,),
    ).fetchone()
    if acc is None:
        return False

    fields: list[str] = []
    params: list[object] = []

    if account_type is not None:
        fields.append("account_type = ?")
        params.append(account_type.strip())
    if to_unfollow is not ...:
        fields.append("to_unfollow = ?")
        params.append(to_unfollow)
    if active_account is not None:
        fields.append("active_account = ?")
        params.append(active_account)
    if muted_options is not None:
        fields.append("muted_options = ?")
        params.append(muted_options)
    if notes is not None:
        fields.append("notes = ?")
        params.append(notes)
    if unfollowed_at is not None:
        fields.append("unfollowed_at = ?")
        params.append(unfollowed_at)
    if unfollow_source is not None:
        fields.append("unfollow_source = ?")
        params.append(unfollow_source)

    if not fields:
        return True

    fields.append("updated_at = ?")
    params.append(utc_now_iso())
    params.append(acc["account_id"])

    conn.execute(
        f"UPDATE accounts SET {', '.join(fields)} WHERE account_id = ?",
        params,
    )
    conn.commit()
    return True
