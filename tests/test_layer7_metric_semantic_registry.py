import hashlib
import json
import unittest
from pathlib import Path


RAW_SCOPE_PATH = (\n    Path(__file__).resolve().parents[1]\n    / "data"\n    / "verification"\n    / "layer7_raw_item_scope_summary_2026-11-30.json"\n)\n\nREGISTRY_PATH = (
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

    def test_raw_payload_metadata_covers_all_eleven_fixtures(self):
        manifest = self.registry["raw_fixture_manifest"]
        self.assertEqual(len(manifest), 11)
        self.assertEqual(len({row["provider_event_id"] for row in manifest}), 11)
        for row in manifest:
            self.assertEqual(row["http_status"], 200)
            self.assertEqual(len(row["raw_sha256"]), 64)
            self.assertTrue(row["retrieved_at_utc"])

    def test_raw_period_group_kind_and_direction_are_preserved(self):
        summary = self.registry["raw_payload_observation_summary"]
        self.assertEqual(summary["fixture_count"], 11)
        self.assertEqual(summary["fixtures_with_each_listed_key"], 11)
        self.assertEqual(set(summary["periods"]), {"all", "period1", "period2"})
        metrics = {row["key"]: row for row in summary["metrics"]}
        self.assertEqual(metrics["ballPossession"]["groups"], ["matchOverview"])
        self.assertEqual(metrics["ballPossession"]["kind"], "value")
        self.assertEqual(metrics["fouls"]["higher_is"], ["worse"])
        self.assertEqual(metrics["accuratePasses"]["groups"], ["passes"])
        self.assertEqual(metrics["tacklesWon"]["kind"], "ratio")
        self.assertEqual(metrics["tacklesWon"]["home_total_present"], 33)
        self.assertEqual(metrics["tacklesWon"]["away_total_present"], 33)

    def test_comparison_ledger_gaps_are_distinguished_from_raw_payload(self):
        contract = self.registry["source_contract"]
        self.assertTrue(contract["raw_payload_fields_preserved"])
        self.assertIn("period", contract["comparison_ledger_does_not_carry"])
        self.assertIn("kind", contract["comparison_ledger_does_not_carry"])
        self.assertIn("home.total", contract["comparison_ledger_does_not_carry"])
        self.assertFalse(self.registry["policy"]["treat_missing_as_zero"])


    def test_per_metric_raw_lineage_reconciles_to_73_links(self):
        summary = self.registry["raw_lineage_summary"]
        self.assertEqual(summary["comparison_fixtures"], 11)
        self.assertEqual(summary["raw_hashes_verified"], 11)
        self.assertEqual(summary["raw_hash_mismatches"], 0)
        self.assertEqual(summary["metric_link_rows"], 73)
        self.assertEqual(summary["unique_raw_item_links"], 51)
        self.assertEqual(summary["ambiguous_raw_item_links"], 22)
        self.assertEqual(
            sum(row["raw_lineage_link_summary"]["link_rows"] for row in self.registry["metrics"]),
            73,
        )
        self.assertEqual(
            sum(row["raw_lineage_link_summary"]["unique_value_matches"] for row in self.registry["metrics"]),
            51,
        )
        self.assertEqual(
            sum(row["raw_lineage_link_summary"]["ambiguous_value_matches"] for row in self.registry["metrics"]),
            22,
        )
        self.assertTrue(all(row["upstream_lineage_status"] == "UNRESOLVED" for row in self.registry["metrics"]))
        self.assertTrue(all(row["official_source_independence_status"] == "UNRESOLVED" for row in self.registry["metrics"]))

    def test_period_scope_is_not_inferred_from_raw_payload(self):
        metrics = {row["key"]: row for row in self.registry["metrics"]}
        self.assertEqual(
            metrics["totalShots"]["period_scope"]["raw_periods"],
            ["UNSPECIFIED_NULL_PERIOD", "all", "period1", "period2"],
        )
        self.assertFalse(metrics["totalShots"]["period_scope"]["comparison_period_field_present"])
        self.assertIn("NOT_RETAINED", metrics["totalShots"]["period_scope"]["status"])

    def test_conflict_denominators_remain_preserved(self):
        summary = self.registry["comparison_conflict_summary"]
        self.assertEqual(summary["comparison_records"], 75)
        self.assertEqual(summary["conflicting_records"], 8)
        self.assertEqual(summary["scalar_values"], 145)
        self.assertEqual(summary["conflicting_scalar_values"], 13)
        self.assertFalse(summary["conflicts_overwritten"])

    def test_semantic_classifications_do_not_claim_equivalence(self):
        for metric in self.registry["metrics"]:
            with self.subTest(metric=metric["key"]):
                self.assertIn(metric["semantic_classification"], {
                    "UNRESOLVED_CANDIDATE_NOT_APPROVED",
                    "UNRESOLVED_LABEL_ONLY",
                    "UNRESOLVED_CONFLICTS_PRESERVED",
                    "UNRESOLVED",
                    "UNSUPPORTED_METHOD_EQUIVALENCE_NOT_ESTABLISHED",
                })
                self.assertFalse(metric["model_eligible"])


    def test_archived_raw_item_scope_summary_reconciles_to_all_eleven_fixtures(self):
        raw_scope = json.loads(RAW_SCOPE_PATH.read_text(encoding="utf-8"))
        summary = raw_scope["summary"]
        self.assertEqual(summary["comparison_fixture_count"], 11)
        self.assertEqual(summary["verified_raw_hash_count"], 11)
        self.assertEqual(summary["raw_hash_mismatches"], 0)
        self.assertEqual(summary["raw_item_count"], 1444)
        self.assertEqual(summary["distinct_provider_metric_keys"], 50)
        self.assertEqual(summary["comparison_registry_metric_families"], 17)
        self.assertEqual(summary["comparison_registry_raw_item_count"], 656)
        self.assertEqual(summary["duplicate_fixture_period_metric_key_scopes_in_registry_families"], 97)
        self.assertEqual(summary["comparison_metric_link_rows"], 73)
        self.assertEqual(summary["unique_raw_item_links"], 51)
        self.assertEqual(summary["ambiguous_raw_item_links"], 22)
        self.assertEqual(summary["ratio_kind_metric_keys_with_total_fields"], 7)
        self.assertEqual(len(raw_scope["fixtures"]), 11)
        self.assertEqual(len({row["fixture_id"] for row in raw_scope["fixtures"]}), 11)
        lineage = json.loads(
            (REGISTRY_PATH.parents[0] / "layer7_full_metric_raw_lineage_2026-11-30.json").read_text(encoding="utf-8")
        )
        by_id = {row["provider_event_id"]: row for row in lineage["fixtures"]}
        for fixture in raw_scope["fixtures"]:
            with self.subTest(fixture=fixture["fixture_id"]):
                self.assertEqual(fixture["raw_sha256"], by_id[fixture["fixture_id"]]["raw_sha256"])
                self.assertEqual(fixture["raw_item_count"], by_id[fixture["fixture_id"]]["raw_statistic_item_count"])
        for metric in raw_scope["metric_scopes"]:
            registry_metric = next(row for row in self.registry["metrics"] if row["key"] == metric["key"])
            self.assertEqual(registry_metric["raw_payload_scope"], metric)

    def test_duplicate_raw_key_period_scopes_are_not_auto_deduplicated(self):
        raw_scope = json.loads(RAW_SCOPE_PATH.read_text(encoding="utf-8"))
        by_key = {row["key"]: row for row in raw_scope["metric_scopes"]}
        for key in ("saves", "totalShots", "expectedGoals"):
            with self.subTest(metric=key):
                self.assertGreater(by_key[key]["duplicate_fixture_period_scopes"], 0)
                self.assertGreater(len(by_key[key]["groups"]), 1)
        self.assertEqual(self.registry["raw_item_scope_summary"]["duplicate_key_period_scopes"], [
            "saves", "totalShots", "expectedGoals"
        ])
        self.assertFalse(self.registry["raw_item_scope_summary"]["semantic_equivalence_approved"] > 0)

    def test_raw_scope_summary_blob_is_pinned(self):
        raw_bytes = RAW_SCOPE_PATH.read_bytes()
        header = f"blob {len(raw_bytes)}\\0".encode("utf-8")
        expected = hashlib.sha1(header + raw_bytes).hexdigest()
        self.assertEqual(
            self.registry["raw_item_scope_summary"]["source_git_blob_sha1"],
            expected,
        )

    def test_expected_goals_remains_excluded(self):
        metric = next(
            row for row in self.registry["metrics"]
            if row["key"] == "expectedGoals"
        )
        self.assertFalse(metric["model_eligible"])
        self.assertIn("excluded", metric["equivalence"])

    def test_tackles_won_ratio_is_explicitly_excluded(self):
        exclusion = next(
            row for row in self.registry["exclusions"]
            if row["key"] == "tacklesWon"
        )
        self.assertIn("ratio", exclusion["reason"].lower())


if __name__ == "__main__":
    unittest.main()
