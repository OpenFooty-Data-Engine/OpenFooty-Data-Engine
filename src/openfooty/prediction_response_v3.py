"""Build one correlated v3 prediction response from retained, reviewed inputs.

v3 is produced *alongside* v2: the untouched v2 builder supplies the fixture
identity, schedule evidence and team histories, and this module adds evidence
coverage, typed availability, a typed tactics block and per-match opponent
strength. Relaxed 6-9 match windows apply only here, never to v2.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openfooty.opponent_strength_asof import build_opponent_strength_asof
from openfooty.prediction_contract_v3 import validate_prediction_response_v3
from openfooty.prediction_policy import load_policy
from openfooty.prediction_response_v2 import (
    _previous_season_id,
    _read_csv_if_present,
    _stamp,
    build_prediction_response_v2,
)
from openfooty.tactical_rule_score import v3_tactics_block

CONTRACT_VERSION = "openfooty-prediction-data-v3"
AVAILABILITY_STATUSES = {
    "confirmed_available",
    "confirmed_unavailable",
    "doubtful",
    "unknown",
}
TACTIC_SUB_SCORES = (
    "playing_style",
    "defensive_structure",
    "attacking_approach",
    "tactical_compatibility",
)


def _status(count: int, minimum: int, full: int) -> str:
    if count >= full:
        return "full"
    if count >= minimum:
        return "limited"
    return "insufficient"


def _coverage_block(count: int, threshold: dict[str, int]) -> dict[str, Any]:
    minimum = int(threshold["minimum"])
    full = int(threshold["full"])
    return {
        "count": count,
        "minimum": minimum,
        "full": full,
        "status": _status(count, minimum, full),
    }


def _typed_availability(value: Any) -> dict[str, Any]:
    if isinstance(value, dict) and value.get("status") in AVAILABILITY_STATUSES:
        return {
            "status": value["status"],
            "players": list(value.get("players") or []),
            "as_of_utc": value.get("as_of_utc"),
            "source_provenance": list(value.get("source_provenance") or []),
        }
    return {
        "status": "unknown",
        "players": [],
        "as_of_utc": None,
        "source_provenance": [],
    }


def _tactics_block() -> dict[str, Any]:
    block: dict[str, Any] = {
        "assessment_basis": "unavailable",
        "matches_reviewed": 0,
    }
    block.update({name: None for name in TACTIC_SUB_SCORES})
    return block


def _source_target(fixtures: list[dict[str, str]], response: dict[str, Any]) -> dict[str, Any] | None:
    fixture = response.get("fixture")
    if not isinstance(fixture, dict):
        return None
    source_identity = fixture.get("source_identity") or {}
    source_fixture_id = source_identity.get("source_fixture_id")
    kickoff = (fixture.get("kickoff") or {}).get("kickoff_at_utc")
    if not source_fixture_id or not kickoff:
        return None
    row = next(
        (
            item
            for item in fixtures
            if item.get("fixture_id") == source_fixture_id
            and item.get("competition_id") == fixture.get("competition_id")
            and item.get("season_id") == fixture.get("season_id")
        ),
        None,
    )
    if row is None:
        return None
    return {
        "fixture_id": row["fixture_id"],
        "competition_id": row["competition_id"],
        "season_id": row["season_id"],
        "home_team_id": row["home_team_id"],
        "away_team_id": row["away_team_id"],
        "kickoff_utc": kickoff,
        "source_id": row["source_id"],
        "source_record_id": row["source_record_id"],
        "record_hash": row["record_hash"],
        "source_url": row["source_url"],
        "retrieved_at_utc": row["retrieved_at_utc"],
    }


def _attach_opponent_strength(
    profile: dict[str, Any],
    asof: dict[str, Any] | None,
    side: str,
    fallback_reason: str,
) -> None:
    entries: dict[str, dict[str, Any]] = {}
    if isinstance(asof, dict):
        for entry in (asof.get(side) or {}).get("matches", []):
            entries[str(entry["source_fixture_id"])] = entry
    for match in profile.get("recent_matches", []):
        entry = entries.get(str(match.get("source_fixture_id")))
        if entry is None:
            match.update(
                {
                    "opponent_strength": None,
                    "opponent_strength_status": "unrated",
                    "opponent_strength_basis": "unavailable",
                    "opponent_strength_unavailable_reason": fallback_reason,
                }
            )
        else:
            match.update(
                {
                    "opponent_strength": entry["opponent_strength"],
                    "opponent_strength_status": entry["opponent_strength_status"],
                    "opponent_strength_basis": entry["opponent_strength_basis"],
                    "opponent_strength_unavailable_reason": entry[
                        "opponent_strength_unavailable_reason"
                    ],
                }
            )


def _remove_history_blocker(response: dict[str, Any], side: str) -> None:
    blocker = f"team_profiles_{side}_history_incomplete"
    diagnostics = response["diagnostics"]
    diagnostics["blockers"] = [item for item in diagnostics["blockers"] if item != blocker]
    readiness = response.get("fixture_readiness") or {}
    if isinstance(readiness.get("blockers"), list):
        readiness["blockers"] = [item for item in readiness["blockers"] if item != blocker]


def build_prediction_response_v3(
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
    tactical_assessment: dict[str, Any] | None = None,
) -> dict[str, Any]:
    response = build_prediction_response_v2(
        request,
        data_dir=data_dir,
        team_registry_path=team_registry_path,
        fixture_registry_path=fixture_registry_path,
        schedule_evidence_path=schedule_evidence_path,
        freshness_limit_hours=freshness_limit_hours,
        snapshot_metadata=snapshot_metadata,
        now=now,
        as_of_utc=as_of_utc,
        allow_historical_season=allow_historical_season,
    )
    response = copy.deepcopy(response)
    response["contract_version"] = CONTRACT_VERSION
    policy = load_policy()
    response["policy_version"] = policy["policy_version"]
    thresholds = policy["thresholds"]
    minimum_matches = int(thresholds["rated_opponents"]["minimum"])

    root = Path(data_dir)
    fixtures = _read_csv_if_present(root / "fixtures.csv")
    results = _read_csv_if_present(root / "results.csv")
    seasons = _read_csv_if_present(root / "seasons.csv")
    target = _source_target(fixtures, response)
    asof = None
    asof_reason = "target_fixture_unresolved"
    if target is not None:
        previous_season_id = _previous_season_id(
            seasons, target["competition_id"], target["season_id"]
        )
        asof = build_opponent_strength_asof(
            fixtures=fixtures,
            results=results,
            target=target,
            current_season_id=target["season_id"],
            previous_season_id=previous_season_id,
            same_competition_only=True,
            minimum_matches=minimum_matches,
        )
        if asof.get("status") != "available":
            asof_reason = asof.get("reason") or "opponent_strength_unavailable"

    for side in ("home", "away"):
        profile = response["team_profiles"].get(side)
        if profile is None:
            continue
        _attach_opponent_strength(profile, asof, side, asof_reason)
        matches = profile["recent_matches"]
        venue_count = sum(1 for item in matches if item.get("venue") == side)
        rated_count = sum(
            1 for item in matches if item.get("opponent_strength_status") == "rated"
        )
        profile["evidence_coverage"] = {
            "recent_matches": _coverage_block(len(matches), thresholds["recent_matches"]),
            "venue_matches": _coverage_block(venue_count, thresholds["venue_matches"]),
            "rated_opponents": _coverage_block(rated_count, thresholds["rated_opponents"]),
        }
        profile["availability"] = _typed_availability(profile.get("availability"))
        profile["tactics"] = (
            v3_tactics_block(tactical_assessment, side)
            if tactical_assessment is not None
            else _tactics_block()
        )
        if profile["evidence_coverage"]["recent_matches"]["status"] in {"full", "limited"}:
            _remove_history_blocker(response, side)
            response["diagnostics"]["warnings"].append(
                f"team_profiles.{side}.history_limited"
            )

    response["diagnostics"]["blockers"] = sorted(set(response["diagnostics"]["blockers"]))
    validate_prediction_response_v3(response)
    return response


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", required=True)
    parser.add_argument("--data-dir", default="snapshot/processed")
    parser.add_argument("--team-registry", required=True)
    parser.add_argument("--fixture-registry", required=True)
    parser.add_argument("--schedule-evidence", required=True)
    parser.add_argument("--freshness-limit-hours", type=float, required=True)
    parser.add_argument("--output", default="prediction_data_response_v3.json")
    parser.add_argument("--snapshot-error", default="")
    args = parser.parse_args()
    request = json.loads(Path(args.request).read_text(encoding="utf-8"))
    metadata = {
        "run_id": os.environ.get("SNAPSHOT_RUN_ID"),
        "artifact_id": os.environ.get("SNAPSHOT_ARTIFACT_ID"),
        "head_sha": os.environ.get("SNAPSHOT_HEAD_SHA"),
    }
    if args.snapshot_error.strip():
        from openfooty.prediction_response_v2 import _base_response

        stamp = _stamp(datetime.now(timezone.utc))
        response = _base_response(
            request["request_id"],
            stamp,
            status="ERROR",
            blockers=["retained_snapshot_unavailable_or_invalid"],
            missing=["canonical_snapshot"],
        )
        response["error"] = {
            "code": "NO_VALID_CANONICAL_SNAPSHOT",
            "message": args.snapshot_error.strip(),
        }
        response["contract_version"] = CONTRACT_VERSION
        response["policy_version"] = load_policy()["policy_version"]
        validate_prediction_response_v3(response)
    else:
        response = build_prediction_response_v3(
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
