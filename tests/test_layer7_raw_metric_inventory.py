import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INVENTORY_PATH = ROOT / "data/verification/layer7_raw_metric_inventory_2026-11-30.json"
REGISTRY_PATH = ROOT / "data/verification/layer7_metric_semantic_registry_2026-11-30.json"
LINEAGE_PATH = ROOT / "data/verification/layer7_full_metric_raw_lineage_2026-11-30.json"


class Layer7RawMetricInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inventory = json.loads(INVENTORY_PATH.read_text(encoding="utf-8"))
        cls.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        cls.lineage = json.loads(LINEAGE_PATH.read_text(encoding="utf-8"))
        cls.metrics = {row["key"]: row for row in cls.inventory["metrics"]}

    def test_inventory_covers_all_50_keys_and_1444_observations(self):
        scope = self.inventory["scope"]
        self.assertEqual(scope["fixture_count"], 11)
        self.assertEqual(len(scope["fixture_ids"]), 11)
        self.assertEqual(scope["unique_metric_keys"], 50)
        self.assertEqual(len(self.metrics), 50)
        self.assertEqual(scope["metric_item_observations"], 1444)
        self.assertEqual(sum(row["observations"] for row in self.metrics.values()), 1444)
        self.assertEqual(scope["provider_group_count"], 7)
        self.assertEqual(set(scope["provider_periods"]), {"all", "period1", "period2"})

    def test_comparison_and_raw_only_scopes_are_separate(self):
        scope = self.inventory["scope"]
        self.assertEqual(scope["comparison_ledger_metric_keys"], 17)
        self.assertEqual(scope["comparison_scope_keys_including_exclusions"], 18)
        self.assertEqual(scope["raw_only_metric_key_count"], 32)
        self.assertEqual(len(self.inventory["comparison_scope_metric_keys"]), 18)
        self.assertEqual(len(self.inventory["raw_only_metric_keys"]), 32)
        self.assertTrue(
            set(self.inventory["comparison_scope_metric_keys"]).isdisjoint(
                self.inventory["raw_only_metric_keys"]
            )
        )
        self.assertEqual(
            set(self.inventory["comparison_scope_metric_keys"])
            | set(self.inventory["raw_only_metric_keys"]),
            set(self.metrics),
        )

    def test_seven_ratio_keys_keep_denominators_and_scope(self):
        ratio = self.inventory["ratio_semantics"]
        self.assertEqual(ratio["all_raw_ratio_metric_count"], 7)
        self.assertEqual(len(ratio["all_raw_ratio_metric_keys"]), 7)
        self.assertEqual(ratio["comparison_scope_ratio_metric_keys"], ["tacklesWon"])
        self.assertEqual(ratio["raw_only_ratio_metric_count"], 6)
        self.assertEqual(len(ratio["raw_only_ratio_metric_keys"]), 6)
        self.assertTrue(ratio["ratio_total_fields_present_for_all_observations"])
        tackles_won = self.metrics["tacklesWon"]
        self.assertEqual(tackles_won["kind"], ["ratio"])
        self.assertEqual(tackles_won["home_total_present"], 33)
        self.assertEqual(tackles_won["away_total_present"], 33)

    def test_percent_value_is_not_reclassified_as_ratio(self):
        metric = self.metrics["duelsWonPercentage"]
        self.assertEqual(metric["kind"], ["value"])
        self.assertEqual(metric["home_total_present"], 0)
        self.assertEqual(metric["away_total_present"], 0)
        self.assertIn(
            "duelsWonPercentage",
            self.inventory["ratio_semantics"]["percent_value_without_numerator_denominator"],
        )

    def test_final_third_ratio_is_only_available_for_full_match_period(self):
        metric = self.metrics["finalThirdPhaseStatistic"]
        self.assertEqual(metric["kind"], ["ratio"])
        self.assertEqual(metric["periods"], ["all"])
        self.assertEqual(metric["home_total_present"], 11)
        self.assertEqual(metric["away_total_present"], 11)

    def test_duplicate_group_keys_are_not_collapsed(self):
        duplicates = {
            row["metric_key"]: set(row["groups"])
            for row in self.inventory["duplicate_group_metric_keys"]
        }
        self.assertEqual(set(duplicates), {"expectedGoals", "saves", "tackles", "totalShots"})
        self.assertEqual(duplicates["saves"], {"goalkeeping", "matchOverview"})
        self.assertEqual(duplicates["tackles"], {"defending", "matchOverview"})
        self.assertEqual(duplicates["totalShots"], {"matchOverview", "shots"})
        self.assertEqual(duplicates["expectedGoals"], {"matchOverview", "shots"})

    def test_fixture_hash_manifest_and_archives_are_pinned(self):
        fixture_manifest = self.inventory["fixture_manifest"]
        self.assertEqual(
            {row["provider_event_id"] for row in fixture_manifest},
            set(self.inventory["scope"]["fixture_ids"]),
        )
        for row in fixture_manifest:
            self.assertEqual(row["http_status"], 200)
            self.assertEqual(len(row["raw_sha256"]), 64)
            self.assertTrue(row["retrieved_at_utc"])
        for archive in self.inventory["source_archives"]:
            self.assertEqual(len(archive["downloaded_zip_sha256"]), 64)
            self.assertTrue(archive["artifact_id"])

    def test_semantic_registry_and_lineage_keep_all_features_blocked(self):
        self.assertFalse(self.inventory["metric_semantics_policy"]["model_eligible"])
        self.assertFalse(self.registry["model_activation_policy"]["all_metrics_model_eligible"])
        self.assertEqual(self.registry["comparison_link_summary"]["unique_raw_item_links"], 51)
        self.assertEqual(self.registry["comparison_link_summary"]["ambiguous_raw_item_links"], 22)
        self.assertEqual(self.registry["comparison_link_summary"]["explicit_period_links"], 6)
        self.assertEqual(self.registry["comparison_link_summary"]["unspecified_period_links"], 67)
        self.assertFalse(self.registry["comparison_link_summary"]["group_identity_stored_in_comparison_ledger"])
        self.assertEqual(self.lineage["period_group_selection_summary"]["group_identity_unresolved_link_rows"], 73)
        self.assertIn("NOT_ESTABLISHED", self.registry["source_independence_status"])
        self.assertIn("NOT_ESTABLISHED", self.lineage["source_independence_status"])

    def test_metric_level_provider_semantics_are_observed_not_assumed(self):
        for metric in self.registry["metrics"]:
            with self.subTest(metric=metric["key"]):
                self.assertEqual(metric["provider_kind"], "value")
                observation = metric["provider_observation"]
                self.assertTrue(observation["groups"])
                self.assertTrue(observation["periods_available"])
                self.assertTrue(observation["higher_is_is_provider_direction_only"])
                self.assertFalse(metric["model_eligible"])
        duplicate = next(row for row in self.registry["metrics"] if row["key"] == "saves")
        self.assertEqual(
            duplicate["provider_observation"]["comparison_group_selection_status"],
            "MULTIPLE_PROVIDER_GROUPS_UNRESOLVED",
        )


if __name__ == "__main__":
    unittest.main()
