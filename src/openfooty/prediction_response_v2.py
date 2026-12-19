"""Read-only producer for the versioned OpenFooty prediction response v2.

The producer consumes a retained CSV snapshot plus separately reviewed identity
and schedule registries. Missing registries are represented as missing evidence;
they are never synthesized into approvals. No provider calls or writes occur.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .canonical_fixture_identity import (
    FIXTURE_IDENTITY_REGISTRY_VERSION,
    build_canonical_fixture_projection,
)
from .fixture_readiness_evidence import (
    SCHEDULE_EVIDENCE_REGISTRY_VERSION,
    build_fixture_readiness_assessment,
)
from .identity_registry import IDENTITY_REGISTRY_VERSION
from .prediction_contract_v2 import validate_prediction_response_v2
from .prediction_request import validate_request


def _previous_season_id(
    seasons: list[dict[str, str]], competition_id: str, current_season_id: str
) -> str | None:
    """Resolve exactly the immediately preceding season from the retained season catalogue."""
    current_rows = [
        row for row in seasons
        if row.get("competition_id") == competition_id
        and row.get("season_id") == current_season_id
    ]
    if len(current_rows) != 1:
        return None
    try:
        current_start = datetime.fromisoformat(current_rows[0].get("start_date", ""))
    except ValueError:
        return None
    candidates = []
    for row in seasons:
        if row.get("competition_id") != competition_id or row.get("season_id") == current_season_id:
            continue
        try:
            start = datetime.fromisoformat(row.get("start_date", ""))
            end = datetime.fromisoformat(row.get("end_date", ""))
        except ValueError:
            continue
        if start < current_start and end < current_start:
            candidates.append((end, row.get("season_id", "").strip()))
    if not candidates:
        return None
    latest_end = max(item[0] for item in candidates)
    latest = {season_id for end, season_id in candidates if end == latest_end and season_id}
    return next(iter(latest)) if len(latest) == 1 else None

CONTRACT_VERSION = "openfooty-prediction-data-v2"
CANONICAL_NAMESPACE = "openfooty-canonical-uuid-v1"


class PredictionResponseV2Error(ValueError):
    """The retained evidence cannot be safely projected into response v2."""


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise PredictionResponseV2Error(f"Required retained dataset is missing: {path.name}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise PredictionResponseV2Error(f"Retained dataset has no header: {path.name}")
        return list(reader)


def _read_csv_if_present(path: Path) -> list[dict[str, str]]:
    """Read an optional retained dataset; absence remains explicit downstream."""
    if not path.is_file():
        return []
    return _read_csv(path)


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise PredictionResponseV2Error(f"Evidence registry must be a JSON object: {path}")
    return value


def _stamp(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise PredictionResponseV2Error("now must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _empty_team_registry(now: str) -> dict[str, Any]:
    return {
        "registry_version": IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": now,
        "canonical_teams": [],
        "source_links": [],
        "alias_evidence": [],
        "team_competition_memberships": [],
        "identity_events": [],
    }


def _empty_fixture_registry(now: str) -> dict[str, Any]:
    return {
        "registry_version": FIXTURE_IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": now,
        "canonical_fixtures": [],
    }


def _empty_schedule_registry(now: str) -> dict[str, Any]:
    return {
        "registry_version": SCHEDULE_EVIDENCE_REGISTRY_VERSION,
        "generated_at_utc": now,
        "schedule_evidence": [],
    }


def _base_response(
    request_id: str,
    now: str,
    *,
    status: str,
    fixture: dict[str, Any] | None = None,
    blockers: list[str] | None = None,
    missing: list[str] | None = None,
    conflicts: list[dict[str, str]] | None = None,
    identity_namespace: dict[str, Any] | None = None,
) -> dict[str, Any]:
    unique_blockers = sorted(set(blockers or []))
    return {
        "contract_version": CONTRACT_VERSION,
        "request_correlation_id": request_id,
        "generated_at_utc": now,
        "response_status": status,
        "identity_namespace": identity_namespace or {
            "canonical_id_namespace": CANONICAL_NAMESPACE,
            "team_identity_registry_version": None,
            "fixture_identity_registry_version": None,
            "fixture_projection_version": None,
            "schedule_evidence_registry_version": None,
            "readiness_assessment_version": None,
        },
        "fixture": fixture,
        "fixture_readiness": {
            "selection_ready": False,
            "blockers": unique_blockers,
        },
        "model_readiness": {
            "status": "blocked",
            "approved_evidence_ref": None,
            "blockers": ["approved_model_component_evidence_missing"],
        },
        "prediction_action_ready": False,
        "team_profiles": {"home": None, "away": None},
        "home_away_evidence": None,
        "diagnostics": {
            "missing_fields": sorted(set(missing or [])),
            "invalid_observations": [],
            "conflicts": conflicts or [],
            "blockers": unique_blockers,
            "warnings": [
                "Read-only projection from retained snapshot and reviewed evidence only.",
                "No provider requests, collection, canonical writes, prediction execution or ledger writes were performed.",
            ],
        },
        "error": None,
    }


def build_prediction_response_v2(
    request: dict[str, Any],
    *,
    data_dir: str | Path,
    team_registry_path: str | Path,
    fixture_registry_path: str | Path,
    schedule_evidence_path: str | Path,
    freshness_limit_hours: float,
    snapshot_metadata: dict[str, Any] | None = None,
    now: datetime | None = None,
    as_of_utc: str | None = None,
    allow_historical_season: bool = False,
) -> dict[str, Any]:
    """Build one correlated v2 response from retained, evidence-qualified inputs."""
    normalized = (
        validate_request(request, enforce_current_season=False)
        if allow_historical_season
        else validate_request(request)
    )
    generated = now or datetime.now(timezone.utc)
    generated_at = _stamp(generated)
    if isinstance(freshness_limit_hours, bool) or not isinstance(freshness_limit_hours, (int, float)) or freshness_limit_hours <= 0:
        raise PredictionResponseV2Error("freshness_limit_hours must be an explicit positive number")

    root = Path(data_dir)
    fixtures = _read_csv(root / "fixtures.csv")
    teams = _read_csv(root / "teams.csv")
    results_missing = not (root / "results.csv").is_file()
    statistics_missing = not (root / "match_statistics.csv").is_file()
    seasons_missing = not (root / "seasons.csv").is_file()
    model_features_missing = not (root / "model_feature_match_observations.csv").is_file()
    results = _read_csv_if_present(root / "results.csv")
    statistics = _read_csv_if_present(root / "match_statistics.csv")
    seasons = _read_csv_if_present(root / "seasons.csv")
    model_feature_observations = _read_csv_if_present(root / "model_feature_match_observations.csv")
    team_names: dict[str, list[dict[str, str]]] = {}
    for team in teams:
        name = (team.get("name") or "").strip().casefold()
        if name:
            team_names.setdefault(name, []).append(team)

    scoped_team_ids = {
        team_id
        for fixture in fixtures
        if fixture.get("competition_id") == normalized["competition_id"]
        and fixture.get("season_id") == normalized["season_id"]
        for team_id in (fixture.get("home_team_id"), fixture.get("away_team_id"))
        if team_id
    }
    home_matches = [
        team for team in team_names.get(normalized["home_team"].casefold(), [])
        if team.get("team_id") in scoped_team_ids
    ]
    away_matches = [
        team for team in team_names.get(normalized["away_team"].casefold(), [])
        if team.get("team_id") in scoped_team_ids
    ]
    if len(home_matches) != 1 or len(away_matches) != 1:
        return _base_response(
            normalized["request_id"], generated_at, status="FIXTURE_NOT_FOUND",
            blockers=["requested_team_identity_not_unique_in_retained_catalogue"],
            missing=["unique_home_team", "unique_away_team"],
        )

    home_source_team = home_matches[0].get("team_id", "")
    away_source_team = away_matches[0].get("team_id", "")
    candidates = [
        row for row in fixtures
        if row.get("competition_id") == normalized["competition_id"]
        and row.get("season_id") == normalized["season_id"]
        and row.get("home_team_id") == home_source_team
        and row.get("away_team_id") == away_source_team
        and row.get("kickoff_date") == normalized["kickoff_date"]
    ]
    if not candidates:
        return _base_response(
            normalized["request_id"], generated_at, status="FIXTURE_NOT_FOUND",
            blockers=["exact_fixture_not_found_in_retained_snapshot"],
            missing=["fixture"],
        )
    if len(candidates) != 1:
        return _base_response(
            normalized["request_id"], generated_at, status="FIXTURE_AMBIGUOUS",
            blockers=["multiple_exact_fixture_rows_match_request"],
            missing=["unique_fixture_identity"],
            conflicts=[{
                "field": "fixture_identity",
                "reason": f"{len(candidates)} retained fixture rows match the exact request.",
            }],
        )

    source_fixture = candidates[0]
    team_registry_file = Path(team_registry_path)
    fixture_registry_file = Path(fixture_registry_path)
    schedule_evidence_file = Path(schedule_evidence_path)
    team_registry = _read_json(team_registry_file) or _empty_team_registry(generated_at)
    fixture_registry = _read_json(fixture_registry_file) or _empty_fixture_registry(generated_at)
    schedule_registry = _read_json(schedule_evidence_file) or _empty_schedule_registry(generated_at)

    projection = build_canonical_fixture_projection(
        [source_fixture],
        team_registry=team_registry,
        fixture_identity_registry=fixture_registry,
        generated_at_utc=generated_at,
    )
    assessment = build_fixture_readiness_assessment(
        [source_fixture],
        canonical_fixture_projection=projection,
        schedule_evidence_registry=schedule_registry,
        generated_at_utc=generated_at,
        freshness_limit_hours=float(freshness_limit_hours),
    )
    identity = projection["records"][0]
    readiness = assessment["records"][0]
    metadata = snapshot_metadata or {}

    missing: list[str] = []
    if not team_registry_file.is_file():
        missing.append("team_identity_registry")
    if not fixture_registry_file.is_file():
        missing.append("reviewed_fixture_identity_registry")
    if not schedule_evidence_file.is_file():
        missing.append("reviewed_schedule_evidence_registry")
    if not source_fixture.get("source_url"):
        missing.append("fixture.source_url")
    if not source_fixture.get("retrieved_at_utc"):
        missing.append("fixture.retrieved_at_utc")
    if not source_fixture.get("parser_version"):
        missing.append("fixture.parser_version")

    blockers = list(readiness["blockers"])
    if not team_registry_file.is_file():
        blockers.append("team_identity_registry_missing")
    if not fixture_registry_file.is_file():
        blockers.append("reviewed_fixture_identity_registry_missing")
    if not schedule_evidence_file.is_file():
        blockers.append("reviewed_schedule_evidence_registry_missing")

    kickoff = readiness["kickoff_at_utc"]
    history_as_of = kickoff
    if as_of_utc is not None:
        try:
            as_of_dt = datetime.fromisoformat(str(as_of_utc).replace("Z", "+00:00"))
        except ValueError:
            raise PredictionResponseV2Error("as_of_utc must be a UTC ISO timestamp") from None
        if as_of_dt.tzinfo is None or as_of_dt.utcoffset() is None:
            raise PredictionResponseV2Error("as_of_utc must be a UTC ISO timestamp")
        if kickoff and as_of_dt > datetime.fromisoformat(kickoff.replace("Z", "+00:00")):
            raise PredictionResponseV2Error("as_of_utc must not be after kickoff")
        history_as_of = as_of_utc
    lifecycle = readiness["lifecycle_status"]
    source_status = readiness["source_reported_status"]
    provenance_retrieved = readiness["retrieved_at_utc"]
    source_url = (source_fixture.get("source_url") or "").strip() or None
    parser_version = (source_fixture.get("parser_version") or "").strip() or None
    age_hours = readiness["source_age_hours"]
    freshness = readiness["freshness_status"]
    if age_hours is not None:
        age_hours = float(age_hours)

    fixture = {
        "canonical_identity": {
            "fixture_id": identity["canonical_fixture_id"],
            "home_team_id": identity["canonical_home_team_id"],
            "away_team_id": identity["canonical_away_team_id"],
            "status": identity["identity_status"],
        },
        "source_identity": {
            "source_id": source_fixture["source_id"],
            "source_fixture_id": source_fixture["fixture_id"],
            "source_record_hash": source_fixture["record_hash"],
        },
        "competition_id": source_fixture["competition_id"],
        "season_id": source_fixture["season_id"],
        "home_team_name": normalized["home_team"],
        "away_team_name": normalized["away_team"],
        "lifecycle": {
            "source_reported_status": source_status,
            "confirmed_status": lifecycle,
            "confirmation_status": readiness["schedule_confirmation_status"],
        },
        "schedule_evidence": readiness["schedule_evidence"],
        "kickoff": {
            "kickoff_at_utc": kickoff,
            "evidence_status": readiness["kickoff_evidence_status"],
        },
        "provenance": {
            "source_url": source_url,
            "retrieved_at_utc": provenance_retrieved,
            "parser_version": parser_version,
            "snapshot_artifact_id": str(metadata.get("artifact_id")) if metadata.get("artifact_id") else None,
            "snapshot_run_id": str(metadata.get("run_id")) if metadata.get("run_id") else None,
            "collection_commit_sha": metadata.get("head_sha") or None,
            "payload_sha256": None,
        },
        "freshness": {
            "status": freshness if freshness in {"fresh", "stale", "future_timestamp"} else "unknown",
            "age_hours": age_hours,
            "limit_hours": float(freshness_limit_hours),
        },
    }

    selection_ready = readiness["prediction_ready"] is True
    # DATA_AVAILABLE means the exact retained fixture envelope exists; the
    # independent selection_ready flag carries identity/schedule readiness.
    response_status = "DATA_AVAILABLE"
    conflicts: list[dict[str, str]] = []
    if identity["identity_status"] == "identity_conflict":
        conflicts.append({
            "field": "canonical_fixture_identity",
            "reason": "Reviewed fixture identity does not match the retained source row and scoped team links.",
        })
    if readiness["schedule_confirmation_status"] == "conflicted":
        conflicts.append({
            "field": "fixture_schedule",
            "reason": "Reviewed schedule evidence conflicts with the retained source fixture.",
        })

    response = _base_response(
        normalized["request_id"], generated_at, status=response_status,
        fixture=fixture, blockers=blockers, missing=missing, conflicts=conflicts,
        identity_namespace={
            "canonical_id_namespace": CANONICAL_NAMESPACE,
            "team_identity_registry_version": team_registry.get("registry_version") if team_registry_file.is_file() else None,
            "fixture_identity_registry_version": fixture_registry.get("registry_version") if fixture_registry_file.is_file() else None,
            "fixture_projection_version": projection["projection_version"],
            "schedule_evidence_registry_version": schedule_registry.get("registry_version") if schedule_evidence_file.is_file() else None,
            "readiness_assessment_version": assessment["assessment_version"],
        },
    )
    response["fixture_readiness"]["selection_ready"] = selection_ready
    if results_missing:
        response["diagnostics"]["missing_fields"].append("team_history.results_dataset")
    if statistics_missing:
        response["diagnostics"]["missing_fields"].append("team_history.match_statistics_dataset")
    if seasons_missing:
        response["diagnostics"]["missing_fields"].append("team_history.season_catalogue")
    if model_features_missing and source_fixture["source_id"] == "openligadb":
        response["diagnostics"]["missing_fields"].append(
            "team_history.model_feature_match_observations_dataset"
        )

    # Team histories are independent evidence projections. They are returned
    # only for teams whose source identities resolve through reviewed links.
    profiles_for_evidence: dict[str, Any] = {"home": None, "away": None}
    previous_season_id = _previous_season_id(
        seasons, source_fixture["competition_id"], source_fixture["season_id"]
    )
    history_season_ids = [source_fixture["season_id"]]
    if previous_season_id:
        history_season_ids.append(previous_season_id)
    else:
        response["diagnostics"]["missing_fields"].append(
            "team_history.immediately_preceding_season"
        )
    if kickoff and team_registry_file.is_file():
        from .team_history_profiles import build_team_history_profile

        profile_args = {
            "source_id": source_fixture["source_id"],
            "competition_id": source_fixture["competition_id"],
            "season_id": source_fixture["season_id"],
            "history_season_ids": history_season_ids,
            "model_feature_observations": model_feature_observations,
            "selected_kickoff_utc": history_as_of,
            "fixtures": fixtures,
            "results": results,
            "statistics": statistics,
            "teams": teams,
            "team_registry": team_registry,
        }
        for side, canonical_team_id in (
            ("home", identity["canonical_home_team_id"]),
            ("away", identity["canonical_away_team_id"]),
        ):
            if not canonical_team_id:
                response["diagnostics"]["missing_fields"].append(
                    f"team_profiles.{side}.reviewed_canonical_team_identity"
                )
                response["diagnostics"]["blockers"].append(
                    f"team_profiles_{side}_canonical_identity_unresolved"
                )
                continue
            profile, profile_diagnostics, profile_invalid = build_team_history_profile(
                canonical_team_id=canonical_team_id,
                team_name=fixture[f"{side}_team_name"],
                **profile_args,
            )
            profiles_for_evidence[side] = profile
            response["team_profiles"][side] = {
                **profile,
                "source_provenance": [
                    {key: value for key, value in provenance.items() if key != "record_hash"}
                    for provenance in profile["source_provenance"]
                ],
                "recent_matches": [
                    {
                        **{
                            key: value for key, value in match.items()
                            if key not in {"season_id", "competition_id", "score_semantics", "score_correction", "score_provenance"}
                        },
                        "source_provenance": [
                            {key: value for key, value in provenance.items() if key != "record_hash"}
                            for provenance in match["source_provenance"]
                        ],
                    }
                    for match in profile["recent_matches"]
                ],
            }
            response["diagnostics"]["missing_fields"].extend(
                f"team_profiles.{side}.{item}" for item in profile_diagnostics
            )
            response["diagnostics"]["invalid_observations"].extend(profile_invalid)
            if "history_fewer_than_10_verified_completed_matches" in profile_diagnostics:
                response["diagnostics"]["blockers"].append(
                    f"team_profiles_{side}_history_incomplete"
                )
    else:
        response["diagnostics"]["missing_fields"].extend([
            "team_profiles.home.reviewed_canonical_team_identity_or_kickoff",
            "team_profiles.away.reviewed_canonical_team_identity_or_kickoff",
        ])

    # The home/away component is a descriptive evidence projection only.
    # It is emitted only when the target fixture has reviewed canonical IDs
    # and both side profiles were built from approved source links.
    if (
        identity["identity_status"] == "evidence_reviewed"
        and identity["canonical_fixture_id"]
        and identity["canonical_home_team_id"]
        and identity["canonical_away_team_id"]
        and response["team_profiles"]["home"] is not None
        and response["team_profiles"]["away"] is not None
        and kickoff
        and source_url
        and provenance_retrieved
    ):
        from .home_away_evidence_v2 import (
            HomeAwayEvidenceV2Error,
            build_home_away_performance_evidence_v2,
        )

        home_away_target = {
            "canonical_fixture_id": identity["canonical_fixture_id"],
            "source_id": source_fixture["source_id"],
            "source_fixture_id": source_fixture["fixture_id"],
            "source_record_hash": source_fixture["record_hash"],
            "source_url": source_url,
            "retrieved_at_utc": provenance_retrieved,
            "source_updated_at_utc": source_fixture.get("source_updated_at_utc"),
            "competition_id": source_fixture["competition_id"],
            "season_id": source_fixture["season_id"],
            "kickoff_at_utc": kickoff,
            "canonical_home_team_id": identity["canonical_home_team_id"],
            "canonical_away_team_id": identity["canonical_away_team_id"],
        }
        try:
            response["home_away_evidence"] = build_home_away_performance_evidence_v2(
                home_away_target,
                profiles_for_evidence["home"],
                profiles_for_evidence["away"],
                history_season_ids=history_season_ids,
                previous_season_id=previous_season_id,
            )
        except HomeAwayEvidenceV2Error as error:
            response["diagnostics"]["missing_fields"].append(
                "home_away_evidence.validated_canonical_history_profiles"
            )
            response["diagnostics"]["invalid_observations"].append({
                "field": "home_away_evidence",
                "reason": str(error),
            })
            response["diagnostics"]["blockers"].append(
                "home_away_evidence_failed_validation"
            )
    else:
        response["diagnostics"]["missing_fields"].append(
            "home_away_evidence.reviewed_fixture_identity_or_team_profiles"
        )

    response["diagnostics"]["missing_fields"] = sorted(set(response["diagnostics"]["missing_fields"]))
    response["diagnostics"]["blockers"] = sorted(set(response["diagnostics"]["blockers"]))
    validate_prediction_response_v2(response)
    return response


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", required=True)
    parser.add_argument("--data-dir", default="snapshot/processed")
    parser.add_argument("--team-registry", required=True)
    parser.add_argument("--fixture-registry", required=True)
    parser.add_argument("--schedule-evidence", required=True)
    parser.add_argument("--freshness-limit-hours", type=float, required=True)
    parser.add_argument("--output", default="prediction_data_response_v2.json")
    parser.add_argument("--snapshot-error", default="")
    args = parser.parse_args()
    request = json.loads(Path(args.request).read_text(encoding="utf-8"))
    metadata = {
        "run_id": os.environ.get("SNAPSHOT_RUN_ID"),
        "artifact_id": os.environ.get("SNAPSHOT_ARTIFACT_ID"),
        "head_sha": os.environ.get("SNAPSHOT_HEAD_SHA"),
    }
    if args.snapshot_error.strip():
        stamp = _stamp(datetime.now(timezone.utc))
        response = _base_response(
            request["request_id"], stamp, status="ERROR",
            blockers=["retained_snapshot_unavailable_or_invalid"],
            missing=["canonical_snapshot"],
        )
        response["error"] = {
            "code": "NO_VALID_CANONICAL_SNAPSHOT",
            "message": args.snapshot_error.strip(),
        }
    else:
        response = build_prediction_response_v2(
            request,
            data_dir=args.data_dir,
            team_registry_path=args.team_registry,
            fixture_registry_path=args.fixture_registry,
            schedule_evidence_path=args.schedule_evidence,
            freshness_limit_hours=args.freshness_limit_hours,
            snapshot_metadata=metadata,
        )
    Path(args.output).write_text(json.dumps(response, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(response, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
