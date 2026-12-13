import json
import tempfile
import unittest
from pathlib import Path

from openfooty.layer6_standings_lineage import build_standings_record_lineage


MANIFEST_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "verification"
    / "layer6_provider_standings_raw_manifest_2026-11-30.json"
)


class Layer6StandingsRecordLineageTests(unittest.TestCase):
    def test_builds_deterministic_row_references_from_retained_archive(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            raw_dir = root / "raw"
            raw_dir.mkdir()
            raw_name = "standings_Test League_123.raw"
            raw_payload = {
                "data": [
                    {
                        "name": "Test League 26/27",
                        "tieBreakRule": "Goal difference; goals scored",
                        "scoreUnit": "goals",
                        "rows": [
                            {
                                "position": 1,
                                "team": {"id": 99, "name": "Test FC"},
                                "played": 10,
                                "wins": 8,
                                "draws": 1,
                                "losses": 1,
                                "scoresFor": 20,
                                "scoresAgainst": 5,
                                "scoreDifference": 15,
                                "points": 25,
                            }
                        ],
                    }
                ]
            }
            (raw_dir / raw_name).write_text(
                json.dumps(raw_payload), encoding="utf-8"
            )
            raw_sha = "a" * 64
            (root / "report.json").write_text(
                json.dumps(
                    {
                        "raw_response_manifest": [
                            {
                                "raw_file": f"raw/{raw_name}",
                                "sha256": raw_sha,
                                "retrieved_at_utc": "2026-11-27T07:00:00Z",
                                "http_status": 200,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            (root / "snapshots.json").write_text(
                json.dumps(
                    {
                        "standings_snapshots": [
                            {
                                "competition": "Test League",
                                "league_id": "10",
                                "season_id": "123",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )

            result = build_standings_record_lineage(root, artifact_id=12345)
            self.assertEqual(result["snapshot_count"], 1)
            self.assertEqual(result["record_count"], 1)
            record = result["records"][0]
            self.assertEqual(record["provider_team_id"], "99")
            self.assertEqual(record["row_index"], 0)
            self.assertEqual(record["points"], 25)
            self.assertEqual(record["raw_sha256"], raw_sha)
            self.assertEqual(record["retrieved_at_utc"], "2026-11-27T07:00:00Z")
            self.assertEqual(record["upstream_lineage_status"], "UNKNOWN")
            self.assertEqual(result["network_requests_made"], 0)
            self.assertEqual(result["lineage_boundary"]["provider_snapshot_lineage"], "RECOVERED")

    def test_reports_missing_raw_manifest_without_inventing_lineage(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "raw").mkdir()
            (root / "raw" / "standings_Test League_123.raw").write_text(
                json.dumps({"data": [{"rows": []}]}), encoding="utf-8"
            )
            (root / "report.json").write_text(
                json.dumps({"raw_response_manifest": []}), encoding="utf-8"
            )
            (root / "snapshots.json").write_text(
                json.dumps({"standings_snapshots": []}), encoding="utf-8"
            )
            result = build_standings_record_lineage(root)
            self.assertEqual(result["snapshot_count"], 0)
            self.assertEqual(result["record_count"], 0)
            self.assertEqual(
                result["unresolved_issues"],
                ["missing_raw_manifest:standings_Test League_123.raw"],
            )

    def test_preserves_provider_tiebreak_and_score_unit_at_snapshot_level(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            raw_dir = root / "raw"
            raw_dir.mkdir()
            raw_name = "standings_Test League_123.raw"
            (raw_dir / raw_name).write_text(
                json.dumps(
                    {
                        "data": [
                            {
                                "name": "Test League 26/27",
                                "tieBreakRule": "Points; goal difference",
                                "scoreUnit": "goals",
                                "rows": [],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            (root / "report.json").write_text(
                json.dumps(
                    {
                        "raw_response_manifest": [
                            {
                                "raw_file": f"raw/{raw_name}",
                                "sha256": "b" * 64,
                                "retrieved_at_utc": "2026-11-27T07:00:00Z",
                                "http_status": 200,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            (root / "snapshots.json").write_text(
                json.dumps(
                    {
                        "standings_snapshots": [
                            {
                                "competition": "Test League",
                                "league_id": "10",
                                "season_id": "123",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            result = build_standings_record_lineage(root)
            self.assertEqual(
                result["snapshots"][0]["tie_break_rule"],
                "Points; goal difference",
            )
            self.assertEqual(result["snapshots"][0]["score_unit"], "goals")

    def test_retained_standings_manifest_has_consistent_snapshot_hashes(self):
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        snapshots = manifest["snapshots"]
        self.assertEqual(len(snapshots), 13)
        self.assertEqual(
            manifest["summary"]["total_standing_rows"],
            sum(item["row_count"] for item in snapshots),
        )
        self.assertEqual(manifest["summary"]["total_standing_rows"], 282)
        for snapshot in snapshots:
            with self.subTest(competition=snapshot["competition"]):
                self.assertEqual(snapshot["http_status"], 200)
                self.assertEqual(len(snapshot["raw_sha256"]), 64)
                self.assertEqual(snapshot["official_rule_equivalence"], "NOT_VERIFIED")


if __name__ == "__main__":
    unittest.main()
