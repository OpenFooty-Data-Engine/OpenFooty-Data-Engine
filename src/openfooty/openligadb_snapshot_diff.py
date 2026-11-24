"""Offline change detection between retained OpenLigaDB fixture snapshots."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

CHANGE_TYPES = (
    "new_in_latest_snapshot",
    "missing_from_latest_snapshot",
    "fixture_identity_changed",
    "kickoff_changed",
    "matchday_changed",
    "match_finished_flag_changed",
    "source_record_updated",
)


def _utc(value: object, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a timezone-aware ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(
            f"{field} must be a timezone-aware ISO-8601 timestamp"
        ) from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone")
    return parsed


def validate_snapshot(snapshot: object, label: str) -> dict[str, Any]:
    if not isinstance(snapshot, dict):
        raise ValueError(f"{label} snapshot must be an object")
    if snapshot.get("source_id") != "openligadb":
        raise ValueError(f"{label} snapshot source_id must be openligadb")
    if not isinstance(snapshot.get("season"), int):
        raise ValueError(f"{label} snapshot season must be an integer")
    _utc(snapshot.get("generated_at_utc"), f"{label}.generated_at_utc")
    fixtures = snapshot.get("fixtures")
    if not isinstance(fixtures, list):
        raise ValueError(f"{label} snapshot fixtures must be a list")
    seen: set[str] = set()
    for index, row in enumerate(fixtures):
        if not isinstance(row, dict):
            raise ValueError(f"{label} fixture {index} must be an object")
        event_id = row.get("source_event_id")
        if not isinstance(event_id, str) or not event_id.strip():
            raise ValueError(f"{label} fixture {index} requires source_event_id")
        if event_id in seen:
            raise ValueError(f"{label} snapshot contains duplicate source_event_id {event_id}")
        seen.add(event_id)
        for field in ("league_shortcut", "home_team_id", "away_team_id", "source_url"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise ValueError(f"{label} fixture {event_id} requires {field}")
        if row["home_team_id"] == row["away_team_id"]:
            raise ValueError(f"{label} fixture {event_id} has identical team IDs")
        if not isinstance(row.get("match_is_finished"), bool):
            raise ValueError(f"{label} fixture {event_id} requires boolean match_is_finished")
        _utc(row.get("kickoff_utc"), f"{label} fixture {event_id}.kickoff_utc")
        _utc(row.get("retrieved_at_utc"), f"{label} fixture {event_id}.retrieved_at_utc")
        if not isinstance(row.get("raw_sha256"), str) or not row["raw_sha256"].strip():
            raise ValueError(f"{label} fixture {event_id} requires raw_sha256")
    if snapshot.get("fixture_count") != len(fixtures):
        raise ValueError(f"{label} fixture_count does not match fixtures length")
    return snapshot


def _event_view(row: dict[str, Any] | None) -> dict[str, Any] | None:
    if row is None:
        return None
    fields = (
        "source_event_id",
        "league_shortcut",
        "season",
        "home_team_id",
        "home_team",
        "away_team_id",
        "away_team",
        "kickoff_local",
        "timezone_id",
        "kickoff_utc",
        "matchday",
        "matchday_name",
        "match_is_finished",
        "status",
        "status_basis",
        "last_update_datetime",
        "source_url",
        "retrieved_at_utc",
        "raw_sha256",
    )
    return {field: row.get(field) for field in fields}


def _endpoint_hashes(snapshot: dict[str, Any]) -> dict[str, list[str]]:
    hashes: dict[str, set[str]] = {}
    for row in snapshot["fixtures"]:
        hashes.setdefault(row["league_shortcut"], set()).add(row["raw_sha256"])
    return {key: sorted(value) for key, value in sorted(hashes.items())}


def compare_snapshots(
    previous_snapshot: object | None,
    current_snapshot: object,
) -> dict[str, Any]:
    current = validate_snapshot(current_snapshot, "current")
    previous = (
        validate_snapshot(previous_snapshot, "previous")
        if previous_snapshot is not None
        else None
    )
    if previous is not None:
        if previous["season"] != current["season"]:
            raise ValueError("previous and current snapshots must use the same season")
        if previous["source_id"] != current["source_id"]:
            raise ValueError("previous and current snapshots must use the same source")

    current_rows = {row["source_event_id"]: row for row in current["fixtures"]}
    previous_rows = (
        {row["source_event_id"]: row for row in previous["fixtures"]}
        if previous is not None
        else {}
    )
    changes: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()
    unchanged_count: int | None = None

    if previous is not None:
        unchanged_count = 0
        for event_id in sorted(set(previous_rows) | set(current_rows)):
            old = previous_rows.get(event_id)
            new = current_rows.get(event_id)
            change_types: list[str] = []
            if old is None:
                change_types.append("new_in_latest_snapshot")
                interpretation = (
                    "New in the latest source snapshot; this does not prove the fixture "
                    "was newly scheduled."
                )
            elif new is None:
                change_types.append("missing_from_latest_snapshot")
                interpretation = (
                    "Missing from the latest source snapshot; absence does not prove "
                    "postponement or cancellation."
                )
            else:
                if any(
                    old.get(field) != new.get(field)
                    for field in (
                        "league_shortcut",
                        "season",
                        "home_team_id",
                        "away_team_id",
                    )
                ):
                    change_types.append("fixture_identity_changed")
                if old.get("kickoff_utc") != new.get("kickoff_utc"):
                    change_types.append("kickoff_changed")
                if any(
                    old.get(field) != new.get(field)
                    for field in ("matchday", "matchday_name")
                ):
                    change_types.append("matchday_changed")
                if old.get("match_is_finished") != new.get("match_is_finished"):
                    change_types.append("match_finished_flag_changed")
                if old.get("last_update_datetime") != new.get("last_update_datetime"):
                    change_types.append("source_record_updated")
                if not change_types:
                    unchanged_count += 1
                    continue
                interpretation = (
                    "Source observation changed; human review is required. A kickoff "
                    "change is not automatically classified as a reschedule."
                )
            for change_type in change_types:
                counts[change_type] += 1
            changes.append(
                {
                    "source_event_id": event_id,
                    "change_types": change_types,
                    "previous": _event_view(old),
                    "current": _event_view(new),
                    "review_required": True,
                    "interpretation": interpretation,
                }
            )

    current_hashes = _endpoint_hashes(current)
    previous_hashes = _endpoint_hashes(previous) if previous is not None else {}
    hash_changes = []
    if previous is not None:
        for competition in sorted(set(previous_hashes) | set(current_hashes)):
            old_hashes = previous_hashes.get(competition, [])
            new_hashes = current_hashes.get(competition, [])
            if old_hashes != new_hashes:
                hash_changes.append(
                    {
                        "league_shortcut": competition,
                        "previous_raw_sha256": old_hashes,
                        "current_raw_sha256": new_hashes,
                    }
                )

    return {
        "schema_version": 1,
        "report_type": "openligadb_fixture_snapshot_diff",
        "source_id": "openligadb",
        "season": current["season"],
        "baseline_available": previous is not None,
        "previous_snapshot": (
            {
                "generated_at_utc": previous["generated_at_utc"],
                "fixture_count": previous["fixture_count"],
                "unique_source_event_ids": len(previous_rows),
                "endpoint_raw_sha256": previous_hashes,
            }
            if previous is not None
            else None
        ),
        "current_snapshot": {
            "generated_at_utc": current["generated_at_utc"],
            "fixture_count": current["fixture_count"],
            "unique_source_event_ids": len(current_rows),
            "endpoint_raw_sha256": current_hashes,
        },
        "change_counts": (
            {
                **{change_type: counts[change_type] for change_type in CHANGE_TYPES},
                "changed_event_count": len(changes),
                "unchanged_event_count": unchanged_count,
            }
            if previous is not None
            else None
        ),
        "raw_endpoint_hash_changes": hash_changes if previous is not None else None,
        "changes": changes,
        "review_required": bool(changes or hash_changes),
        "missing_from_latest_means_cancelled": False,
        "kickoff_change_means_rescheduled": False,
        "private_use_permission": "PERMITTED_BY_PROJECT_OWNER_POLICY",
        "internal_canonical_ingestion_permitted_by_project_policy": True,
        "training_use_permitted_by_project_policy": True,
        "prediction_use_permitted_by_project_policy": True,
        "redistribution_authorized": False,
        "canonical_promotion_authorized": False,
        "canonical_ingestion_executed": False,
        "training_use_executed": False,
        "prediction_use_executed": False,
        "record_level_quality_gate_required": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", required=True, help="Current normalized fixtures.json")
    parser.add_argument("--previous", help="Previous normalized fixtures.json; optional on first run")
    parser.add_argument("--output", required=True, help="Output JSON change report")
    args = parser.parse_args()

    current_path = Path(args.current)
    current = json.loads(current_path.read_text(encoding="utf-8"))
    previous_path = Path(args.previous) if args.previous else None
    previous = (
        json.loads(previous_path.read_text(encoding="utf-8"))
        if previous_path is not None and previous_path.is_file()
        else None
    )
    report = compare_snapshots(previous, current)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(
        {
            "baseline_available": report["baseline_available"],
            "change_counts": report["change_counts"],
            "review_required": report["review_required"],
        },
        sort_keys=True,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
