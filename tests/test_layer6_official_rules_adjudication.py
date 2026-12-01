import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = ROOT / "data/verification/layer6_official_rules_adjudication_2026-11-30.json"
MANIFEST_PATH = ROOT / "data/verification/layer6_provider_standings_raw_manifest_2026-11-30.json"


class Layer6OfficialRulesAdjudicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        cls.rows = {row["competition"]: row for row in cls.report["competitions"]}
        cls.snapshots = {row["competition"]: row for row in cls.manifest["snapshots"]}

    def test_every_retained_provider_snapshot_has_one_adjudication_row(self):
        self.assertEqual(len(self.rows), 13)
        self.assertEqual(set(self.rows), set(self.snapshots))
        self.assertEqual(self.report["summary"]["competition_snapshots"], 13)

    def test_provider_raw_evidence_is_preserved_exactly(self):
        for competition, snapshot in self.snapshots.items():
            row = self.rows[competition]
            self.assertEqual(row["season_id"], snapshot["season_id"])
            self.assertEqual(row["row_count"], snapshot["row_count"])
            self.assertEqual(row["retrieved_at_utc"], snapshot["retrieved_at_utc"])
            self.assertEqual(row["raw_sha256"], snapshot["raw_sha256"])
            self.assertEqual(row["provider_tie_break_rule"], snapshot["provider_tie_break_rule"])
            self.assertEqual(row["provider_score_unit"], snapshot["score_unit"])

    def test_upstream_and_official_asof_lineage_remain_unknown(self):
        lineage = self.report["provider_archive"]
        self.assertEqual(lineage["upstream_publisher"], "UNKNOWN")
        self.assertEqual(lineage["official_publisher_as_of"], "NOT_EXPOSED")
        self.assertTrue(lineage["provider_http_date_is_not_official_as_of"])
        self.assertTrue(all(row["provider_source_label"] == "upstream" for row in self.rows.values()))
        self.assertTrue(all(not row["canonical_rule_eligible"] for row in self.rows.values()))

    def test_dfl_current_rule_is_conditional_not_provider_equivalent(self):
        for competition in ("Bundesliga", "2. Bundesliga"):
            row = self.rows[competition]
            self.assertEqual(row["official_rule_status"], "VERIFIED_CURRENT_SEASON")
            self.assertEqual(row["provider_rule_equivalence"], "CONDITIONAL_EQUIVALENCE_ONLY")
            self.assertIn("both direct-comparison fixtures", row["in_season_semantics"])

    def test_serie_a_and_segunda_are_partial_final_table_scopes(self):
        serie_a = self.rows["Serie A"]
        self.assertEqual(serie_a["official_rule_status"], "VERIFIED_CURRENT_SEASON_PARTIAL_SCOPE")
        self.assertFalse(serie_a["official_rule_scope_complete"])
        segunda = self.rows["Segunda División"]
        self.assertEqual(segunda["official_rule_status"], "VERIFIED_CURRENT_SEASON_FINAL_CLASSIFICATION")
        self.assertFalse(segunda["official_rule_scope_complete"])
        self.assertIn("fair-play", " ".join(segunda["official_rule_criteria"]).lower())

    def test_primera_article10_is_extracted_as_final_classification_only(self):
        row = self.rows["La Liga"]
        self.assertEqual(row["official_rule_status"], "VERIFIED_CURRENT_SEASON_FINAL_CLASSIFICATION")
        self.assertEqual(row["provider_rule_equivalence"], "INCOMPLETE_OR_NOT_EQUIVALENT")
        self.assertTrue(row["official_rule_scope_complete"])
        self.assertFalse(row["canonical_rule_eligible"])
        self.assertIn("HEAD_TO_HEAD_COMPLETION_TIMING_NOT_SPECIFIED", row["in_season_semantics"])
        extract_path = ROOT / "data/verification/layer6_rfef_primera_rule_extract_2026-12-01.json"
        extract = json.loads(extract_path.read_text(encoding="utf-8"))
        self.assertEqual(extract["articles"]["6"]["grouping"], "SINGLE_GROUP")
        self.assertEqual(extract["articles"]["7"]["regular_matchdays"], 38)
        self.assertEqual(extract["articles"]["10"]["classification_scope"], "FINAL_COMPETITION_CLASSIFICATION")
        self.assertEqual(self.report["summary"]["official_scope_not_extracted"], 0)
        self.assertEqual(self.report["summary"]["partial_or_final_only_current_rule_scopes"], 3)

    def test_provider_zone_labels_are_not_official_split_rules(self):
        row = self.rows["Premiership"]
        self.assertIn("Championship round", row["provider_zone_values"])
        self.assertIn("Relegation Round", row["provider_zone_values"])
        self.assertEqual(row["split_group_semantics"], "NOT_VERIFIED")

    def test_uefa_current_rules_have_ten_criteria_and_provider_is_incomplete(self):
        for competition in ("UEFA Europa League", "UEFA Conference League"):
            row = self.rows[competition]
            self.assertEqual(row["official_rule_status"], "VERIFIED_CURRENT_SEASON")
            self.assertEqual(len(row["official_rule_criteria"]), 10)
            self.assertEqual(row["provider_rule_equivalence"], "INCOMPLETE")
            self.assertFalse(row["canonical_rule_eligible"])
            self.assertIn("Article 27", row["postponement_semantics"])
            self.assertIn("Article 28", row["postponement_semantics"])

    def test_manifest_is_not_rewritten_or_promoted(self):
        self.assertTrue(all(
            row["official_rule_equivalence"] == "NOT_VERIFIED"
            for row in self.manifest["snapshots"]
        ))
        self.assertEqual(self.report["summary"]["canonical_rule_eligible"], 0)


if __name__ == "__main__":
    unittest.main()
