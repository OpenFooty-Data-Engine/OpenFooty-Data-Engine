import unittest

from openfooty.layer7_metric_comparison_gate import compare_metric_observations, generate_layer7_readiness_report


def value_mapping(**overrides):
    mapping = {
        "decision_status": "APPROVED_EQUIVALENT",
        "semantic_definition": "Count of completed passes under the reviewed common definition.",
        "evidence_refs": ["official:definition:passes", "provider:definition:passes"],
        "provider_metric_key": "passes",
        "official_metric_key": "total_passes",
        "provider_period": "all",
        "official_period": "full_match",
        "provider_group_key": "matchOverview",
        "official_group_key": "passing",
        "provider_unit": "count",
        "official_unit": "count",
        "provider_kind": "value",
        "official_kind": "value",
        "provider_side_order": "home_away",
        "official_side_order": "home_away",
    }
    mapping.update(overrides)
    return mapping


def observations(
    *,
    provider_values=(10, 8),
    official_values=(10, 8),
    provider_period="all",
    official_period="full_match",
    provider_group="matchOverview",
    official_group="passing",
    provider_unit="count",
    official_unit="count",
    provider_kind="value",
    official_kind="value",
    provider_side_order="home_away",
    official_side_order="home_away",
):
    provider = {
        "metric_key": "passes",
        "period": provider_period,
        "group_key": provider_group,
        "unit": provider_unit,
        "kind": provider_kind,
        "side_order": provider_side_order,
        "home": {"value": provider_values[0], "total": None},
        "away": {"value": provider_values[1], "total": None},
    }
    official = {
        "metric_key": "total_passes",
        "period": official_period,
        "group_key": official_group,
        "unit": official_unit,
        "kind": official_kind,
        "side_order": official_side_order,
        "home": {"value": official_values[0], "total": None},
        "away": {"value": official_values[1], "total": None},
    }
    return provider, official


class Layer7MetricComparisonGateTests(unittest.TestCase):
    def test_unapproved_or_unreferenced_mapping_fails_closed(self):
        provider, official = observations()
        self.assertEqual(
            compare_metric_observations(provider, official, {})["status"],
            "SEMANTIC_UNRESOLVED",
        )
        mapping = value_mapping(evidence_refs=[])
        self.assertEqual(
            compare_metric_observations(provider, official, mapping)["status"],
            "SEMANTIC_UNRESOLVED",
        )

    def test_exact_count_requires_matching_key_period_group_unit_kind_and_sides(self):
        provider, official = observations()
        result = compare_metric_observations(provider, official, value_mapping())
        self.assertEqual(result["status"], "EXACT")
        self.assertFalse(result["model_eligible"])

    def test_period_or_group_mismatch_is_not_compared(self):
        provider, official = observations(provider_period="period1")
        self.assertEqual(
            compare_metric_observations(provider, official, value_mapping())["status"],
            "SCOPE_MISMATCH",
        )
        provider, official = observations(official_group="match_overview")
        self.assertEqual(
            compare_metric_observations(provider, official, value_mapping())["status"],
            "SCOPE_MISMATCH",
        )

    def test_unit_mismatch_is_not_normalized_implicitly(self):
        provider, official = observations(official_unit="percent")
        self.assertEqual(
            compare_metric_observations(provider, official, value_mapping())["status"],
            "UNIT_MISMATCH",
        )

    def test_percentage_rounding_requires_explicit_tolerance(self):
        provider, official = observations(
            provider_values=(60, 40),
            official_values=(60.1, 39.9),
            provider_unit="percent",
            official_unit="percent",
        )
        mapping = value_mapping(
            provider_metric_key="ballPossession",
            official_metric_key="possession",
            provider_unit="percent",
            official_unit="percent",
            rounding_tolerance="0.1",
        )
        provider["metric_key"] = "ballPossession"
        official["metric_key"] = "possession"
        result = compare_metric_observations(provider, official, mapping)
        self.assertEqual(result["status"], "ROUNDED_EQUIVALENT")

    def test_percentage_difference_without_tolerance_remains_conflict(self):
        provider, official = observations(
            provider_values=(60, 40),
            official_values=(60.1, 39.9),
            provider_unit="percent",
            official_unit="percent",
        )
        mapping = value_mapping(
            provider_metric_key="ballPossession",
            official_metric_key="possession",
            provider_unit="percent",
            official_unit="percent",
        )
        provider["metric_key"] = "ballPossession"
        official["metric_key"] = "possession"
        self.assertEqual(
            compare_metric_observations(provider, official, mapping)["status"],
            "CONFLICT",
        )

    def test_missing_value_is_not_treated_as_zero(self):
        provider, official = observations()
        provider["home"]["value"] = None
        self.assertEqual(
            compare_metric_observations(provider, official, value_mapping())["status"],
            "MISSING_VALUE",
        )

    def test_home_away_orientation_mismatch_is_not_swapped(self):
        provider, official = observations(official_side_order="away_home")
        mapping = value_mapping(official_side_order="away_home")
        self.assertEqual(
            compare_metric_observations(provider, official, mapping)["status"],
            "SIDE_ORIENTATION_MISMATCH",
        )

    def test_existing_conflict_is_preserved(self):
        provider, official = observations()
        self.assertEqual(
            compare_metric_observations(
                provider, official, value_mapping(), existing_status="CONFLICT"
            )["status"],
            "CONFLICT_PRESERVED",
        )

    def ratio_mapping(self, **overrides):
        mapping = value_mapping(
            provider_metric_key="tacklesWon",
            official_metric_key="tackles_won_rate",
            provider_unit="ratio",
            official_unit="ratio",
            provider_kind="ratio",
            official_kind="ratio",
            denominator_equivalence_status="APPROVED_EQUIVALENT",
            provider_denominator_definition="total_tackles_attempted",
            official_denominator_definition="total_tackles_attempted",
            denominator_evidence_refs=["official:ratio-definition"],
        )
        mapping.update(overrides)
        return mapping

    def ratio_observations(self, *, provider_total=20, official_total=20):
        provider, official = observations(
            provider_values=(12, 10),
            official_values=(12, 10),
            provider_unit="ratio",
            official_unit="ratio",
            provider_kind="ratio",
            official_kind="ratio",
        )
        provider["metric_key"] = "tacklesWon"
        official["metric_key"] = "tackles_won_rate"
        provider["denominator_definition"] = "total_tackles_attempted"
        official["denominator_definition"] = "total_tackles_attempted"
        provider["home"]["total"] = provider_total
        provider["away"]["total"] = provider_total
        official["home"]["total"] = official_total
        official["away"]["total"] = official_total
        return provider, official

    def test_ratio_requires_denominator_semantics_evidence(self):
        provider, official = self.ratio_observations()
        mapping = self.ratio_mapping(denominator_equivalence_status="UNRESOLVED")
        self.assertEqual(
            compare_metric_observations(provider, official, mapping)["status"],
            "DENOMINATOR_UNRESOLVED",
        )

    def test_ratio_compares_numerator_and_denominator(self):
        provider, official = self.ratio_observations()
        result = compare_metric_observations(provider, official, self.ratio_mapping())
        self.assertEqual(result["status"], "EXACT")
        provider, official = self.ratio_observations(provider_total=20, official_total=22)
        self.assertEqual(
            compare_metric_observations(provider, official, self.ratio_mapping())["status"],
            "CONFLICT",
        )

    def test_ratio_missing_denominator_is_not_imputed(self):
        provider, official = self.ratio_observations()
        provider["home"]["total"] = None
        self.assertEqual(
            compare_metric_observations(provider, official, self.ratio_mapping())["status"],
            "DENOMINATOR_MISSING",
        )

    def test_ratio_denominator_definition_mismatch_is_rejected(self):
        provider, official = self.ratio_observations()
        official["denominator_definition"] = "total_tackles_won"
        self.assertEqual(
            compare_metric_observations(provider, official, self.ratio_mapping())["status"],
            "DENOMINATOR_MISMATCH",
        )

    def test_report_generation(self):
        report = generate_layer7_readiness_report(
            workstream="engine_layer6_8_evidence",
            status="PENDING",
            test_commands=["python -m pytest tests/test_layer7_metric_comparison_gate.py -v"],
        )
        self.assertEqual(report["schema_version"], 1)
        self.assertEqual(report["workstream"], "engine_layer6_8_evidence")
        self.assertIn("generated_at_utc", report)
        self.assertEqual(report["status"], "PENDING")
        self.assertEqual(report["test_commands"], ["python -m pytest tests/test_layer7_metric_comparison_gate.py -v"])

    def test_report_missing_evidence_is_marked_blocked(self):
        report = generate_layer7_readiness_report(
            workstream="engine_layer6_8_evidence",
            status="BLOCKED",
            blockers=[{"reason": "No provider-native raw lineage available for metric xG."}],
        )
        self.assertEqual(report["status"], "BLOCKED")
        self.assertEqual(len(report["blockers"]), 1)
        self.assertEqual(report["blockers"][0]["reason"], "No provider-native raw lineage available for metric xG.")

    def test_report_incomparable_metrics_are_marked_partial(self):
        report = generate_layer7_readiness_report(
            workstream="engine_layer6_8_evidence",
            status="PARTIAL",
            limitations=[{"metric": "xG", "reason": "Methodology equivalence not documented."}],
        )
        self.assertEqual(report["status"], "PARTIAL")
        self.assertEqual(len(report["limitations"]), 1)
        self.assertEqual(report["limitations"][0]["metric"], "xG")


if __name__ == "__main__":
    unittest.main()
