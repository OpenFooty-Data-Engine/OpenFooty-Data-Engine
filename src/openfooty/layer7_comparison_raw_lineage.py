"""Join Layer 7 comparison rows to immutable DataSportsAPI raw statistic items.

This is an offline evidence linker. It never changes the comparison ledger, raw payloads,
semantic classifications, or model eligibility. A raw item is selected only when its
provider event ID, raw SHA-256, metric key, and both home/away numeric values agree.
If multiple raw items match, all candidates are retained and the result stays ambiguous.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object: {path}")
    return value


def _numeric_pair(value: Any) -> tuple[Any, Any] | None:
    if not isinstance(value, list) or len(value) != 2:
        return None
    return value[0], value[1]


def _raw_item_count(raw_payload: dict[str, Any]) -> int:
    data = raw_payload.get("data")
    data_items = data if isinstance(data, list) else [data] if isinstance(data, dict) else []
    count = 0
    for data_item in data_items:
        if not isinstance(data_item, dict):
            continue
        for period in data_item.get("periods", []) or []:
            if not isinstance(period, dict):
                continue
            for group in period.get("groups", []) or []:
                if isinstance(group, dict):
                    count += len(group.get("items", []) or [])
    return count


def _raw_candidates(raw_payload: dict[str, Any], metric_key: str, period_filter: str | None = None) -> list[dict[str, Any]]:
    data = raw_payload.get("data")
    data_items = data if isinstance(data, list) else [data] if isinstance(data, dict) else []
    candidates: list[dict[str, Any]] = []
    for data_item in data_items:
        if not isinstance(data_item, dict):
            continue
        for period in data_item.get("periods", []) or []:
            if not isinstance(period, dict):
                continue
            if period_filter is not None and period.get("period") != period_filter:
                continue
            for group in period.get("groups", []) or []:
                if not isinstance(group, dict):
                    continue
                for item in group.get("items", []) or []:
                    if not isinstance(item, dict) or item.get("key") != metric_key:
                        continue
                    home = item.get("home") if isinstance(item.get("home"), dict) else {}
                    away = item.get("away") if isinstance(item.get("away"), dict) else {}
                    candidates.append({
                        "period": period.get("period"),
                        "group_key": group.get("key"),
                        "group_name": group.get("name"),
                        "metric_key": item.get("key"),
                        "metric_name": item.get("name"),
                        "kind": item.get("kind"),
                        "higher_is": item.get("higherIs"),
                        "home": {
                            "display": home.get("display"),
                            "value": home.get("value"),
                            "total": home.get("total"),
                        },
                        "away": {
                            "display": away.get("display"),
                            "value": away.get("value"),
                            "total": away.get("total"),
                        },
                    })
    return candidates


def _load_raw_index(
    archive_dirs: Iterable[str | Path],
    archive_artifact_ids: Iterable[str | int] | None = None,
) -> tuple[dict[tuple[str, str], dict[str, Any]], list[dict[str, Any]]]:
    index: dict[tuple[str, str], dict[str, Any]] = {}
    archive_manifest: list[dict[str, Any]] = []
    artifact_ids = list(archive_artifact_ids or [])
    for archive_index, archive_dir in enumerate(archive_dirs):
        root = Path(archive_dir)
        archive_artifact_id = str(artifact_ids[archive_index]) if archive_index < len(artifact_ids) else None
        report_path = root / "report.json"
        if not report_path.is_file():
            archive_manifest.append({"archive_label": root.name, "status": "MISSING_REPORT"})
            continue
        report = _read_json(report_path)
        snapshot_summary_by_event: dict[str, dict[str, Any]] = {}
        snapshots_path = root / "snapshots.json"
        if snapshots_path.is_file():
            snapshots = _read_json(snapshots_path)
            for summary in snapshots.get("fixture_statistics", []):
                if summary.get("provider_event_id") is not None:
                    snapshot_summary_by_event[str(summary["provider_event_id"])] = summary
        manifests = {
            Path(str(item.get("raw_file", ""))).name: item
            for item in report.get("raw_response_manifest", [])
            if item.get("raw_file")
        }
        archive_record = {
            "archive_label": root.name,
            "archive_artifact_id": archive_artifact_id,
            "qualification_artifact_id": (report.get("qualification_provenance") or {}).get("artifact_id"),
            "generated_at_utc": report.get("generated_at_utc"),
            "snapshot_summary_fixture_count": len(snapshot_summary_by_event),
            "raw_manifest_count": len(manifests),
            "indexed_raw_count": 0,
        }
        for raw_path in sorted((root / "raw").glob("fixture_statistics_*.raw")):
            manifest = manifests.get(raw_path.name)
            if not manifest:
                continue
            event_id = raw_path.stem.removeprefix("fixture_statistics_")
            raw_bytes = raw_path.read_bytes()
            actual_sha = hashlib.sha256(raw_bytes).hexdigest()
            declared_sha = str(manifest.get("sha256") or "")
            record = {
                "provider_event_id": event_id,
                "raw_file": str(Path("raw") / raw_path.name),
                "actual_sha256": actual_sha,
                "declared_sha256": declared_sha,
                "retrieved_at_utc": manifest.get("retrieved_at_utc"),
                "http_status": manifest.get("http_status"),
                "archive_artifact_id": archive_record["archive_artifact_id"],
                "qualification_artifact_id": archive_record["qualification_artifact_id"],
                "snapshot_summary": snapshot_summary_by_event.get(event_id),
                "payload": json.loads(raw_bytes),
                "hash_valid": actual_sha == declared_sha,
            }
            index[(event_id, declared_sha)] = record
            archive_record["indexed_raw_count"] += 1
        archive_manifest.append(archive_record)
    return index, archive_manifest


def build_comparison_raw_lineage(
    ledger_paths: str | Path | Iterable[str | Path],
    archive_dirs: Iterable[str | Path],
    archive_artifact_ids: Iterable[str | int] | None = None,
) -> dict[str, Any]:
    """Create per-comparison raw-item references and preserve unresolved ambiguity.

    Multiple ledgers can be supplied to combine an aggregate-only historical baseline
    with a later per-metric comparison expansion. Aggregate rows remain explicitly
    unlinked when their ledger contains no per-metric values.
    """
    if isinstance(ledger_paths, (str, Path)):
        paths = [Path(ledger_paths)]
    else:
        paths = [Path(path) for path in ledger_paths]
    if not paths:
        raise ValueError("At least one comparison ledger is required.")

    raw_index, archive_manifest = _load_raw_index(archive_dirs, archive_artifact_ids)
    fixture_rows: list[dict[str, Any]] = []
    totals = collections.Counter()
    ledger_manifests: list[dict[str, Any]] = []

    for ledger_path in paths:
        ledger = _read_json(ledger_path)
        ledger_manifests.append({
            "ledger_file": ledger_path.name,
            "report_date": ledger.get("report_date") or ledger.get("generated_at_utc"),
        })
        for fixture in ledger.get("fixtures", []):
            event_id = str(fixture.get("provider_event_id") or "")
            expected_sha = str(fixture.get("raw_sha256") or "")
            metrics = fixture.get("metrics", []) or []
            comparison_records = fixture.get("comparison_records")
            if comparison_records is None:
                comparison_records = len(metrics)
            comparison_records = int(comparison_records or 0)
            detail_count = int(fixture.get("comparison_record_detail_count", len(metrics)) or 0)
            totals["COMPARISON_RECORDS_REPORTED"] += comparison_records
            totals["COMPARISON_ROWS_WITH_METRIC_DETAIL"] += detail_count
            totals["COMPARISON_ROWS_WITHOUT_METRIC_DETAIL"] += max(0, comparison_records - detail_count)

            raw = raw_index.get((event_id, expected_sha))
            common = {
                "provider_event_id": event_id,
                "competition": fixture.get("competition"),
                "ledger_file": ledger_path.name,
                "ledger_report_date": ledger.get("report_date") or ledger.get("generated_at_utc"),
                "comparison_records_reported": comparison_records,
                "comparison_record_detail_count": detail_count,
                "comparison_record_detail_available": detail_count > 0,
                "raw_sha256_expected": expected_sha,
            }
            if raw is None:
                same_event = [value for (candidate_id, _), value in raw_index.items() if candidate_id == event_id]
                fixture_status = "RAW_HASH_MISMATCH" if same_event else "RAW_FIXTURE_NOT_FOUND"
                fixture_row = {
                    **common,
                    "fixture_status": fixture_status,
                    "raw_sha256_observed": sorted({item["actual_sha256"] for item in same_event}),
                    "metric_rows": [],
                }
                totals[fixture_status] += 1
                if detail_count == 0 and comparison_records:
                    totals["RAW_ONLY_AGGREGATE_FIXTURE"] += 1
                fixture_rows.append(fixture_row)
                continue

            fixture_status = "RAW_HASH_VERIFIED" if raw["hash_valid"] else "RAW_HASH_INVALID"
            raw_item_count = _raw_item_count(raw["payload"])
            snapshot_summary = raw["snapshot_summary"]
            summary_entry_count = snapshot_summary.get("statistic_entries") if snapshot_summary is not None else None
            fixture_row = {
                **common,
                "raw_sha256_observed": raw["actual_sha256"],
                "raw_file": raw["raw_file"],
                "raw_retrieved_at_utc": raw["retrieved_at_utc"],
                "raw_http_status": raw["http_status"],
                "archive_artifact_id": raw["archive_artifact_id"],
                "qualification_artifact_id": raw["qualification_artifact_id"],
                "snapshot_summary": ({
                    "status": snapshot_summary.get("status"),
                    "statistic_entries": summary_entry_count,
                    "statistic_observation_count": len(snapshot_summary.get("statistic_observations", []) or []),
                } if snapshot_summary is not None else None),
                "raw_statistic_item_count": raw_item_count,
                "snapshot_summary_matches_raw": (
                    summary_entry_count == raw_item_count if summary_entry_count is not None else None
                ),
                "fixture_status": fixture_status,
                "metric_rows": [],
            }
            totals[fixture_status] += 1
            if not raw["hash_valid"]:
                for metric in metrics:
                    fixture_row["metric_rows"].append({
                        "metric_key": metric.get("metric_key"),
                        "ledger_provider_values": metric.get("provider"),
                        "ledger_comparison_status": metric.get("status"),
                        "raw_candidate_count": 0,
                        "value_matching_candidate_count": 0,
                        "link_status": "RAW_HASH_INVALID",
                        "selected_raw_item": None,
                        "raw_candidates": [],
                    })
                totals["RAW_HASH_INVALID_METRIC_ROWS"] += len(fixture_row["metric_rows"])
                if detail_count == 0 and comparison_records:
                    totals["RAW_ONLY_AGGREGATE_FIXTURE"] += 1
                fixture_rows.append(fixture_row)
                continue
            if snapshot_summary is not None and summary_entry_count != raw_item_count:
                totals["SNAPSHOT_SUMMARY_RAW_COUNT_MISMATCH"] += 1

            for metric in metrics:
                key = str(metric.get("metric_key") or "")
                provider_pair = _numeric_pair(metric.get("provider"))
                candidates = _raw_candidates(raw["payload"], key, metric.get("period"))
                matching = []
                for candidate in candidates:
                    home_value = candidate["home"]["value"]
                    away_value = candidate["away"]["value"]
                    if provider_pair is not None and (home_value, away_value) == provider_pair:
                        matching.append(candidate)

                if len(matching) == 1:
                    match_status = "UNIQUE_VALUE_MATCH"
                elif len(matching) > 1:
                    match_status = "AMBIGUOUS_MULTIPLE_VALUE_MATCHES"
                elif candidates:
                    match_status = "RAW_VALUES_DIFFER_FROM_LEDGER"
                else:
                    match_status = "METRIC_KEY_NOT_IN_RAW"

                totals[match_status] += 1
                totals["METRIC_LINK_ROWS"] += 1
                fixture_row["metric_rows"].append({
                    "metric_key": key,
                    "period": metric.get("period"),
                    "comparison_scope": metric.get("comparison_scope"),
                    "ledger_provider_values": metric.get("provider"),
                    "official_values": metric.get("official"),
                    "provider_total": metric.get("provider_total"),
                    "official_total": metric.get("official_total"),
                    "comparison_scalar_details": metric.get("comparison_scalar_details"),
                    "source_report": metric.get("source_report"),
                    "source_comparison_label": metric.get("source_comparison_label"),
                    "semantic_eligibility": metric.get("semantic_eligibility"),
                    "ledger_comparison_status": metric.get("status"),
                    "raw_candidate_count": len(candidates),
                    "value_matching_candidate_count": len(matching),
                    "link_status": match_status,
                    "selected_raw_item": matching[0] if len(matching) == 1 else None,
                    "raw_candidates": candidates if len(matching) != 1 else [],
                })
            if detail_count == 0 and comparison_records:
                totals["RAW_ONLY_AGGREGATE_FIXTURE"] += 1
            fixture_rows.append(fixture_row)

    return {
        "schema_version": 1,
        "generated_from": "retained_raw_artifacts_and_consolidated_comparison_ledgers",
        "network_requests_made": 0,
        "ledgers": ledger_manifests,
        "archive_manifests": archive_manifest,
        "summary": dict(sorted(totals.items())),
        "fixtures": fixture_rows,
        "decision": (
            "RAW_LINEAGE_LINKED_WITH_EXPLICIT_AMBIGUITY"
            if totals.get("UNIQUE_VALUE_MATCH", 0) or totals.get("AMBIGUOUS_MULTIPLE_VALUE_MATCHES", 0)
            else "RAW_HASH_AUDIT_ONLY"
        ),
        "limitations": [
            "A unique value match identifies a raw observation, not official semantic equivalence.",
            "The comparison status from the original ledger is copied unchanged.",
            "No period or group is selected unless the raw numeric home/away pair uniquely identifies one item.",
            "Multiple matching periods/groups remain ambiguous and all candidates are retained.",
            "Aggregate-only ledger rows without metric-level values cannot be linked individually.",
            "Missing raw observations and hash mismatches are not repaired or inferred.",
            "No metric is approved for model use by this report.",
        ],
    }

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", required=True, action="append", type=Path)
    parser.add_argument("--archive-dir", required=True, action="append", type=Path)
    parser.add_argument("--archive-artifact-id", action="append", default=[])
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.archive_artifact_id and len(args.archive_artifact_id) != len(args.archive_dir):
        parser.error("--archive-artifact-id must be supplied once per --archive-dir")
    report = build_comparison_raw_lineage(args.ledger, args.archive_dir, args.archive_artifact_id)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"summary": report["summary"], "decision": report["decision"], "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()
