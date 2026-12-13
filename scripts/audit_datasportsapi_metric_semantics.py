"""Offline semantic-shape inventory for retained DataSportsAPI statistics payloads."""
from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from collections import Counter
from pathlib import Path


def _display_class(value: object) -> str:
    text = str(value or "").strip().casefold()
    if not text:
        return "EMPTY"
    if "%" in text and "/" in text:
        return "FRACTION_AND_PERCENT_DISPLAY"
    if "%" in text:
        return "PERCENT_DISPLAY"
    if "km" in text:
        return "KILOMETRE_DISPLAY_HINT"
    if any(char in text for char in ".eE"):
        return "DECIMAL_DISPLAY"
    if text.isdigit():
        return "INTEGER_DISPLAY"
    return "OTHER_DISPLAY"


def audit_archive(archive_path: str | Path) -> dict:
    archive_path = Path(archive_path)
    archive_sha = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    metrics: dict[str, dict] = {}
    fixtures = []
    raw_hash_checks = []
    with zipfile.ZipFile(archive_path) as archive:
        report = json.loads(archive.read("report.json"))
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
            payload = json.loads(raw_bytes)
            data = payload.get("data", {})
            periods = data.get("periods", []) if isinstance(data, dict) else []
            fixture_observations = 0
            fixture_keys = set()
            for period in periods:
                if not isinstance(period, dict):
                    continue
                period_name = str(period.get("period") or "UNKNOWN")
                for group in period.get("groups", []) or []:
                    if not isinstance(group, dict):
                        continue
                    group_key = str(group.get("key") or "UNKNOWN")
                    group_name = str(group.get("name") or "UNKNOWN")
                    for item in group.get("items", []) or []:
                        if not isinstance(item, dict):
                            continue
                        key = str(item.get("key") or "")
                        if not key:
                            continue
                        entry = metrics.setdefault(key, {
                            "metric_key": key,
                            "provider_metric_name": item.get("name"),
                            "provider_kind_values": set(),
                            "higher_is_values": set(),
                            "group_keys": set(),
                            "group_names": set(),
                            "periods": set(),
                            "fixture_ids": set(),
                            "observations": 0,
                            "home_value_types": set(),
                            "away_value_types": set(),
                            "home_total_present": 0,
                            "away_total_present": 0,
                            "home_display_classes": Counter(),
                            "away_display_classes": Counter(),
                        })
                        entry["provider_kind_values"].add(str(item.get("kind")))
                        entry["higher_is_values"].add(str(item.get("higherIs")))
                        entry["group_keys"].add(group_key)
                        entry["group_names"].add(group_name)
                        entry["periods"].add(period_name)
                        entry["fixture_ids"].add(raw_name.rsplit("_", 1)[-1].removesuffix(".raw"))
                        entry["observations"] += 1
                        fixture_observations += 1
                        fixture_keys.add(key)
                        for side in ("home", "away"):
                            side_data = item.get(side) or {}
                            value = side_data.get("value")
                            entry[f"{side}_value_types"].add(
                                type(value).__name__ if value is not None else "null"
                            )
                            if side_data.get("total") is not None:
                                entry[f"{side}_total_present"] += 1
                            entry[f"{side}_display_classes"][
                                _display_class(side_data.get("display"))
                            ] += 1
            fixtures.append({
                "raw_file": raw_name,
                "provider_event_id": raw_name.rsplit("_", 1)[-1].removesuffix(".raw"),
                "observation_count": fixture_observations,
                "distinct_metric_keys": len(fixture_keys),
                "raw_sha256_verified": raw_hash_checks[-1]["verified"],
            })

    inventory = []
    for key in sorted(metrics):
        item = metrics[key]
        kinds = sorted(item["provider_kind_values"])
        inventory.append({
            "metric_key": key,
            "provider_metric_name": item["provider_metric_name"],
            "provider_kind_values": kinds,
            "higher_is_values": sorted(item["higher_is_values"]),
            "group_keys": sorted(item["group_keys"]),
            "group_names": sorted(item["group_names"]),
            "periods": sorted(item["periods"]),
            "fixture_count": len(item["fixture_ids"]),
            "observation_count": item["observations"],
            "home_value_types": sorted(item["home_value_types"]),
            "away_value_types": sorted(item["away_value_types"]),
            "home_total_present_observations": item["home_total_present"],
            "away_total_present_observations": item["away_total_present"],
            "home_display_classes": dict(sorted(item["home_display_classes"].items())),
            "away_display_classes": dict(sorted(item["away_display_classes"].items())),
            "semantic_qualification": "UNQUALIFIED_PROVIDER_NATIVE_ONLY",
            "denominator_semantics": (
                "API_DOCS_CONFIRM_VALUE_OVER_TOTAL_RATIO_STRUCTURE; "
                "METRIC_SPECIFIC_DENOMINATOR_POPULATION_UNVERIFIED"
                if "ratio" in kinds
                else "NOT_EXPOSED_OR_NOT_APPLICABLE_IN_RETAINED_PAYLOADS"
            ),
            "official_equivalence": "NOT_ESTABLISHED_BY_THIS_AUDIT",
        })

    summary = {
        "archive_sha256": archive_sha,
        "raw_payload_count": len(raw_hash_checks),
        "raw_hashes_verified": sum(row["verified"] for row in raw_hash_checks),
        "raw_hash_failures": sum(not row["verified"] for row in raw_hash_checks),
        "fixture_count": len(fixtures),
        "observation_count": sum(row["observation_count"] for row in fixtures),
        "distinct_metric_key_count": len(inventory),
        "provider_kind_counts": dict(sorted(Counter(
            kind for row in inventory for kind in row["provider_kind_values"]
        ).items())),
        "ratio_metric_count": sum("ratio" in row["provider_kind_values"] for row in inventory),
        "value_metric_count": sum("value" in row["provider_kind_values"] for row in inventory),
        "metrics_with_mixed_provider_kinds": [
            row["metric_key"] for row in inventory if len(row["provider_kind_values"]) > 1
        ],
        "all_metrics_unqualified": all(
            row["semantic_qualification"] == "UNQUALIFIED_PROVIDER_NATIVE_ONLY"
            for row in inventory
        ),
    }
    return {
        "schema_version": 1,
        "audit_id": "datasportsapi-provider-metric-semantics-inventory-2026-11-28",
        "source": {
            "provider": "DataSportsAPI",
            "workflow_run_id": 45956895120,
            "artifact_id": 15178948035,
            "artifact_name": archive_path.name,
            "artifact_sha256": archive_sha,
            "provider_retrieval_window_utc": "2026-11-27",
            "statistics_contract_documentation": "https://datasportsapi.com/docs/fixtures/statistics/",
            "documentation_checked_on_utc": "2026-11-28",
        },
        "summary": summary,
        "fixtures": sorted(fixtures, key=lambda row: row["provider_event_id"]),
        "metric_inventory": inventory,
        "raw_hash_checks": sorted(raw_hash_checks, key=lambda row: row["raw_file"]),
        "limitations": [
            "This inventory describes retained provider-native response structure only.",
            "The published statistics contract documents ratio values as a numerator in value and a denominator in total, with a fraction-and-percentage display example.",
            "The contract example does not define the metric-specific population counted by total for every ratio key.",
            "Display suffixes and metric labels are not independently validated unit definitions.",
            "A ratio kind and populated total field do not prove the denominator's football meaning.",
            "The higherIs field is recorded as provider metadata, not accepted as a model utility direction.",
            "Period labels are retained verbatim; their exact time boundaries are not established here.",
            "No official cross-source equivalence, accuracy, completeness or prediction readiness is inferred.",
            "No provider calls, canonical writes, feature activation, scoring, training or prediction are performed.",
        ],
        "decision": {
            "layer7_metric_semantics_status": "INCOMPLETE",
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
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if result["summary"]["raw_hash_failures"]:
        return 2
    if result["summary"]["observation_count"] != 1433:
        return 3
    if result["summary"]["distinct_metric_key_count"] != 50:
        return 4
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
