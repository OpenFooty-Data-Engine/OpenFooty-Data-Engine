import json
import unittest
from pathlib import Path


REGISTRY_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "verification"
    / "layer7_metric_semantic_registry_2026-11-30.json"
)


class Layer7MetricSemanticRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))

    def test_registry_has_expected_native_metrics(self):
        keys = {row["key"] for row in self.registry["metrics"]}
        self.assertTrue({
            "ballPossession", "passes", "cornerKicks", "offsides", "fouls",
            "saves", "freeKicks", "yellowCards", "totalShots", "shotsOnGoal",
            "shotsOffGoal", "shotsBlocked", "accuratePasses", "bigChances",
            "clearances", "interceptions", "expectedGoals",
        }.issubset(keys))

    def test_no_metric_is_approved_for_model_use(self):
        for metric in self.registry["metrics"]:
            with self.subTest(metric=metric["key"]):
                self.assertFalse(metric["model_eligible"])
                self.assertNotEqual(metric["equivalence"], "approved")

    def test_unknown_semantics_remain_explicit(self):
        for metric in self.registry["metrics"]:
            with self.subTest(metric=metric["key"]):
                self.assertIn("provider_definition", metric)
                self.assertIn("official_definition", metric)
                self.assertIn("equivalence", metric)
                self.assertIn("open_questions", metric)
                self.assertTrue(metric["open_questions"])

    def test_ratio_and_period_fields_are_not_inferred_from_comparison_ledger(self):
        contract = self.registry["source_contract"]
        self.assertIn("period", contract["comparison_ledger_missing_fields"])
        self.assertIn("kind", contract["comparison_ledger_missing_fields"])
        self.assertIn("home.total", contract["comparison_ledger_missing_fields"])
        self.assertIn("away.total", contract["comparison_ledger_missing_fields"])

    def test_expected_goals_remains_excluded(self):
        metric = next(
            row for row in self.registry["metrics"]
            if row["key"] == "expectedGoals"
        )
        self.assertFalse(metric["model_eligible"])
        self.assertIn("excluded", metric["equivalence"])

    def test_empty_statistics_periods_are_not_zero(self):
        self.assertIn("periods=[]", self.registry["source_contract"]["coverage"])
        self.assertFalse(self.registry["policy"]["treat_missing_as_zero"])


if __name__ == "__main__":
    unittest.main()
