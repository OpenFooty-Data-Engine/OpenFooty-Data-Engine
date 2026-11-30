import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MATRIX_PATH = ROOT / "data/verification/layer7_official_source_lineage_2026-11-30.json"
REGISTRY_PATH = ROOT / "data/verification/layer7_metric_semantic_registry_2026-11-30.json"


class Layer7OfficialSourceLineageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))
        cls.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))

    def test_all_nine_competitions_have_explicit_source_status(self):
        rows = self.matrix["competitions"]
        self.assertEqual(len(rows), 9)
        self.assertEqual(len({row["competition"] for row in rows}), 9)
        for row in rows:
            with self.subTest(competition=row["competition"]):
                self.assertTrue(row["official_publisher"])
                self.assertTrue(row["provider_evidence_status"])
                self.assertTrue(row["source_urls"])
                self.assertEqual(row["independence_status"], "UNRESOLVED_DATASPORTSAPI_UPSTREAM_UNKNOWN")

    def test_datasportsapi_upstream_is_not_invented(self):
        self.assertEqual(self.matrix["datasportsapi_upstream"]["upstream_collector_identity"],
                         "UNKNOWN_NOT_IDENTIFIED_IN_REVIEWED_PUBLIC_DOCUMENTATION")
        self.assertEqual(self.matrix["aggregate"]["datasportsapi_upstream_identity_known"], 0)
        self.assertEqual(self.matrix["aggregate"]["independence_verified"], 0)

    def test_scope_limited_and_historical_attributions_stay_limited(self):
        by_name = {row["competition"]: row for row in self.matrix["competitions"]}
        self.assertEqual(by_name["La Liga"]["provider_evidence_status"],
                         "CONFIRMED_FOR_LALIGA_FANTASY_PERFORMANCE_METRICS_ONLY")
        self.assertIn("HISTORICAL", by_name["Ligue 1"]["provider_evidence_status"])
        self.assertIn("NOT_IDENTIFIED", by_name["LaLiga Hypermotion"]["official_provider"])
        self.assertIn("BASE_MATCH_STATISTICS_PROVIDER_NOT_IDENTIFIED",
                      by_name["2. Bundesliga"]["official_provider"])

    def test_serie_a_provider_list_is_not_collapsed(self):
        row = next(x for x in self.matrix["competitions"] if x["competition"] == "Serie A")
        self.assertEqual(row["official_provider"], "Kama; Hawk-Eye; Math; Sport")

    def test_no_metric_or_model_readiness_is_approved(self):
        self.assertEqual(self.matrix["aggregate"]["metrics_approved"], 0)
        self.assertEqual(self.registry["registry_status"]["semantic_equivalence_approved"], 0)
        self.assertEqual(self.registry["registry_status"]["model_eligible_metric_families"], 0)

    def test_registry_pins_lineage_review(self):
        ref = self.registry["official_source_lineage"]
        self.assertEqual(ref["source"], "data/verification/layer7_official_source_lineage_2026-11-30.json")
        self.assertEqual(ref["competitions_reviewed"], 9)
        self.assertEqual(ref["datasportsapi_upstream_identity"], "UNKNOWN")
        self.assertEqual(ref["independence_verified"], 0)


if __name__ == "__main__":
    unittest.main()
