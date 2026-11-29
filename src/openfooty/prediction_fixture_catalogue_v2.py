"""Evidence-gated v2 fixture selection catalogue over retained snapshots."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .canonical_fixture_identity import (
    FIXTURE_IDENTITY_REGISTRY_VERSION,
    FIXTURE_PROJECTION_VERSION,
    build_canonical_fixture_projection,
)
from .fixture_readiness_evidence import (
    READINESS_ASSESSMENT_VERSION,
    SCHEDULE_EVIDENCE_REGISTRY_VERSION,
    build_fixture_readiness_assessment,
)
from .identity_registry import IDENTITY_REGISTRY_VERSION
from .prediction_fixture_catalogue import (
    _read_csv,
    build_fixture_catalogue,
)
from .prediction_request import PredictionRequestError

CONTRACT_VERSION = "openfooty-fixture-selection-catalogue-v2"
CANONICAL_NAMESPACE = "openfooty-canonical-uuid-v1"


class PredictionFixtureCatalogueV2Error(ValueError):
    """The stored fixture catalogue cannot be safely projected to v2."""


def _stamp(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise PredictionFixtureCatalogueV2Error("now must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise PredictionFixtureCatalogueV2Error(f"Evidence registry must be an object: {path}")
    return value


def _empty_team_registry(now: str) -> dict[str, Any]:
    return {
        "registry_version": IDENTITY_REGISTRY_VERSION, "generated_at_utc": now,
        "canonical_teams": [], "source_links": [], "alias_evidence": [],
        "team_competition_memberships": [], "identity_events": [],
    }


def _empty_fixture_registry(now: str) -> dict[str, Any]:
    return {
        "registry_version": FIXTURE_IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": now, "canonical_fixtures": [],
    }


def _empty_schedule_registry(now: str) -> dict[str, Any]:
    return {
        "registry_version": SCHEDULE_EVIDENCE_REGISTRY_VERSION,
        "generated_at_utc": now, "schedule_evidence": [],
    }


def _base_response(
    request_id: str,
    now: str,
    *,
    status: str,
    window: dict[str, Any] | None = None,
    fixtures: list[dict[str, Any]] | None = None,
    identity_namespace: dict[str, Any] | None = None,
    diagnostics: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "contract_version": CONTRACT_VERSION,
        "request_id": request_id,
        "generated_at_utc": now,
        "response_status": status,
        "source_calendar_window": window or {
            "start_date": now[:10], "end_date": now[:10], "window_days": 1,
        },
        "identity_namespace": identity_namespace or {
            "canonical_id_namespace": CANONICAL_NAMESPACE,
            "team_identity_registry_version": None,
            "fixture_identity_registry_version": None,
            "fixture_projection_version": None,
            "schedule_evidence_registry_version": None,
            "readiness_assessment_version": None,
        },
        "fixtures": fixtures or [],
        "diagnostics": diagnostics or {
            "matched_count": 0,
            "returned_count": 0,
            "selection_ready_count": 0,
            "blocked_count": 0,
            "missing_evidence_registries": [],
            "warnings": ["No provider request or canonical write was performed."],
            "source_snapshot": {
                "status": "unavailable", "collection_run_id": None,
                "artifact_id": None, "collection_head_sha": None,
                "reason": "snapshot provenance unavailable",
            },
        },
        "error": None,
    }


def build_fixture_selection_catalogue_v2(
    request: dict[str, Any],
    *,
    data_dir: str | Path,
    team_registry_path: str | Path,
    fixture_registry_path: str | Path,
    schedule_evidence_path: str | Path,
    freshness_limit_hours: float,
    snapshot_metadata: dict[str, Any] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Return candidate fixture rows with independent canonical identity/readiness axes."""
    generated = now or datetime.now(timezone.utc)
    generated_at = _stamp(generated)
    if isinstance(freshness_limit_hours, bool) or not isinstance(freshness_limit_hours, (int, float)) or freshness_limit_hours <= 0:
        raise PredictionFixtureCatalogueV2Error("freshness_limit_hours must be an explicit positive number")

    root = Path(data_dir)
    v1_catalogue = build_fixture_catalogue(request, data_dir=root, now=generated)
    raw_fixtures = _read_csv(root, "fixtures")
    raw_by_id: dict[str, dict[str, str]] = {}
    for row in raw_fixtures:
        fixture_id = (row.get("fixture_id") or "").strip()
        if not fixture_id:
            continue
        if fixture_id in raw_by_id:
            raise PredictionFixtureCatalogueV2Error(f"duplicate source fixture ID in retained snapshot: {fixture_id}")
        raw_by_id[fixture_id] = row

    candidate_rows = v1_catalogue["fixtures"]
    selected_raw: list[dict[str, str]] = []
    for candidate in candidate_rows:
        source_id = candidate.get("fixture_id")
        raw = raw_by_id.get(source_id)
        if raw is None:
            raise PredictionFixtureCatalogueV2Error(
                f"candidate fixture {source_id!r} is missing from the retained source rows"
            )
        selected_raw.append(raw)

    team_path = Path(team_registry_path)
    fixture_path = Path(fixture_registry_path)
    schedule_path = Path(schedule_evidence_path)
    team_registry = _read_json(team_path) or _empty_team_registry(generated_at)
    fixture_registry = _read_json(fixture_path) or _empty_fixture_registry(generated_at)
    schedule_registry = _read_json(schedule_path) or _empty_schedule_registry(generated_at)

    projection = build_canonical_fixture_projection(
        selected_raw,
        team_registry=team_registry,
        fixture_identity_registry=fixture_registry,
        generated_at_utc=generated_at,
    )
    assessment = build_fixture_readiness_assessment(
        selected_raw,
        canonical_fixture_projection=projection,
        schedule_evidence_registry=schedule_registry,
        generated_at_utc=generated_at,
        freshness_limit_hours=float(freshness_limit_hours),
    )
    projection_by_source = {
        (row["source_id"], row["source_fixture_id"]): row
        for row in projection["records"]
    }
    readiness_by_source = {
        (row["source_id"], row["source_fixture_id"]): row
        for row in assessment["records"]
    }

    output: list[dict[str, Any]] = []
    for candidate in candidate_rows:
        source = raw_by_id[candidate["fixture_id"]]
        key = (source["source_id"], source["fixture_id"])
        identity = projection_by_source[key]
        readiness = readiness_by_source[key]
        age = readiness["source_age_hours"]
        output.append({
            "canonical_identity": {
                "fixture_id": identity["canonical_fixture_id"],
                "home_team_id": identity["canonical_home_team_id"],
                "away_team_id": identity["canonical_away_team_id"],
                "status": identity["identity_status"],
            },
            "source_identity": {
                "source_id": source["source_id"],
                "source_fixture_id": source["fixture_id"],
                "source_record_hash": source["record_hash"],
            },
            "competition_id": source["competition_id"],
            "season_id": source["season_id"],
            "home_team_name": candidate["home_team"],
            "away_team_name": candidate["away_team"],
            "source_calendar_date": candidate["source_calendar_date"],
            "source_clock_time": candidate["source_clock_time"],
            "source_timezone": candidate["source_timezone"],
            "kickoff": {
                "kickoff_at_utc": readiness["kickoff_at_utc"],
                "evidence_status": readiness["kickoff_evidence_status"],
            },
            "lifecycle": {
                "source_reported_status": readiness["source_reported_status"],
                "confirmed_status": readiness["lifecycle_status"],
                "confirmation_status": readiness["schedule_confirmation_status"],
            },
            "provenance": {
                "source_url": source.get("source_url") or None,
                "retrieved_at_utc": readiness["retrieved_at_utc"],
                "parser_version": source.get("parser_version") or None,
                "snapshot_run_id": str((snapshot_metadata or {}).get("run_id")) if (snapshot_metadata or {}).get("run_id") else None,
                "snapshot_artifact_id": str((snapshot_metadata or {}).get("artifact_id")) if (snapshot_metadata or {}).get("artifact_id") else None,
                "collection_commit_sha": (snapshot_metadata or {}).get("head_sha") or None,
            },
            "freshness": {
                "status": readiness["freshness_status"],
                "age_hours": max(0.0, float(age)) if age is not None else None,
                "limit_hours": float(freshness_limit_hours),
            },
            "selection_ready": readiness["prediction_ready"] is True,
            "blockers": sorted(set(readiness["blockers"])),
        })

    ready_count = sum(row["selection_ready"] for row in output)
    missing_registries = [
        label for path, label in (
            (team_path, "team_identity_registry"),
            (fixture_path, "reviewed_fixture_identity_registry"),
            (schedule_path, "reviewed_schedule_evidence_registry"),
        ) if not path.is_file()
    ]
    if output:
        response_status = "CATALOGUE_AVAILABLE" if ready_count else "NO_SELECTION_READY_FIXTURES"
    else:
        response_status = "NO_FIXTURES_FOUND"
    metadata = snapshot_metadata or {}
    response = _base_response(
        v1_catalogue["request_id"], generated_at, status=response_status,
        window=v1_catalogue["source_calendar_window"], fixtures=output,
        identity_namespace={
            "canonical_id_namespace": CANONICAL_NAMESPACE,
            "team_identity_registry_version": team_registry.get("registry_version") if team_path.is_file() else None,
            "fixture_identity_registry_version": fixture_registry.get("registry_version") if fixture_path.is_file() else None,
            "fixture_projection_version": projection["projection_version"],
            "schedule_evidence_registry_version": schedule_registry.get("registry_version") if schedule_path.is_file() else None,
            "readiness_assessment_version": assessment["assessment_version"],
        },
        diagnostics={
            "matched_count": v1_catalogue["diagnostics"]["matched_count"],
            "returned_count": len(output),
            "selection_ready_count": ready_count,
            "blocked_count": len(output) - ready_count,
            "missing_evidence_registries": missing_registries,
            "warnings": [
                "Only selection_ready=true rows may enter the OpenFooty fixture picker.",
                "Source-native fixture/team IDs remain separate from canonical UUIDs.",
                "Missing identity or schedule registries remain explicit blockers; no approval is inferred.",
                "No provider requests, collection, canonical writes, prediction execution or ledger writes were performed.",
            ],
            "source_snapshot": {
                "status": metadata.get("status", "unavailable"),
                "collection_run_id": str(metadata.get("run_id")) if metadata.get("run_id") else None,
                "artifact_id": str(metadata.get("artifact_id")) if metadata.get("artifact_id") else None,
                "collection_head_sha": metadata.get("head_sha") or None,
                "reason": metadata.get("reason"),
            },
        },
    )
    return response


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", required=True)
    parser.add_argument("--data-dir", default="snapshot/processed")
    parser.add_argument("--team-registry", required=True)
    parser.add_argument("--fixture-registry", required=True)
    parser.add_argument("--schedule-evidence", required=True)
    parser.add_argument("--freshness-limit-hours", type=float, required=True)
    parser.add_argument("--output", default="fixture_selection_catalogue_v2.json")
    parser.add_argument("--snapshot-error", default="")
    args = parser.parse_args()
    request = json.loads(Path(args.request).read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc)
    stamp = _stamp(now)
    if args.snapshot_error.strip():
        response = _base_response(
            request.get("request_id", ""), stamp, status="ERROR",
            diagnostics={
                "matched_count": 0, "returned_count": 0, "selection_ready_count": 0,
                "blocked_count": 0, "missing_evidence_registries": [],
                "warnings": ["No provider request or canonical write was performed."],
                "source_snapshot": {
                    "status": "unavailable", "collection_run_id": None,
                    "artifact_id": None, "collection_head_sha": None,
                    "reason": args.snapshot_error.strip(),
                },
            },
        )
        response["error"] = {
            "code": "NO_VALID_CANONICAL_SNAPSHOT",
            "message": args.snapshot_error.strip(),
        }
    else:
        metadata = {
            "status": "validated",
            "run_id": os.environ.get("SNAPSHOT_RUN_ID"),
            "artifact_id": os.environ.get("SNAPSHOT_ARTIFACT_ID"),
            "head_sha": os.environ.get("SNAPSHOT_HEAD_SHA"),
            "reason": None,
        }
        response = build_fixture_selection_catalogue_v2(
            request, data_dir=args.data_dir,
            team_registry_path=args.team_registry,
            fixture_registry_path=args.fixture_registry,
            schedule_evidence_path=args.schedule_evidence,
            freshness_limit_hours=args.freshness_limit_hours,
            snapshot_metadata=metadata,
            now=now,
        )
    Path(args.output).write_text(json.dumps(response, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(response, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
