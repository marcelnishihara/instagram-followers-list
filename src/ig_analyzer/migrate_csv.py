"""Migrate manual classifications from legacy CSV files into SQLite."""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

from .db import utc_now_iso


def _parse_tri_bool(val: str) -> int | None:
    v = (val or "").strip().upper()
    if v == "TRUE":
        return 1
    if v == "FALSE":
        return 0
    return None


def migrate_csv_metadata(conn: sqlite3.Connection, csv_path: str | Path) -> int:
    """Apply account_type, to_unfollow, and active_account from a legacy CSV.

    Matches both current_username and historical usernames in username_history.
    """
    updated = 0
    now = utc_now_iso()
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            user = (row.get("user") or "").strip()
            if not user:
                continue
            acc = conn.execute(
                "SELECT account_id, account_type FROM accounts WHERE current_username = ?",
                (user,),
            ).fetchone()
            if acc is None:
                acc = conn.execute(
                    """
                    SELECT a.account_id, a.account_type
                    FROM username_history h
                    JOIN accounts a ON a.account_id = h.account_id
                    WHERE h.username = ?
                    LIMIT 1
                    """,
                    (user,),
                ).fetchone()
            if acc is None:
                continue

            acc_type = (row.get("account_type") or "").strip()
            to_unfollow = _parse_tri_bool(row.get("to_unfollow", ""))
            active = _parse_tri_bool(row.get("active_account", ""))

            if acc_type and acc_type != "unknown":
                conn.execute(
                    "UPDATE accounts SET account_type = ?, updated_at = ? WHERE account_id = ?",
                    (acc_type, now, acc["account_id"]),
                )
            if to_unfollow is not None:
                conn.execute(
                    "UPDATE accounts SET to_unfollow = ?, updated_at = ? WHERE account_id = ?",
                    (to_unfollow, now, acc["account_id"]),
                )
            if active is not None:
                conn.execute(
                    "UPDATE accounts SET active_account = ?, updated_at = ? WHERE account_id = ?",
                    (active, now, acc["account_id"]),
                )
            updated += 1

    conn.commit()
    return updated
