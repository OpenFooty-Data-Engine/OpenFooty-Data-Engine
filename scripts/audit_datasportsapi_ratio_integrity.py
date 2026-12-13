"""Offline arithmetic and period-integrity audit for retained DataSportsAPI ratio stats."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import zipfile
from collections import Counter
from pathlib import Path

_PERCENT_RE = re.compile(r"(?P<pct>\d+(?:\.\d+)?)%")


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def audit_archive(archive_path: str | Path) -> dict:
    archive_path = Path(archive_path)
    archive_sha = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    ratio_rows: list[dict] = []
    raw_hash_checks: list[dict] = []
    fixture_metadata: dict[str, dict] = {}

    with zipfile.ZipFile(archive_path) as archive:
        report = json.loads(archive.read("report.json"))
        for fixture in report.get("selected_fixtures", []):
            event_id = str(fixture.get("provider_event_id", ""))
            if event_id:
                fixture_metadata[event_id] = fixture
        manifest = {
            item["raw_file"]: item
            for item in report.get("raw_response_manifest", [])
            if item.get("raw_file")
        }
        raw_names = sorted(
            name for name in archive.namelist()
            if name.startswith("raw/") and name.endswith(".raw")
        )
        for raw_name in raw_names:
            raw_bytes = archive.read(raw_name)
            expected = manifest.get(raw_name, {}).get("sha256")
            actual = hashlib.sha256(raw_bytes).hexdigest()
            raw_hash_checks.append({
                "raw_file": raw_name,
                "expected_sha256": expected,
                "actual_sha256": actual,
                "verified": bool(expected) and expected == actual,
            })
            event_id = raw_name.rsplit("_", 1)[-1].removesuffix(".raw")
            payload = json.loads(raw_bytes)
            data = payload.get("data", {})
            periods = data.get("periods", []) if isinstance(data, dict) else []
            for period in periods:
                if not isinstance(period, dict):
                    continue
                period_name = str(period.get("period") or "UNKNOWN")
                for group in period.get("groups", []) or []:
                    if not isinstance(group, dict):
                        continue
                    group_key = str(group.get("key") or "UNKNOWN")
                    for item in group.get("items", []) or []:
                        if not isinstance(item, dict) or item.get("kind") != "ratio":
                            continue
                        ratio_rows.append({
                            "provider_event_id": event_id,
                            "period": period_name,
                            "group_key": group_key,
                            "metric_key": str(item.get("key") or "UNKNOWN"),
                            "metric_name": item.get("name"),
                            "home": item.get("home") or {},
                            "away": item.get("away") or {},
                        })

    key_stats: dict[str, dict] = {}
    invariant_failures: list[dict] = []
    percentage_deltas: list[float] = []
    percentage_display_count = 0
    zero_denominator_sides = 0

    for row in ratio_rows:
        key = row["metric_key"]
        entry = key_stats.setdefault(key, {
            "metric_key": key,
            "provider_metric_name": row["metric_name"],
            "group_keys": set(),
            "periods": set(),
            "fixture_ids": set(),
            "observations": 0,
            "home_total_present": 0,
            "away_total_present": 0,
            "display_classes": Counter(),
            "zero_denominator_sides": 0,
        })
        entry["group_keys"].add(row["group_key"])
        entry["periods"].add(row["period"])
        entry["fixture_ids"].add(row["provider_event_id"])
        entry["observations"] += 1

        for side in ("home", "away"):
            side_data = row[side]
            value = side_data.get("value")
            total = side_data.get("total")
            display = str(side_data.get("display") or "")
            if total is not None:
                entry[f"{side}_total_present"] += 1
            if not _is_number(value) or not _is_number(total):
                invariant_failures.append({
                    "provider_event_id": row["provider_event_id"],
                    "period": row["period"],
                    "metric_key": key,
                    "side": side,
                    "reason": "VALUE_OR_TOTAL_NOT_FINITE_NUMBER",
                    "value": value,
                    "total": total,
                })
                continue
            if value < 0 or total < 0 or value > total or (total == 0 and value != 0):
                invariant_failures.append({
                    "provider_event_id": row["provider_event_id"],
                    "period": row["period"],
                    "metric_key": key,
                    "side": side,
                    "reason": "NUMERATOR_OUTSIDE_DENOMINATOR_BOUNDS",
                    "value": value,
                    "total": total,
                })
            match = _PERCENT_RE.search(display)
            if match:
                percentage_display_count += 1
                entry["display_classes"]["PERCENT"] += 1
                if total == 0:
                    zero_denominator_sides += 1
                    entry["zero_denominator_sides"] += 1
                else:
                    percentage_deltas.append(
                        abs(float(match.group("pct")) - (100 * value / total))
                    )
            elif "/" in display:
                entry["display_classes"]["FRACTION_WITHOUT_PERCENT"] += 1
            elif display:
                entry["display_classes"]["OTHER"] += 1
            else:
                entry["display_classes"]["EMPTY"] += 1

    period_index = {
        (row["provider_event_id"], row["group_key"], row["metric_key"], row["period"]): row
        for row in ratio_rows
    }
    period_checks = []
    for key in sorted(key_stats):
        eligible_fixtures = set()
        exact_side_checks = 0
        failed_side_checks = []
        for (event_id, group_key, metric_key, period_name), all_row in period_index.items():
            if metric_key != key or period_name != "all":
                continue
            p1 = period_index.get((event_id, group_key, key, "period1"))
            p2 = period_index.get((event_id, group_key, key, "period2"))
            if p1 is None or p2 is None:
                continue
            eligible_fixtures.add(event_id)
            for side in ("home", "away"):
                all_side, first_half, second_half = all_row[side], p1[side], p2[side]
                is_additive = (
                    _is_number(all_side.get("value"))
                    and _is_number(all_side.get("total"))
                    and _is_number(first_half.get("value"))
                    and _is_number(first_half.get("total"))
                    and _is_number(second_half.get("value"))
                    and _is_number(second_half.get("total"))
                    and all_side["value"] == first_half["value"] + second_half["value"]
                    and all_side["total"] == first_half["total"] + second_half["total"]
                )
                if is_additive:
                    exact_side_checks += 1
                else:
                    failed_side_checks.append({
                        "provider_event_id": event_id,
                        "group_key": group_key,
                        "side": side,
                        "all": all_side,
                        "period1": first_half,
                        "period2": second_half,
                    })
        period_checks.append({
            "metric_key": key,
            "fixtures_with_all_and_both_halves": len(eligible_fixtures),
            "side_level_numerator_and_denominator_checks": exact_side_checks,
            "side_level_checks_expected": len(eligible_fixtures) * 2,
            "non_additive_or_invalid_examples": failed_side_checks,
            "status": (
                "EXACT_ADDITIVITY_OBSERVED"
                if eligible_fixtures and not failed_side_checks
                else "NOT_TESTABLE_IN_RETAINED_PERIODS"
                if not eligible_fixtures
                else "REVIEW_REQUIRED"
            ),
        })

    metric_inventory = []
    for key in sorted(key_stats):
        entry = key_stats[key]
        metric_inventory.append({
            "metric_key": key,
            "provider_metric_name": entry["provider_metric_name"],
            "group_keys": sorted(entry["group_keys"]),
            "periods_observed": sorted(entry["periods"]),
            "fixture_count": len(entry["fixture_ids"]),
            "ratio_observation_count": entry["observations"],
            "home_total_present_observations": entry["home_total_present"],
            "away_total_present_observations": entry["away_total_present"],
            "display_classes": dict(sorted(entry["display_classes"].items())),
            "zero_denominator_sides": entry["zero_denominator_sides"],
            "metric_specific_denominator_semantics": "UNVERIFIED",
            "official_metric_equivalence": "NOT_ESTABLISHED",
        })

    fixtures = []
    for event_id in sorted({row["provider_event_id"] for row in ratio_rows}):
        meta = fixture_metadata.get(event_id, {})
        fixtures.append({
            "provider_event_id": event_id,
            "competition": meta.get("competition"),
            "home_team": meta.get("home_team"),
            "away_team": meta.get("away_team"),
            "kickoff_utc": meta.get("kickoff_utc"),
            "ratio_observations": sum(
                row["provider_event_id"] == event_id for row in ratio_rows
            ),
        })

    summary = {
        "raw_payload_count": len(raw_hash_checks),
        "raw_hashes_verified": sum(row["verified"] for row in raw_hash_checks),
        "raw_hash_failures": sum(not row["verified"] for row in raw_hash_checks),
        "fixture_count_with_ratio_observations": len(fixtures),
        "ratio_observation_count": len(ratio_rows),
        "ratio_metric_key_count": len(metric_inventory),
        "home_away_side_value_count": len(ratio_rows) * 2,
        "ratio_value_total_invariant_failures": len(invariant_failures),
        "percentage_display_count": percentage_display_count,
        "percentage_rounding_max_absolute_difference_points": (
            round(max(percentage_deltas), 6) if percentage_deltas else None
        ),
        "percentage_rounding_mean_absolute_difference_points": (
            round(sum(percentage_deltas) / len(percentage_deltas), 6)
            if percentage_deltas else None
        ),
        "zero_denominator_sides": zero_denominator_sides,
        "period_additivity_checks": sum(
            row["side_level_numerator_and_denominator_checks"] for row in period_checks
        ),
        "period_additivity_failures": sum(
            len(row["non_additive_or_invalid_examples"]) for row in period_checks
        ),
    }
    return {
        "schema_version": 1,
        "audit_id": "datasportsapi-ratio-integrity-2026-11-28",
        "source_artifact": {
            "provider": "DataSportsAPI",
            "workflow_run_id": 46112318603,
            "artifact_id": 15250780488,
            "artifact_name": archive_path.name,
            "archive_sha256": archive_sha,
            "generated_at_utc": report.get("generated_at_utc"),
            "statistics_contract_url": "https://datasportsapi.com/docs/fixtures/statistics/",
            "data_model_reference_url": "https://datasportsapi.com/docs/reference/",
            "documentation_checked_on_utc": "2026-11-28",
        },
        "summary": summary,
        "metric_inventory": metric_inventory,
        "period_additivity": period_checks,
        "fixtures": fixtures,
        "raw_hash_checks": raw_hash_checks,
        "invariant_failures": invariant_failures,
        "limitations": [
            "This audit tests retained response arithmetic and internal period consistency only.",
            (
                "The provider contract documents ratio value as successes and total as attempts, "
                "but does not define the metric-specific attempt population for every key."
            ),
            (
                "The finalThirdPhaseStatistic key appears only in the all period in this retained "
                "sample; half-level additivity is not testable for it."
            ),
            (
                "Display percentages are checked against value/total arithmetic, "
                "not an independent event feed."
            ),
            (
                "A passing arithmetic or period-additivity check does not establish official "
                "metric equivalence, completeness, upstream independence or prediction readiness."
            ),
            (
                "No provider requests, canonical writes, source promotion, feature activation, "
                "training, prediction or model-weight changes occurred."
            ),
        ],
        "decision": {
            "ratio_arithmetic_integrity": "PASS" if not invariant_failures else "REVIEW_REQUIRED",
            "period_additivity": (
                "PASS"
                if not summary["period_additivity_failures"] and summary["period_additivity_checks"]
                else "REVIEW_REQUIRED"
            ),
            "metric_semantics_qualification": "INCOMPLETE",
            "canonical_ingestion": False,
            "feature_activation": False,
            "training_enabled": False,
            "prediction_enabled": False,
            "model_weights_changed": False,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = audit_archive(args.archive)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    if result["summary"]["raw_hash_failures"]:
        return 2
    if result["summary"]["ratio_value_total_invariant_failures"]:
        return 3
    if result["summary"]["period_additivity_failures"]:
        return 4
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
