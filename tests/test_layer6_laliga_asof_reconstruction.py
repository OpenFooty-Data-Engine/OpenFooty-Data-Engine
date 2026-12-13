import json
import unittest
from pathlib import Path

from src.openfooty.layer6_laliga_asof_validation import (
    validate_laliga_hypermotion_asof_reconstruction,
)

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "data" / "verification" / "datasportsapi_laliga_standings_asof_reconstruction_2026-11-28.json"


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


class Layer6LaligaAsOfReconstructionTests(unittest.TestCase):
    def test_retained_reconstruction_reconciles_and_remains_bounded(self):
        result = validate_laliga_hypermotion_asof_reconstruction(load_report())
        self.assertEqual(result["status"], "PASS_BOUNDED_RECONSTRUCTION")
        self.assertEqual(result["scope"], "TWO_TEAM_TOTALS_AND_ONE_HEAD_TO_HEAD_TIE_ONLY")
        self.assertEqual(result["team_checks"]["albacete"]["played"], 15)
        self.assertEqual(result["team_checks"]["albacete"]["points"], 13)
        self.assertEqual(result["team_checks"]["ad_ceuta"]["played"], 15)
        self.assertEqual(result["team_checks"]["ad_ceuta"]["points"], 5)
        self.assertFalse(result["official_table_capture_timestamp_available"])
        self.assertFalse(result["provider_upstream_lineage_established"])
        self.assertFalse(result["canonical_standings_eligible"])
        self.assertFalse(result["model_feature_eligible"])
        self.assertFalse(result["writes_performed"])
        self.assertEqual(result["issues"], [])

    def test_points_conflict_is_detected(self):
        report = load_report()
        report["reconstruction"]["albacete"]["points"] = 14
        result = validate_laliga_hypermotion_asof_reconstruction(report)
        self.assertEqual(result["status"], "FAIL")
        self.assertIn(
            "albacete:points_does_not_reconcile_to_retained_match_results",
            result["issues"],
        )

    def test_match_on_cutoff_date_is_not_included_as_pre_cutoff(self):
        report = load_report()
        report["reconstruction"]["albacete"]["league_matches_before_cutoff"][0]["date"] = "2026-11-27"
        result = validate_laliga_hypermotion_asof_reconstruction(report)
        self.assertIn("albacete:match_0_not_strictly_before_cutoff", result["issues"])

    def test_non_league_result_cannot_enter_league_total(self):
        report = load_report()
        report["reconstruction"]["ad_ceuta"]["league_matches_before_cutoff"][0]["competition"] = "COPA DEL REY"
        result = validate_laliga_hypermotion_asof_reconstruction(report)
        self.assertIn("ad_ceuta:match_0_competition_not_laliga_hypermotion", result["issues"])

    def test_score_and_result_label_must_agree(self):
        report = load_report()
        report["reconstruction"]["albacete"]["league_matches_before_cutoff"][0]["albacete_result"] = "W"
        result = validate_laliga_hypermotion_asof_reconstruction(report)
        self.assertIn(
            "albacete:match_0_result_label_conflicts_with_score",
            result["issues"],
        )

    def test_exact_official_table_capture_must_not_be_claimed(self):
        report = load_report()
        report["official_sources"]["no_exact_table_capture_timestamp"] = False
        result = validate_laliga_hypermotion_asof_reconstruction(report)
        self.assertIn("official_table_capture_timestamp_limit_not_preserved", result["issues"])

    def test_provider_retrieval_time_must_match_reconstruction_cutoff(self):
        report = load_report()
        report["provider_snapshot"]["raw_retrieved_at_utc"] = "2026-11-27T08:01:40.547612Z"
        result = validate_laliga_hypermotion_asof_reconstruction(report)
        self.assertIn(
            "asof_cutoff_does_not_equal_provider_retrieval_instant",
            result["issues"],
        )

    def test_missing_upstream_lineage_and_controls_remain_fail_closed(self):
        report = load_report()
        report["controls"]["provider_requests_made"] = 1
        report["controls"]["model_features_changed"] = True
        result = validate_laliga_hypermotion_asof_reconstruction(report)
        self.assertIn("provider_requests_were_made", result["issues"])
        self.assertIn("unsafe_control_enabled:model_features_changed", result["issues"])
        self.assertFalse(result["canonical_standings_eligible"])
        self.assertFalse(result["model_feature_eligible"])


if __name__ == "__main__":
    unittest.main()
