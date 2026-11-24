"""Offline change detection between retained Open-matchday fixture snapshots."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

CHANGE_TYPES = (
    "new_in_latest_snapshot",
    "missing_from_latest_snapshot",
    "fixture_identity_changed",
    "kickoff_date_changed",
    "kickoff_time_changed",
    "round_changed",
    "source_row_changed",
)


def validate_snapshot(snapshot: object, label: str) -> dict[str, Any]:
    if not isinstance(snapshot, dict):
        raise ValueError(f"{label} snapshot must be an object")
    if snapshot.get("source_id") != "open-matchday":
        raise ValueError(f"{label} snapshot source_id must be open-matchday")
    if snapshot.get("season") != "2026/27":
        raise ValueError(f"{label} snapshot season must be 2026/27")
    if not isinstance(snapshot.get("generated_at_utc"), str):
        raise ValueError(f"{label}.generated_at_utc must be a string")
    fixtures = snapshot.get("fixtures")
    if not isinstance(fixtures, list):
        raise ValueError(f"{label} snapshot fixtures must be a list")
    seen: set[str] = set()
    for index, row in enumerate(fixtures):
        if not isinstance(row, dict):
            raise ValueError(f"{label} fixture {index} must be an object")
        fixture_id = row.get("fixture_id")
        if not isinstance(fixture_id, str) or not fixture_id.strip():
            raise ValueError(f"{label} fixture {index} requires fixture_id")
        if fixture_id in seen:
            raise ValueError(f"{label} snapshot contains duplicate fixture_id {fixture_id}")
        seen.add(fixture_id)
        for field in ("competition_id", "home_team", "away_team", "source_url", "record_hash"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise ValueError(f"{label} fixture {fixture_id} requires {field}")
        if row["home_team"].casefold() == row["away_team"].casefold():
            raise ValueError(f"{label} fixture {fixture_id} has identical home and away teams")
        if row.get("status") != "unknown":
            raise ValueError(f"{label} fixture {fixture_id} must preserve status=unknown")
        if row.get("source_record_id") is not None:
            raise ValueError(f"{label} fixture {fixture_id} must not invent a source-native ID")
    if snapshot.get("fixture_count") != len(fixtures):
        raise ValueError(f"{label} fixture_count does not match fixtures length")
    return snapshot


def _view(row: dict[str, Any] | None) -> dict[str, Any] | None:
    if row is None:
        return None
    fields = (
        "fixture_id", "competition_id", "competition", "round", "source_date",
        "source_time", "kickoff_source_time", "kickoff_timezone_id", "kickoff_utc",
        "home_team", "away_team", "source_record_id", "status", "record_hash",
        "source_url", "retrieved_at_utc", "source_payload_sha256",
    )
    return {field: row.get(field) for field in fields}


def _payload_hashes(snapshot: dict[str, Any]) -> dict[str, list[str]]:
    result: dict[str, set[str]] = {}
    for row in snapshot["fixtures"]:
        result.setdefault(row["competition_id"], set()).add(row["source_payload_sha256"])
    return {key: sorted(value) for key, value in sorted(result.items())}


def compare_snapshots(
    previous_snapshot: object | None,
    current_snapshot: object,
) -> dict[str, Any]:
    current = validate_snapshot(current_snapshot, "current")
    previous = validate_snapshot(previous_snapshot, "previous") if previous_snapshot is not None else None
    if previous is not None and previous.get("season") != current.get("season"):
        raise ValueError("previous and current snapshots must use the same season")

    current_rows = {row["fixture_id"]: row for row in current["fixtures"]}
    previous_rows = (
        {row["fixture_id"]: row for row in previous["fixtures"]}
        if previous is not None else {}
    )
    changes: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()
    unchanged_count: int | None = None

    if previous is not None:
        unchanged_count = 0
        for fixture_id in sorted(set(previous_rows) | set(current_rows)):
            old, new = previous_rows.get(fixture_id), current_rows.get(fixture_id)
            change_types: list[str] = []
            if old is None:
                change_types.append("new_in_latest_snapshot")
                interpretation = "New in the latest source snapshot; this does not prove newly scheduled status."
            elif new is None:
                change_types.append("missing_from_latest_snapshot")
                interpretation = "Missing from the latest source snapshot; absence does not prove postponement or cancellation."
            else:
                if any(old.get(field) != new.get(field) for field in ("competition_id", "home_team", "away_team")):
                    change_types.append("fixture_identity_changed")
                if old.get("source_date") != new.get("source_date"):
                    change_types.append("kickoff_date_changed")
                if old.get("source_time") != new.get("source_time"):
                    change_types.append("kickoff_time_changed")
                if old.get("round") != new.get("round"):
                    change_types.append("round_changed")
                if old.get("record_hash") != new.get("record_hash") and not change_types:
                    change_types.append("source_row_changed")
                if not change_types:
                    unchanged_count += 1
                    continue
                interpretation = "Source observation changed; human review is required. A date/time change is not automatically classified as a reschedule."
            for kind in change_types:
                counts[kind] += 1
            changes.append({
                "fixture_id": fixture_id,
                "change_types": change_types,
                "previous": _view(old),
                "current": _view(new),
                "review_required": True,
                "interpretation": interpretation,
            })

    previous_hashes = _payload_hashes(previous) if previous is not None else {}
    current_hashes = _payload_hashes(current)
    hash_changes = []
    if previous is not None:
        for competition_id in sorted(set(previous_hashes) | set(current_hashes)):
            old_hashes = previous_hashes.get(competition_id, [])
            new_hashes = current_hashes.get(competition_id, [])
            if old_hashes != new_hashes:
                hash_changes.append({
                    "competition_id": competition_id,
                    "previous_payload_sha256": old_hashes,
                    "current_payload_sha256": new_hashes,
                })

    return {
        "schema_version": 1,
        "report_type": "open_matchday_fixture_snapshot_diff",
        "source_id": "open-matchday",
        "season": current["season"],
        "baseline_available": previous is not None,
        "previous_snapshot": (
            {
                "generated_at_utc": previous["generated_at_utc"],
                "fixture_count": previous["fixture_count"],
                "unique_fixture_ids": len(previous_rows),
                "competition_payload_sha256": previous_hashes,
            } if previous is not None else None
        ),
        "current_snapshot": {
            "generated_at_utc": current["generated_at_utc"],
            "fixture_count": current["fixture_count"],
            "unique_fixture_ids": len(current_rows),
            "competition_payload_sha256": current_hashes,
        },
        "change_counts": (
            {
                **{kind: counts[kind] for kind in CHANGE_TYPES},
                "changed_fixture_count": len(changes),
                "unchanged_fixture_count": unchanged_count,
            } if previous is not None else None
        ),
        "payload_hash_changes": hash_changes if previous is not None else None,
        "changes": changes,
        "review_required": bool(changes or hash_changes),
        "missing_fixture_means_cancelled": False,
        "kickoff_change_means_rescheduled": False,
        "all_statuses_remain_unknown": True,
        "private_use_permission": "PERMITTED_BY_PROJECT_OWNER_POLICY",
        "canonical_ingestion_authorized": True,
        "training_use_authorized": True,
        "prediction_use_authorized": True,
        "redistribution_authorized": False,
        "canonical_ingestion_executed": False,
        "training_use_executed": False,
        "prediction_use_executed": False,
        "record_level_quality_gate_required": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", required=True)
    parser.add_argument("--previous")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    current = json.loads(Path(args.current).read_text(encoding="utf-8"))
    previous_path = Path(args.previous) if args.previous else None
    previous = json.loads(previous_path.read_text(encoding="utf-8")) if previous_path and previous_path.is_file() else None
    report = compare_snapshots(previous, current)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "baseline_available": report["baseline_available"],
        "change_counts": report["change_counts"],
        "review_required": report["review_required"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
