from __future__ import annotations

import hashlib
import json
import runpy
import tempfile
import unittest
import zipfile
from pathlib import Path


COMPARE = runpy.run_path(
    str(Path(__file__).parents[1] / "scripts" / "compare_datasportsapi_squad_snapshots.py")
)["compare_snapshots"]


def _archive(path: Path, generated: str, kickoff: str, player: dict) -> None:
    raw = json.dumps({"data": [player]}).encode()
    raw_name = "raw/squad_Test League_123.raw"
    report = {
        "generated_at_utc": generated,
        "raw_response_manifest": [{
            "raw_file": raw_name,
            "sha256": hashlib.sha256(raw).hexdigest(),
        }],
        "squad_snapshots": [{
            "provider_team_id": "123",
            "competition": "Test League",
            "provider_name": "Test FC",
            "canonical_display_name": "Test FC",
            "kickoff_utc": kickoff,
        }],
    }
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("report.json", json.dumps(report))
        archive.writestr(raw_name, raw)


class SquadSnapshotComparisonTests(unittest.TestCase):
    def test_adjacent_comparison_preserves_unknowns_and_kickoff_boundary(self):
        with tempfile.TemporaryDirectory() as directory:
            older = Path(directory) / "older.zip"
            newer = Path(directory) / "newer.zip"
            base = {"id": 1, "injury": None, "suspensions": []}
            updated = {
                "id": 1,
                "injury": {
                    "status": "out",
                    "since": "2026-11-26",
                    "expectedReturn": "2026-12-10",
                    "updatedAt": "2026-11-28T04:00:00Z",
                },
                "suspensions": [{"from": "2026-11-28", "matches": 1}],
            }
            _archive(older, "2026-11-27T06:59:31Z", "2026-11-27T17:30:00Z", base)
            _archive(newer, "2026-11-28T04:55:23Z", "2026-11-27T17:30:00Z", updated)
            report = COMPARE(older, newer)

            self.assertGreater(report["source"]["comparison_interval_hours"], 21)
            self.assertEqual(report["older_snapshot"]["squad_rows_pre_kickoff"], 1)
            self.assertEqual(report["newer_snapshot"]["squad_rows_at_or_after_kickoff"], 1)
            self.assertEqual(report["comparison_totals"]["matched_player_records"], 1)
            self.assertEqual(report["comparison_totals"]["injury_records_added"], 1)
            self.assertEqual(report["comparison_totals"]["suspension_records_changed"], 1)
            self.assertEqual(report["decision"]["layer8_status"], "PARTIAL")
            self.assertFalse(report["decision"]["availability_score_calculated"])
            serialized = json.dumps(report)
            self.assertNotIn('"player_name"', serialized)
            self.assertNotIn('"player_id"', serialized)

    def test_comparison_rejects_non_chronological_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            older = Path(directory) / "older.zip"
            newer = Path(directory) / "newer.zip"
            player = {"id": 1, "injury": None, "suspensions": []}
            _archive(older, "2026-11-28T04:55:23Z", "2026-11-29T10:00:00Z", player)
            _archive(newer, "2026-11-27T06:59:31Z", "2026-11-29T10:00:00Z", player)
            with self.assertRaisesRegex(ValueError, "later retrieval timestamp"):
                COMPARE(older, newer)


if __name__ == "__main__":
    unittest.main()
