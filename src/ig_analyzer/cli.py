"""Command-line interface for ig-analyzer."""

from __future__ import annotations

import argparse
from pathlib import Path

from .accounts import list_account_types, show_account, update_account
from .analyze import (
    build_timeline,
    evolution_summary,
    export_latest_csv,
    non_mutual_following,
    unfollow_queue,
    username_lineages,
)
from .db import init_db
from .ingest import ingest_directory
from .migrate_csv import migrate_csv_metadata


def _parse_tri(val: str) -> int | None:
    v = val.strip().lower()
    if v in {"true", "1", "yes"}:
        return 1
    if v in {"false", "0", "no"}:
        return 0
    if v in {"clear", "null", "none"}:
        return None
    raise ValueError(f"Invalid boolean/clear value: {val}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ig-analyzer", description="Instagram export SQLite analyzer")
    parser.add_argument("--db", default="data/instagram.db", help="Path to SQLite database")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ing = sub.add_parser("ingest", help="Ingest all instagram-*.zip files from a directory")
    p_ing.add_argument("--data-dir", default="data", help="Directory containing export .zip files")

    p_mig = sub.add_parser("migrate-csv", help="Import manual metadata from legacy CSV files")
    p_mig.add_argument("csv_files", nargs="+", help="CSV files to apply in chronological order")

    p_ana = sub.add_parser("analyze", help="Print analytical reports")
    p_ana.add_argument("report", choices=["evolution", "renames", "queue", "non-mutuals", "timeline"], help="Report type")
    p_ana.add_argument("--exclude-type", action="append", default=[], help="Exclude account_type (repeatable)")
    p_ana.add_argument("--active-only", action="store_true", help="Only include active accounts")
    p_ana.add_argument("--user", help="Filter timeline by @username")
    p_ana.add_argument("--limit", type=int, help="Limit timeline to most recent N events")
    p_ana.add_argument("--clean", action="store_true", help="Exclude snapshot-inferred export events")
    p_ana.add_argument("--export", dest="export_only", action="store_true", help="Show only snapshot-inferred export events")
    p_ana.add_argument("--posts", dest="posts_only", action="store_true", help="Show only feed posts and stories")
    p_ana.add_argument("--feed", dest="feed_only", action="store_true", help="Show only feed posts")
    p_ana.add_argument("--stories", dest="stories_only", action="store_true", help="Show only stories")
    p_ana.add_argument("--follow-request", dest="follow_request", action="store_true", help="Show follow events")
    p_ana.add_argument("--unfollow", dest="unfollow_only", action="store_true", help="Show unfollow/drop events")
    p_ana.add_argument("--me", dest="me_only", action="store_true", help="Filter follow/unfollow events by your own actions")
    p_ana.add_argument("--they", dest="they_only", action="store_true", help="Filter follow/unfollow events by others' actions")
    p_ana.add_argument("--follow-back", dest="follow_back", action="store_true", help="Show mutual follow-back elapsed time")

    p_acc = sub.add_parser("account", help="Inspect or update account metadata")
    acc_sub = p_acc.add_subparsers(dest="account_cmd", required=True)

    acc_sub.add_parser("types", help="List distinct account_type values and counts")

    p_show = acc_sub.add_parser("show", help="Show full details for an account")
    p_show.add_argument("username", help="Current or historical @username")

    p_upd = acc_sub.add_parser("update", help="Update account metadata (supports new custom account_type)")
    p_upd.add_argument("username", help="Current @username")
    p_upd.add_argument("--type", dest="account_type", help="Set account_type (existing or new)")
    p_upd.add_argument("--to-unfollow", help="true | false | clear")
    p_upd.add_argument("--active", help="true | false")
    p_upd.add_argument("--muted", help="Manual mute options (e.g. posts,stories,notes)")
    p_upd.add_argument("--notes", help="Free-text notes")
    p_upd.add_argument("--unfollowed-at", help="ISO timestamp when unfollow was executed")
    p_upd.add_argument("--unfollow-source", help="Source of unfollow (browser, snapshot_diff, manual)")

    p_exp = sub.add_parser("export-csv", help="Export latest snapshot to CSV")
    p_exp.add_argument("--out", default="data/instagram_latest.csv", help="Output CSV path")

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    conn = init_db(args.db)
    try:
        if args.command == "ingest":
            stats = ingest_directory(conn, args.data_dir)
            for s in stats:
                print(
                    f"{s.snapshot_date}: following={s.following_count} followers={s.followers_count} "
                    f"renames={s.renames_detected} new={s.new_accounts}"
                )
        elif args.command == "migrate-csv":
            for path in args.csv_files:
                cnt = migrate_csv_metadata(conn, Path(path))
                print(f"Migrated {cnt} rows from {path}")
        elif args.command == "analyze":
            if args.report == "evolution":
                for row in evolution_summary(conn):
                    print(
                        f"{row['snapshot_date']} | following={row['following']:3d} | "
                        f"followers={row['followers']:3d} | mutual={row['mutual']:3d} | "
                        f"non_mutual={row['non_mutual_following']:3d} | ratio={row['ratio']:.2f}"
                    )
            elif args.report == "renames":
                for row in username_lineages(conn):
                    print(f"[{row['account_type']}] {row['lineage']}")
            elif args.report == "queue":
                q = unfollow_queue(conn)
                print(f"Queued for unfollow ({len(q)}):")
                for row in q:
                    print(f"  {row['current_username']} ({row['account_type']}, active={bool(row['active_account'])})")
            elif args.report == "non-mutuals":
                rows = non_mutual_following(
                    conn,
                    exclude_types=set(args.exclude_type),
                    active_only=args.active_only,
                )
                print(f"Non-mutual following ({len(rows)}):")
                for row in rows:
                    tf = "-" if row["to_unfollow"] is None else ("TRUE" if row["to_unfollow"] else "FALSE")
                    print(
                        f"  {row['current_username']:28s} | type={row['account_type']:17s} | "
                        f"active={bool(row['active_account'])} | to_unfollow={tf}"
                    )
            elif args.report == "timeline":
                for row in build_timeline(
                    conn,
                    username=args.user,
                    limit=args.limit,
                    clean=args.clean,
                    export_only=args.export_only,
                    posts_only=args.posts_only,
                    feed_only=args.feed_only,
                    stories_only=args.stories_only,
                    follow_request=args.follow_request,
                    unfollow_only=args.unfollow_only,
                    me_only=args.me_only,
                    they_only=args.they_only,
                    follow_back=args.follow_back,
                ):
                    print(f"{row['timestamp']} | {row['description']}")
        elif args.command == "account":
            if args.account_cmd == "types":
                for row in list_account_types(conn):
                    print(f"  {row['account_type']:20s}: {row['count']}")
            elif args.account_cmd == "show":
                info = show_account(conn, args.username)
                if info is None:
                    print(f"Account not found: {args.username}")
                    return 1
                acc = info["account"]
                print(
                    f"@{acc['current_username']} | type={acc['account_type']} | "
                    f"active={bool(acc['active_account'])} | to_unfollow={acc['to_unfollow']} | "
                    f"unfollowed_at={acc['unfollowed_at']} | muted={acc['muted_options']}"
                )
                print("History:", " -> ".join(f"{h['username']} ({h['first_seen_date']})" for h in info["username_history"]))
                print("Snapshots:", len(info["snapshots"]))
            elif args.account_cmd == "update":
                tf_arg: int | None | object = _parse_tri(args.to_unfollow) if args.to_unfollow is not None else ...
                active_arg = _parse_tri(args.active) if args.active is not None else None
                ok = update_account(
                    conn,
                    args.username,
                    account_type=args.account_type,
                    to_unfollow=tf_arg,
                    active_account=active_arg,
                    muted_options=args.muted,
                    notes=args.notes,
                    unfollowed_at=args.unfollowed_at,
                    unfollow_source=args.unfollow_source,
                )
                if not ok:
                    print(f"Account not found: {args.username}")
                    return 1
                print(f"Updated @{args.username}")
        elif args.command == "export-csv":
            n = export_latest_csv(conn, args.out)
            print(f"Exported {n} rows to {args.out}")
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
