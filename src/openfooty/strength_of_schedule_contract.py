"""Schema and semantic validation for strength-of-schedule feature v1."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping

from jsonschema import Draft202012Validator, FormatChecker

SCHEMA_PATH = (
    Path(__file__).resolve().parents[2]
    / "contracts"
    / "strength-of-schedule-feature.v1.schema.json"
)


class StrengthOfScheduleContractError(ValueError):
    """A strength-of-schedule feature violates its versioned contract."""


OPPONENT_RATING_WINDOW = 38
OPPONENT_RATING_MINIMUM = 10


def _instant(value: object, field: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        raise StrengthOfScheduleContractError(f"{field} must be a timezone-aware timestamp") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise StrengthOfScheduleContractError(f"{field} must be a timezone-aware timestamp")
    return parsed


def _coverage_status(count: int, minimum: int) -> str:
    if count >= 10:
        return "full"
    if count >= minimum:
        return "limited"
    return "insufficient"


def _rating_coverage_status(count: int) -> str:
    if count >= OPPONENT_RATING_WINDOW:
        return "full"
    if count >= OPPONENT_RATING_MINIMUM:
        return "limited"
    return "insufficient"


def _validate_rating(rating: Mapping[str, Any], expected_opponent: str, rated_kickoff: str) -> None:
    if rating["opponent_team_id"] != expected_opponent:
        raise StrengthOfScheduleContractError("opponent rating team identity mismatch")
    if rating["as_of_kickoff_utc"] != rated_kickoff:
        raise StrengthOfScheduleContractError("opponent rating as-of kickoff mismatch")
    count = rating["used_match_count"]
    if rating["required_matches"] != OPPONENT_RATING_MINIMUM:
        raise StrengthOfScheduleContractError("opponent rating required_matches must equal the PPG38 minimum")
    status = _rating_coverage_status(count)
    if rating["coverage_status"] != status:
        raise StrengthOfScheduleContractError("opponent rating coverage status contradicts its match count")
    rated = count >= OPPONENT_RATING_MINIMUM
    if rating["coverage_complete"] is not rated:
        raise StrengthOfScheduleContractError("opponent rating completeness contradicts its match count")
    if len(rating["history_match_ids"]) != count or len(rating["provenance"]) != count:
        raise StrengthOfScheduleContractError("opponent rating history/provenance count mismatch")
    if len(set(rating["history_match_ids"])) != count:
        raise StrengthOfScheduleContractError("opponent rating contains duplicate history match IDs")
    if rated != (rating["weighted_points_rate"] is not None):
        raise StrengthOfScheduleContractError(
            "opponent rating value must be present only for rated history"
        )
    if rating["rating_basis"] != "ppg38_x100" or rating["rating_window"] != OPPONENT_RATING_WINDOW:
        raise StrengthOfScheduleContractError("opponent rating basis/window must be ppg38_x100 over 38 matches")
    if rated:
        ppg = rating["points_per_game"]
        if ppg is None or rating["ppg_x100"] is None:
            raise StrengthOfScheduleContractError("rated opponent must carry a points-per-game value")
        if abs(rating["ppg_x100"] - round(100 * ppg / 3, 6)) > 1e-9:
            raise StrengthOfScheduleContractError("opponent ppg_x100 does not match its points per game")
        if abs(rating["weighted_points_rate"] - round(ppg / 3, 6)) > 1e-9:
            raise StrengthOfScheduleContractError("opponent points rate does not match its points per game")
    elif rating["points_per_game"] is not None or rating["ppg_x100"] is not None:
        raise StrengthOfScheduleContractError("unrated opponent must not carry a points-per-game value")
    as_of = _instant(rated_kickoff, "opponent as-of kickoff")
    for row in rating["provenance"]:
        if _instant(row["kickoff_utc"], "opponent history kickoff") >= as_of:
            raise StrengthOfScheduleContractError("opponent history includes same-time or future match")
        availability = row.get("availability_utc") or row["retrieved_at_utc"]
        if _instant(availability, "opponent history availability") >= as_of:
            raise StrengthOfScheduleContractError("opponent history includes late-available evidence")


def validate_strength_of_schedule_feature(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Validate schema and cross-field invariants without changing the payload."""
    if not isinstance(payload, Mapping):
        raise StrengthOfScheduleContractError("feature must be an object")
    detached = json.loads(json.dumps(dict(payload), allow_nan=False))
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    errors = sorted(
        Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(detached),
        key=lambda error: (list(map(str, error.absolute_path)), error.message),
    )
    if errors:
        first = errors[0]
        path = ".".join(str(part) for part in first.absolute_path) or "<root>"
        raise StrengthOfScheduleContractError(f"Schema validation failed at {path}: {first.message}")

    target = detached["target_fixture"]
    policy = detached["history_policy"]
    if policy["current_season_id"] == policy["previous_season_id"]:
        raise StrengthOfScheduleContractError("current and previous season IDs must differ")
    if policy["active_season_ids"] != [
        policy["current_season_id"], policy["previous_season_id"]
    ]:
        raise StrengthOfScheduleContractError("active season IDs must match the declared two-season scope")
    minimum_matches = policy["minimum_matches"]
    if not (6 <= minimum_matches <= 10):
        raise StrengthOfScheduleContractError("history policy minimum_matches must be between 6 and 10")
    target_kickoff = _instant(target["kickoff_utc"], "target kickoff")
    if detached["as_of_kickoff_utc"] != target["kickoff_utc"]:
        raise StrengthOfScheduleContractError("feature as-of kickoff does not match target fixture")
    if _instant(target["retrieved_at_utc"], "target retrieval") >= target_kickoff:
        raise StrengthOfScheduleContractError("target fixture was not retrieved before kickoff")

    for side, role in (("home_team", "home"), ("away_team", "away")):
        team = detached[side]
        if team["target_role"] != role:
            raise StrengthOfScheduleContractError(f"{side} target role mismatch")
        count = team["used_match_count"]
        if team["required_matches"] != minimum_matches:
            raise StrengthOfScheduleContractError(f"{side} required_matches disagrees with the history policy")
        team_status = _coverage_status(count, minimum_matches)
        if team["coverage_status"] != team_status:
            raise StrengthOfScheduleContractError(f"{side} team coverage status contradicts its match count")
        complete_team = count >= 10
        if team["team_history_complete"] is not complete_team:
            raise StrengthOfScheduleContractError(f"{side} team history completeness contradicts its match count")
        if len(team["history_match_ids"]) != count or len(team["provenance"]) != count:
            raise StrengthOfScheduleContractError(f"{side} team history/provenance count mismatch")
        if len(set(team["history_match_ids"])) != count:
            raise StrengthOfScheduleContractError(f"{side} team history contains duplicate match IDs")
        if len(team["opponents"]) != count:
            raise StrengthOfScheduleContractError(f"{side} opponent count does not match selected team history")
        rated = sum(
            1 for item in team["opponents"]
            if item["opponent_strength"]["coverage_status"] in {"full", "limited"}
        )
        fully_rated = sum(
            1 for item in team["opponents"]
            if item["opponent_strength"]["coverage_complete"]
        )
        if team["rated_opponent_count"] != rated:
            raise StrengthOfScheduleContractError(f"{side} rated opponent count is inconsistent")
        if team["fully_rated_opponent_count"] != fully_rated:
            raise StrengthOfScheduleContractError(f"{side} fully rated opponent count is inconsistent")
        if team["opponent_coverage_status"] != _coverage_status(rated, minimum_matches):
            raise StrengthOfScheduleContractError(f"{side} opponent coverage status contradicts its rating count")
        if team["opponent_rating_coverage"] != {
            "rated": rated, "required": minimum_matches, "full": 10,
        }:
            raise StrengthOfScheduleContractError(f"{side} opponent rating coverage is inconsistent")
        if complete_team != team["opponent_ratings_complete"] and team["opponent_ratings_complete"]:
            raise StrengthOfScheduleContractError(f"{side} opponent ratings cannot be complete with incomplete team history")
        all_ratings_complete = complete_team and all(
            item["opponent_strength"]["coverage_complete"] for item in team["opponents"]
        )
        if team["opponent_ratings_complete"] is not all_ratings_complete:
            raise StrengthOfScheduleContractError(f"{side} opponent rating completeness is inconsistent")
        if all_ratings_complete != (team["weighted_strength_of_schedule"] is not None):
            raise StrengthOfScheduleContractError(f"{side} schedule-strength value contradicts evidence completeness")
        for item in team["opponents"]:
            if item["team_match_id"] not in team["history_match_ids"]:
                raise StrengthOfScheduleContractError(f"{side} opponent row is not linked to selected team history")
            if _instant(item["team_match_kickoff_utc"], "team match kickoff") >= target_kickoff:
                raise StrengthOfScheduleContractError(f"{side} team history includes same-time or future match")
            _validate_rating(
                item["opponent_strength"],
                item["opponent_team_id"],
                item["team_match_kickoff_utc"],
            )
    if detached["home_team"]["team_id"] == detached["away_team"]["team_id"]:
        raise StrengthOfScheduleContractError("home and away team identities must differ")
    return detached
