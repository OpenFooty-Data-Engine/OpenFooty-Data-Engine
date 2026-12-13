"""Offline change detection for retained OpenFootball fixture observations."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any

IDENTITY_FIELDS = (
    "competition_id",
    "season_id",
    "home_team_id",
    "away_team_id",
)
COMPARE_FIELDS = (
    "kickoff_date",
    "kickoff_time_local",
    "kickoff_timezone",
    "status",
    "round",
    "venue",
)


def build_snapshot(observations_dir: str | Path) -> dict[str, Any]:
    root = Path(observations_dir)
    if not root.is_dir():
        raise ValueError(f"OpenFootball observations directory does not exist: {root}")

    grouped_envelopes: dict[str, list[dict[str, Any]]] = defaultdict(list)
    observation_count = 0
    for path in sorted(root.glob("*.json")):
        envelope = json.loads(path.read_text(encoding="utf-8"))
        if envelope.get("registry_source_id") != "openfootball":
            raise ValueError(f"{path} has unexpected registry_source_id")
        if envelope.get("provider_source_id") != "openfootball_football_json":
            raise ValueError(f"{path} has unexpected provider_source_id")
        if envelope.get("canonical_ingestion") is not False:
            raise ValueError(f"{path} must remain outside canonical ingestion")
        if envelope.get("prediction_use_authorized") is not False:
            raise ValueError(f"{path} must not authorize prediction use")

        competition_id = envelope.get("competition_id")
        season_id = envelope.get("season_id")
        payload_hash = envelope.get("payload_sha256")
        retrieved_at = envelope.get("retrieved_at_utc")
        source_url = envelope.get("source_url")
        if not all(isinstance(value, str) and value.strip() for value in (
            competition_id, season_id, payload_hash, retrieved_at, source_url
        )):
            raise ValueError(f"{path} is missing envelope provenance")
        records = envelope.get("normalized_records")
        if not isinstance(records, dict) or not isinstance(records.get("fixtures"), list):
            raise ValueError(f"{path} has no normalized fixture list")
        envelope["_observation_path"] = path.name
        grouped_envelopes[competition_id].append(envelope)
        observation_count += 1

    fixtures: list[dict[str, Any]] = []
    payload_hashes: dict[str, str] = {}
    latest_retrievals: dict[str, str] = {}
    observation_history: dict[str, list[dict[str, str]]] = {}
    seen_fixture_ids: set[str] = set()
    duplicate_fixture_ids: list[str] = []

    for competition_id, envelopes in sorted(grouped_envelopes.items()):
        latest_retrieved_at = max(item["retrieved_at_utc"] for item in envelopes)
        latest = [item for item in envelopes if item["retrieved_at_utc"] == latest_retrieved_at]
        latest_hashes = {item["payload_sha256"] for item in latest}
        if len(latest_hashes) != 1:
            raise ValueError(
                f"Conflicting latest OpenFootball payloads for competition {competition_id}"
            )
        latest_signatures = {
            json.dumps(
                {
                    "source_url": item["source_url"],
                    "season_id": item["season_id"],
                    "normalized_records": item["normalized_records"],
                },
                sort_keys=True,
            )
            for item in latest
        }
        if len(latest_signatures) != 1:
            raise ValueError(
                f"Conflicting same-time OpenFootball observations for competition {competition_id}"
            )
        envelope = sorted(latest, key=lambda item: item["_observation_path"])[-1]
        season_ids = {item["season_id"] for item in envelopes}
        if len(season_ids) != 1:
            raise ValueError(f"Multiple season IDs found for competition {competition_id}")

        payload_hash = envelope["payload_sha256"]
        retrieved_at = envelope["retrieved_at_utc"]
        source_url = envelope["source_url"]
        payload_hashes[competition_id] = payload_hash
        latest_retrievals[competition_id] = retrieved_at
        observation_history[competition_id] = [
            {
                "retrieved_at_utc": item["retrieved_at_utc"],
                "payload_sha256": item["payload_sha256"],
                "source_url": item["source_url"],
                "observation_path": item["_observation_path"],
            }
            for item in sorted(envelopes, key=lambda item: item["retrieved_at_utc"])
        ]

        for index, row in enumerate(envelope["normalized_records"]["fixtures"]):
            if not isinstance(row, dict):
                raise ValueError(f"{competition_id} fixture {index} is not an object")
            fixture_id = row.get("fixture_id")
            if not isinstance(fixture_id, str) or not fixture_id.strip():
                raise ValueError(f"{competition_id} fixture {index} has no stable fixture_id")
            if fixture_id in seen_fixture_ids:
                duplicate_fixture_ids.append(fixture_id)
            seen_fixture_ids.add(fixture_id)

            for field in ("home_team_id", "away_team_id", "kickoff_date", "status"):
                if not isinstance(row.get(field), str):
                    raise ValueError(f"{competition_id} fixture {fixture_id} is missing {field}")

            try:
                kickoff_date = date.fromisoformat(row["kickoff_date"])
                retrieved_date = date.fromisoformat(retrieved_at[:10])
            except ValueError as error:
                raise ValueError(f"{competition_id} fixture {fixture_id} has an invalid date") from error

            fixtures.append({
                "fixture_id": fixture_id,
                "competition_id": competition_id,
                "season_id": envelope["season_id"],
                "home_team_id": row["home_team_id"],
                "away_team_id": row["away_team_id"],
                "kickoff_date": row["kickoff_date"],
                "kickoff_time_local": row.get("kickoff_time_local") or "",
                "kickoff_timezone": row.get("kickoff_timezone") or "",
                "status": row["status"],
                "round": row.get("round") or "",
                "venue": row.get("venue") or "",
                "future_date_candidate": (
                    kickoff_date > retrieved_date and row["status"] == "unknown"
                ),
                "source_record_id": row.get("source_record_id") or None,
                "source_url": row.get("source_url") or source_url,
                "retrieved_at_utc": row.get("retrieved_at_utc") or retrieved_at,
                "parser_version": row.get("parser_version") or "",
                "payload_sha256": payload_hash,
                "record_hash": row.get("record_hash") or "",
            })

    if not fixtures:
        raise ValueError("OpenFootball snapshot is empty; refusing to replace the previous baseline")

    return {
        "schema_version": 1,
        "source_id": "openfootball",
        "provider_source_id": "openfootball_football_json",
        "season_scope": "configured 2026/27 source files",
        "generated_at_utc": max(latest_retrievals.values()) if latest_retrievals else None,
        "competition_count": len(payload_hashes),
        "fixture_count": len(fixtures),
        "unique_fixture_ids": len(seen_fixture_ids),
        "duplicate_fixture_ids": sorted(duplicate_fixture_ids),
        "source_observation_count": observation_count,
        "superseded_observation_count": observation_count - len(grouped_envelopes),
        "latest_retrieval_by_competition": latest_retrievals,
        "observation_history": observation_history,
        "competition_payload_sha256": dict(sorted(payload_hashes.items())),
        "fixtures": fixtures,
        "canonical_ingestion": False,
        "prediction_use_authorized": False,
    }

def _identity(row: dict[str, Any]) -> tuple[str, ...]:
    return tuple(str(row.get(field) or "") for field in IDENTITY_FIELDS)


def _group(snapshot: dict[str, Any]) -> dict[tuple[str, ...], list[dict[str, Any]]]:
    grouped: dict[tuple[str, ...], list[dict[str, Any]]] = defaultdict(list)
    for row in snapshot["fixtures"]:
        grouped[_identity(row)].append(row)
    return grouped


def _row_view(row: dict[str, Any] | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return dict(row)


def compare_snapshots(
    previous_snapshot: dict[str, Any] | None,
    current_snapshot: dict[str, Any],
) -> dict[str, Any]:
    if current_snapshot.get("source_id") != "openfootball":
        raise ValueError("current snapshot source_id must be openfootball")
    if previous_snapshot is not None:
        if previous_snapshot.get("source_id") != "openfootball":
            raise ValueError("previous snapshot source_id must be openfootball")
        if previous_snapshot.get("season_scope") != current_snapshot.get("season_scope"):
            raise ValueError("snapshots must use the same season scope")

    current = _group(current_snapshot)
    previous = _group(previous_snapshot) if previous_snapshot is not None else {}
    changes: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()
    unchanged_count: int | None = None

    duplicate_current = [key for key, rows in current.items() if len(rows) > 1]
    duplicate_previous = [key for key, rows in previous.items() if len(rows) > 1]

    if previous_snapshot is not None:
        unchanged_count = 0
        for key in sorted(set(previous) | set(current)):
            old_rows = previous.get(key, [])
            new_rows = current.get(key, [])
            if len(old_rows) > 1 or len(new_rows) > 1:
                changes.append({
                    "identity": list(key),
                    "change_types": ["ambiguous_duplicate_pairing"],
                    "previous": [_row_view(row) for row in old_rows],
                    "current": [_row_view(row) for row in new_rows],
                    "review_required": True,
                    "interpretation": "Multiple records share the same ordered fixture identity; do not join automatically.",
                })
                counts["ambiguous_duplicate_pairing"] += 1
                continue
            old = old_rows[0] if old_rows else None
            new = new_rows[0] if new_rows else None
            if old is None:
                change_types = ["new_in_latest_snapshot"]
                interpretation = "New source observation; this does not prove a newly scheduled fixture."
            elif new is None:
                change_types = ["missing_from_latest_snapshot"]
                interpretation = "Missing from the latest snapshot; absence does not prove postponement or cancellation."
            else:
                change_types = [
                    field for field in COMPARE_FIELDS if old.get(field) != new.get(field)
                ]
                if not change_types:
                    unchanged_count += 1
                    continue
                change_types = [
                    {
                        "kickoff_time_local": "kickoff_time_changed",
                        "kickoff_timezone": "kickoff_timezone_changed",
                    }.get(field, f"{field}_changed")
                    for field in change_types
                ]
                interpretation = "Source observation changed; human review is required. A date/time change is not automatically classified as a reschedule."
            for kind in change_types:
                counts[kind] += 1
            changes.append({
                "identity": list(key),
                "change_types": change_types,
                "previous": _row_view(old),
                "current": _row_view(new),
                "review_required": True,
                "interpretation": interpretation,
            })

    return {
        "schema_version": 1,
        "report_type": "openfootball_fixture_snapshot_diff",
        "source_id": "openfootball",
        "baseline_available": previous_snapshot is not None,
        "previous_snapshot": (
            {
                "generated_at_utc": previous_snapshot.get("generated_at_utc"),
                "fixture_count": previous_snapshot.get("fixture_count"),
                "competition_payload_sha256": previous_snapshot.get("competition_payload_sha256"),
                "duplicate_fixture_id_count": len(previous_snapshot.get("duplicate_fixture_ids", [])),
            } if previous_snapshot is not None else None
        ),
        "current_snapshot": {
            "generated_at_utc": current_snapshot.get("generated_at_utc"),
            "fixture_count": current_snapshot.get("fixture_count"),
            "unique_fixture_ids": current_snapshot.get("unique_fixture_ids"),
            "duplicate_fixture_id_count": len(current_snapshot.get("duplicate_fixture_ids", [])),
            "competition_payload_sha256": current_snapshot.get("competition_payload_sha256"),
        },
        "duplicate_identity_counts": {
            "previous": len(duplicate_previous) if previous_snapshot is not None else None,
            "current": len(duplicate_current),
        },
        "payload_hash_changes": (
            [
                {
                    "competition_id": competition_id,
                    "previous_sha256": previous_snapshot.get("competition_payload_sha256", {}).get(competition_id),
                    "current_sha256": current_snapshot.get("competition_payload_sha256", {}).get(competition_id),
                }
                for competition_id in sorted(
                    set(previous_snapshot.get("competition_payload_sha256", {}))
                    | set(current_snapshot.get("competition_payload_sha256", {}))
                )
                if previous_snapshot.get("competition_payload_sha256", {}).get(competition_id)
                != current_snapshot.get("competition_payload_sha256", {}).get(competition_id)
            ] if previous_snapshot is not None else None
        ),
        "change_counts": (
            {
                **dict(counts),
                "changed_identity_count": len(changes),
                "unchanged_identity_count": unchanged_count,
            } if previous_snapshot is not None else None
        ),
        "changes": changes,
        "interpretation": (
            "No baseline exists; this run establishes the first snapshot."
            if previous_snapshot is None
            else "All source changes are review candidates. Missing fixtures are not called cancelled; kickoff changes are not called rescheduled; unknown status is never upgraded to scheduled."
        ),
        "canonical_ingestion": False,
        "prediction_use_authorized": False,
        "provider_requests_made_by_diff": 0,
    }


def run_diff(
    observations_dir: str | Path,
    baseline_path: str | Path,
    output_path: str | Path,
) -> dict[str, Any]:
    baseline_file = Path(baseline_path)
    previous = (
        json.loads(baseline_file.read_text(encoding="utf-8"))
        if baseline_file.is_file() else None
    )
    current = build_snapshot(observations_dir)
    report = compare_snapshots(previous, current)

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    baseline_file.parent.mkdir(parents=True, exist_ok=True)
    baseline_file.write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observations-dir", required=True)
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    report = run_diff(args.observations_dir, args.baseline, args.output)
    print(json.dumps({
        "baseline_available": report["baseline_available"],
        "current_fixture_count": report["current_snapshot"]["fixture_count"],
        "change_counts": report["change_counts"],
        "duplicate_identity_counts": report["duplicate_identity_counts"],
        "report": args.output,
        "provider_requests_made_by_diff": 0,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
