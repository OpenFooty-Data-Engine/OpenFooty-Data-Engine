"""Build a conservative Layer 7 metric-semantic registry from retained evidence."""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping

EXPECTED_METRIC_FAMILIES = 17


class MetricSemanticRegistryError(ValueError):
    """Retained comparison evidence cannot safely produce a metric registry."""


def _is_utc(value: object) -> bool:
    if not isinstance(value, str) or not value.endswith("Z"):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.utcoffset() is not None and parsed.utcoffset().total_seconds() == 0


def build_metric_semantic_registry(
    consolidated: Mapping[str, Any],
    raw_lineage: Mapping[str, Any],
    baseline_audit: Mapping[str, Any],
    *,
    generated_at_utc: str,
) -> dict[str, Any]:
    """Build candidates while leaving unproven definitions, periods and denominators unresolved."""
    if not _is_utc(generated_at_utc):
        raise MetricSemanticRegistryError("generated_at_utc must be an explicit UTC timestamp")
    fixtures = consolidated.get("fixtures")
    lineage_fixtures = raw_lineage.get("fixtures")
    if not isinstance(fixtures, list) or not isinstance(lineage_fixtures, list):
        raise MetricSemanticRegistryError("consolidated fixtures and raw-lineage fixtures are required")

    link_statuses: dict[str, Counter[str]] = defaultdict(Counter)
    periods: dict[str, set[str]] = defaultdict(set)
    link_rows = 0
    for fixture in lineage_fixtures:
        for item in fixture.get("metrics") or []:
            key = str(item.get("metric_key") or "").strip()
            if not key:
                raise MetricSemanticRegistryError("raw metric lineage row has no provider-native key")
            link_statuses[key][str(item.get("link_status") or "UNKNOWN")] += 1
            periods[key].add("UNSPECIFIED_NULL_PERIOD" if item.get("period") is None else str(item["period"]))
            link_rows += 1

    comparisons: dict[str, Counter[str]] = defaultdict(Counter)
    labels: dict[str, str] = {}
    official_urls: dict[str, set[str]] = defaultdict(set)
    excluded: dict[str, list[str]] = defaultdict(list)
    side_values: set[str] = set()
    for fixture in fixtures:
        for item in fixture.get("metrics") or []:
            key = str(item.get("metric_key") or "").strip()
            if not key:
                raise MetricSemanticRegistryError("comparison row has no provider-native key")
            labels.setdefault(key, str(item.get("label") or key))
            comparisons[key][str(item.get("status") or "UNKNOWN")] += 1
            if isinstance(item.get("provider"), list) and isinstance(item.get("official"), list):
                side_values.add(key)
            url = fixture.get("official_match_statistics_url")
            if url:
                official_urls[key].add(str(url))
        for item in fixture.get("excluded_metrics") or []:
            key = str(item.get("metric_key") or "").strip()
            if key:
                excluded[key].append(str(item.get("reason") or "No exclusion reason retained."))

    field_definitions = {
        str(item["provider_key"]): {
            "official_label": str(item.get("official_label") or ""),
            "definition": str(item.get("definition") or ""),
            "source_type": "RETAINED_OFFICIAL_MATCH_LIVE_FEED_AUDIT",
            "source_path": "data/verification/datasportsapi_official_match_statistics_audit_2026-11-27.json",
        }
        for item in baseline_audit.get("field_mapping", [])
        if item.get("provider_key")
    }
    keys = sorted(link_statuses)
    if len(keys) != EXPECTED_METRIC_FAMILIES:
        raise MetricSemanticRegistryError(
            f"expected {EXPECTED_METRIC_FAMILIES} metric families from raw lineage, found {len(keys)}"
        )
    records: list[dict[str, Any]] = []
    for key in keys:
        definition = field_definitions.get(key)
        period_set = periods[key]
        period_scope = (
            "MIXED_EXPLICIT_AND_NULL_PERIODS"
            if "UNSPECIFIED_NULL_PERIOD" in period_set and len(period_set) > 1
            else "EXPLICIT_PERIODS_RETAINED"
            if period_set != {"UNSPECIFIED_NULL_PERIOD"}
            else "PERIOD_UNSPECIFIED_IN_RAW_LINK_LEDGER"
        )
        if key == "expectedGoals":
            semantic_status = "UNSUPPORTED_METHOD_EQUIVALENCE_NOT_ESTABLISHED"
            unit_candidate = "MODEL_DERIVED_VALUE"
        elif key in {"passes", "accuratePasses"}:
            semantic_status = "UNRESOLVED_CONFLICTS_RETAINED"
            unit_candidate = "COUNT_CANDIDATE"
        elif key == "fouls":
            semantic_status = "UNRESOLVED_OFFICIAL_LABEL_SCOPE"
            unit_candidate = "COUNT_CANDIDATE"
        elif key in {"totalShots", "shotsOnGoal"}:
            semantic_status = "UNRESOLVED_PERIOD_SCOPE_OR_RAW_LINK_AMBIGUITY"
            unit_candidate = "COUNT_CANDIDATE"
        else:
            semantic_status = "UNRESOLVED_OFFICIAL_DEFINITION_NOT_RETAINED"
            unit_candidate = "PERCENT_CANDIDATE" if key == "ballPossession" else "COUNT_CANDIDATE"
        records.append({
            "provider_native_key": key,
            "provider_native_label": labels.get(key, key),
            "canonical_metric_candidate": {
                "totalShots": "total_shots",
                "shotsOnGoal": "shots_on_target",
                "yellowCards": "yellow_cards",
                "saves": "saves",
                "ballPossession": "possession_percentage",
                "fouls": "fouls",
                "offsides": "offsides",
                "cornerKicks": "corner_kicks",
                "expectedGoals": "expected_goals",
                "passes": "total_passes",
                "freeKicks": "free_kicks_won",
                "shotsOffGoal": "shots_off_target",
                "shotsBlocked": "blocked_shots",
                "accuratePasses": "accurate_passes",
                "bigChances": "big_chances",
                "clearances": "clearances",
                "interceptions": "interceptions",
            }[key],
            "official_source_definition": definition,
            "official_source_definition_status": "PARTIAL_RETAINED" if definition else "NOT_RETAINED",
            "period": {
                "observed_values": sorted(period_set),
                "scope_status": period_scope,
            },
            "unit": {
                "candidate": unit_candidate,
                "status": "UNVERIFIED",
            },
            "team_side_scope": {
                "candidate": "HOME_AWAY_PAIR" if key in side_values else None,
                "status": "OBSERVED_IN_COMPARISON" if key in side_values else "NOT_AVAILABLE",
            },
            "ratio_denominator": {
                "value": None,
                "status": "NOT_RETAINED_OR_NOT_APPLICABLE",
            },
            "raw_lineage": {
                "link_rows": sum(link_statuses[key].values()),
                "unique_value_matches": link_statuses[key]["UNIQUE_VALUE_MATCH"],
                "ambiguous_value_matches": link_statuses[key]["AMBIGUOUS_MULTIPLE_VALUE_MATCHES"],
                "comparison_status_counts": dict(sorted(comparisons[key].items())),
                "official_statistics_urls": sorted(official_urls[key]),
            },
            "semantic_classification": semantic_status,
            "feature_eligible": False,
        })

    return {
        "schema_version": 1,
        "registry_id": "layer7-metric-semantic-registry-2026-11-30",
        "generated_at_utc": generated_at_utc,
        "sources": {
            "consolidated_comparisons": "data/verification/datasportsapi_official_statistics_consolidated_2026-11-28.json",
            "raw_lineage": "data/verification/layer7_full_metric_raw_lineage_2026-11-30.json",
            "baseline_field_definitions": "data/verification/datasportsapi_official_match_statistics_audit_2026-11-27.json",
        },
        "summary": {
            "metric_family_count": len(records),
            "raw_metric_link_rows": link_rows,
            "unique_raw_item_links": raw_lineage.get("summary", {}).get("unique_raw_item_links"),
            "ambiguous_raw_item_links": raw_lineage.get("summary", {}).get("ambiguous_raw_item_links"),
            "official_definitions_retained": sum(row["official_source_definition"] is not None for row in records),
            "semantic_equivalence_approved": 0,
            "feature_eligible_metric_families": 0,
            "comparison_conflicts_preserved": consolidated.get("totals", {}).get("conflicting_records"),
            "scalar_conflicts_preserved": consolidated.get("totals", {}).get("conflicting_scalar_values"),
            "reported_observed_metric_families": consolidated.get("scope", {}).get("observed_metric_families"),
            "reported_family_count_matches_registry": consolidated.get("scope", {}).get("observed_metric_families") == len(records),
        },
        "records": records,
        "excluded_candidates": [
            {
                "provider_native_key": "tacklesWon",
                "canonical_metric_candidate": "tackles_won",
                "semantic_classification": "UNRESOLVED_RATIO_DENOMINATOR_MISMATCH",
                "ratio_denominator": None,
                "reason": "Official comparison reported counts and percentages while the provider field was a ratio; denominator equivalence was not established.",
                "feature_eligible": False,
            },
        ],
        "decision": {
            "layer7_status": "IN_PROGRESS",
            "metric_semantics_approved": False,
            "upstream_independence_verified": False,
            "expected_goals_model_eligible": False,
            "conflicts_auto_corrected": False,
            "missing_values_imputed": False,
            "feature_activation": False,
            "training_enabled": False,
            "prediction_enabled": False,
            "model_weights_changed": False,
        },
        "guardrails": {
            "network_requests_made": 0,
            "natural_collection_performed": False,
            "raw_payloads_modified": False,
            "conflicting_values_overwritten": False,
            "similar_metric_labels_treated_as_equivalent": False,
        },
        "limitations": [
            "Only two provider fields have a retained official definition in the baseline field-mapping audit.",
            "Most official source pages are retained as comparison evidence, not formal field-definition specifications.",
            "Period, unit and ratio denominator remain unverified unless an exact source definition is retained.",
            "Raw-item links prove correspondence, not semantic equivalence; ambiguous links remain unresolved.",
            "The report claims 17 observed metric families; the registry count is reconciled against 17 raw-lineage keys and must not be broadened from excluded candidates.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--consolidated", required=True)
    parser.add_argument("--raw-lineage", required=True)
    parser.add_argument("--baseline-audit", required=True)
    parser.add_argument("--generated-at-utc", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    consolidated = json.loads(Path(args.consolidated).read_text(encoding="utf-8"))
    raw_lineage = json.loads(Path(args.raw_lineage).read_text(encoding="utf-8"))
    baseline_audit = json.loads(Path(args.baseline_audit).read_text(encoding="utf-8"))
    report = build_metric_semantic_registry(
        consolidated, raw_lineage, baseline_audit, generated_at_utc=args.generated_at_utc
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
