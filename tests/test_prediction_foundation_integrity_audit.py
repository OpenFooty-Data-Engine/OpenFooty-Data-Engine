from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.build_prediction_foundation_integrity_audit import (
    INPUTS,
    build_audit,
    write_audit,
)

ROOT = Path(__file__).resolve().parents[1]


class PredictionFoundationIntegrityAuditTests(unittest.TestCase):
    def test_current_baseline_fails_closed_on_unresolved_identity_and_fixture_evidence(self):
        report = build_audit(ROOT)
        summary = report["summary"]
        self.assertEqual(summary["competition_season_rows"], 8)
        self.assertEqual(summary["competition_seasons_prediction_ready"], 0)
        self.assertEqual(summary["canonical_teams"], 156)
        self.assertEqual(summary["official_profile_evidence_reviewed"], 138)
        self.assertEqual(summary["official_profile_evidence_pending"], 18)
        self.assertEqual(summary["approved_provider_api_links"], 0)
        self.assertEqual(summary["cross_source_fixture_candidates"], 380)
        self.assertEqual(summary["cross_source_fixture_candidates_with_canonical_id"], 0)
        self.assertEqual(summary["cross_source_fixture_rows_missing_source_timezone"], 380)
        self.assertEqual(report["gates"]["cross_source_fixture_identity"]["status"], "BLOCKED")
        self.assertEqual(report["gates"]["cross_source_fixture_identity"]["source_record_rows"], 760)
        self.assertEqual(report["gates"]["cross_source_fixture_identity"]["valid_source_record_hashes"], 760)
        self.assertEqual(report["gates"]["cross_source_fixture_identity"]["valid_retrieval_timestamps_with_offset"], 760)
        self.assertEqual(report["gates"]["cross_source_fixture_identity"]["valid_kickoff_timestamps_with_offset"], 760)
        self.assertEqual(report["gates"]["cross_source_fixture_identity"]["missing_source_ids"], 0)
        self.assertEqual(report["gates"]["cross_source_fixture_identity"]["missing_source_fixture_ids"], 0)
        lifecycle = report["gates"]["historical_lifecycle_and_provenance"]
        self.assertEqual(lifecycle["played"], 480)
        self.assertEqual(lifecycle["scheduled"], 280)
        self.assertEqual(lifecycle["unknown"], 0)
        self.assertEqual(lifecycle["source_correction_lineage"], "not supplied")
        self.assertEqual(report["gates"]["competition_season_scope"]["status"], "BLOCKED")

    def test_kickoff_conflicts_and_candidate_matches_are_separately_counted(self):
        report = build_audit(ROOT)
        decisions = report["gates"]["cross_source_fixture_identity"]["kickoff_decision_counts"]
        states = report["gates"]["cross_source_fixture_identity"]["identity_status_counts"]
        self.assertEqual(decisions["EXACT_UTC_MATCH"], 329)
        self.assertEqual(decisions["KICKOFF_CONFLICT"], 51)
        self.assertEqual(states["candidate"], 329)
        self.assertEqual(states["blocked"], 51)

    def test_historical_form_audit_does_not_hide_venue_history_gaps_or_staleness(self):
        report = build_audit(ROOT)
        history = report["gates"]["historical_form_freshness"]
        self.assertEqual(history["team_sides_with_ten_pre_kickoff_matches"], 540)
        self.assertEqual(history["team_sides_evaluated"], 540)
        self.assertEqual(history["same_venue_sides_incomplete"], [
            {"team": "Coventry City", "side_count": 27, "available_same_venue_matches": 5},
            {"team": "Hull City", "side_count": 27, "available_same_venue_matches": 5},
            {"team": "Ipswich Town", "side_count": 27, "available_same_venue_matches": 5},
        ])
        self.assertEqual(history["last_played_kickoff_utc"], "2026-11-08T16:30:00Z")

    def test_policy_preserves_no_imputation_unlimited_fixtures_and_disabled_model(self):
        report = build_audit(ROOT)
        policy = report["policy"]
        self.assertTrue(policy["missing_data_is_not_imputed"])
        self.assertTrue(policy["no_fixture_count_cap"])
        self.assertFalse(policy["training_enabled"])
        self.assertFalse(policy["prediction_enabled"])
        self.assertFalse(policy["model_weights_changed"])

    def test_source_inputs_are_hash_pinned(self):
        report = build_audit(ROOT)
        self.assertEqual(set(report["source_files"]), set(INPUTS))
        self.assertTrue(all(len(row["git_blob_sha1"]) == 40 for row in report["source_files"].values()))

    def test_committed_baseline_matches_current_source_rebuild(self):
        committed_path = ROOT / "diagnostics/prediction_foundation_integrity_baseline_2026-12-02.json"
        committed = json.loads(committed_path.read_text(encoding="utf-8"))
        self.assertEqual(committed, build_audit(ROOT))

    def test_committed_baseline_is_reproducible(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for relative in INPUTS.values():
                destination = root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes((ROOT / relative).read_bytes())
            report = write_audit(root)
            committed = json.loads((root / "diagnostics/prediction_foundation_integrity_baseline_2026-12-02.json").read_text())
            self.assertEqual(committed, report)


if __name__ == "__main__":
    unittest.main()
