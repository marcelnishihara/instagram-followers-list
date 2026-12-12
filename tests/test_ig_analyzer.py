"""Unit tests for ig_analyzer using synthetic anonymized ZIP fixtures."""

from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ig_analyzer.accounts import list_account_types, show_account, update_account
from ig_analyzer.analyze import (
    _format_duration,
    build_timeline,
    evolution_summary,
    export_latest_csv,
    non_mutual_following,
    unfollow_queue,
    username_lineages,
)
from ig_analyzer.db import init_db
from ig_analyzer.ingest import ingest_directory
from ig_analyzer.migrate_csv import migrate_csv_metadata


def _write_export_zip(
    zip_path: Path,
    following: list[tuple[str, int]],
    followers: list[tuple[str, int]],
    hide_story: list[tuple[str, str]] | None = None,
) -> None:
    ing_json = {
        "relationships_following": [
            {
                "title": u,
                "string_list_data": [{"href": f"https://instagram.com/{u}", "value": u, "timestamp": ts}],
            }
            for u, ts in following
        ]
    }
    ers_json = [
        {
            "title": "",
            "string_list_data": [{"href": f"https://instagram.com/{u}", "value": u, "timestamp": ts}],
        }
        for u, ts in followers
    ]
    hide_json = [
        {
            "timestamp": 1700000000,
            "media": [],
            "label_values": [
                {"label": "URL", "value": ""},
                {"label": "Name", "value": name},
                {"label": "Username", "value": u},
            ],
        }
        for u, name in (hide_story or [])
    ]
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("connections/followers_and_following/following.json", json.dumps(ing_json))
        zf.writestr("connections/followers_and_following/followers_1.json", json.dumps(ers_json))
        zf.writestr("connections/followers_and_following/hide_story_from.json", json.dumps(hide_json))
        if "2026-01-01" in zip_path.name:
            zf.writestr(
                "security_and_login_information/login_and_profile_creation/signup_details.json",
                json.dumps(
                    {
                        "account_history_registration_info": [
                            {"string_map_data": {"Username": {"value": "demo"}, "Time": {"timestamp": 900}}}
                        ]
                    }
                ),
            )
            zf.writestr(
                "your_instagram_activity/media/posts_1.json",
                json.dumps([{"creation_timestamp": 1500, "title": "my first post"}]),
            )


class TestInstagramAnalyzer(unittest.TestCase):
    def test_ingest_rename_unfollow_and_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "data"
            data_dir.mkdir()

            _write_export_zip(
                data_dir / "instagram-demo-2026-01-01-aaa.zip",
                following=[("alice_old", 1001), ("bob", 1002)],
                followers=[("alice_old", 2001)],
                hide_story=[("alice_old", "Alice Silva")],
            )
            _write_export_zip(
                data_dir / "instagram-demo-2026-02-01-bbb.zip",
                following=[("alice_new", 1001), ("carol", 1003)],
                followers=[("alice_new", 2001), ("carol", 2003)],
                hide_story=[("alice_new", "Alice Silva")],
            )

            conn = init_db(root / "instagram.db")
            try:
                stats = ingest_directory(conn, data_dir)
                self.assertEqual(len(stats), 2)
                self.assertEqual(stats[1].renames_detected, 1)
                self.assertEqual(len(ingest_directory(conn, data_dir)), 0)

                # Verify rename lineage
                lineages = username_lineages(conn)
                self.assertEqual(len(lineages), 1)
                self.assertEqual(lineages[0]["current_username"], "alice_new")
                self.assertIn("alice_old (2026-01-01) -> alice_new (2026-02-01)", lineages[0]["lineage"])

                # Verify bob unfollowed_at detected
                bob = conn.execute("SELECT unfollowed_at, unfollow_source FROM accounts WHERE current_username = 'bob'").fetchone()
                self.assertEqual(bob["unfollowed_at"], "2026-02-01")
                self.assertEqual(bob["unfollow_source"], "snapshot_diff")

                # Verify evolution summary
                evo = evolution_summary(conn)
                self.assertEqual(evo[0]["following"], 2)
                self.assertEqual(evo[0]["followers"], 1)
                self.assertEqual(evo[1]["mutual"], 2)

                # Verify legacy CSV migration + queue + export
                legacy_csv = root / "legacy.csv"
                with open(legacy_csv, "w", newline="", encoding="utf-8") as f:
                    w = csv.DictWriter(f, fieldnames=["user", "account_type", "to_unfollow", "active_account"])
                    w.writeheader()
                    w.writerow({"user": "alice_old", "account_type": "family", "to_unfollow": "FALSE", "active_account": "TRUE"})
                    w.writerow({"user": "carol", "account_type": "personal", "to_unfollow": "TRUE", "active_account": "TRUE"})

                migrated = migrate_csv_metadata(conn, legacy_csv)
                self.assertEqual(migrated, 2)

                queue = unfollow_queue(conn)
                self.assertEqual([q["current_username"] for q in queue], ["carol"])

                out_csv = root / "out.csv"
                exported = export_latest_csv(conn, out_csv)
                self.assertEqual(exported, 2)

                # Verify non-mutuals and account update with custom type
                self.assertEqual(non_mutual_following(conn), [])
                self.assertTrue(
                    update_account(
                        conn,
                        "carol",
                        account_type="custom_group",
                        muted_options="posts,stories",
                        notes="test note",
                    )
                )
                types = {t["account_type"]: t["count"] for t in list_account_types(conn)}
                self.assertEqual(types["custom_group"], 1)
                shown = show_account(conn, "alice_old")
                self.assertIsNotNone(shown)
                self.assertEqual(shown["account"]["current_username"], "alice_new")

                # Verify timeline events
                tl = build_timeline(conn)
                descs = [e["description"] for e in tl]
                self.assertTrue(any("Conta criada" in d for d in descs))
                self.assertTrue(any("my first post" in d for d in descs))
                self.assertTrue(any("@alice_old alterou o username para @alice_new" in d for d in descs))
                self.assertEqual(len(build_timeline(conn, limit=2)), 2)
                self.assertTrue(len(build_timeline(conn, username="bob")) >= 2)
                self.assertTrue(all("(exportação)" not in e["timestamp"] for e in build_timeline(conn, clean=True)))
                self.assertTrue(all("(exportação)" in e["timestamp"] for e in build_timeline(conn, export_only=True)))
                self.assertEqual(len(build_timeline(conn, feed_only=True)), 1)
                self.assertEqual(len(build_timeline(conn, posts_only=True)), 1)
                self.assertEqual(len(build_timeline(conn, stories_only=True)), 0)
                self.assertEqual(len(build_timeline(conn, follow_request=True, me_only=True)), 3)
                self.assertEqual(len(build_timeline(conn, follow_request=True, they_only=True)), 2)
                self.assertEqual(len(build_timeline(conn, unfollow_only=True, me_only=True)), 1)
                fb = build_timeline(conn, follow_back=True)
                self.assertEqual(len(fb), 2)
                self.assertTrue(any("00h16m40s" in e["description"] for e in fb))
            finally:
                conn.close()

    def test_duration_formatting(self) -> None:
        self.assertEqual(_format_duration(3665), "01h01m05s")
        self.assertEqual(_format_duration(15 * 86400), "15 dias")
        self.assertEqual(_format_duration(65 * 86400), "2 meses e 5 dias")
        self.assertEqual(_format_duration(400 * 86400), "1 ano, 1 mês e 5 dias")


if __name__ == "__main__":
    unittest.main()
