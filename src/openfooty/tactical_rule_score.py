"""Rank-based tactical score for the frozen V1 baseline.

This implements Overcoming Blockers §1.6 and Model Decision Register D1. The
score uses only pre-match shot statistics from teams in the same division, so a
historical match can be scored without knowing its result.

Ranks are on [0, 1], where 1 is the strongest value for that dimension. A
missing metric stays missing: this module never substitutes a neutral rank or a
zero. When the required inputs are unavailable, the assessment is explicitly
``unavailable`` and the caller decides whether the forecast is limited or
blocked.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

TACTICAL_RULE_VERSION = "tactical-rank-rules-v1"

TACTICAL_WEIGHTS = {
    "playing_style": 6.0,
    "defensive_structure": 7.0,
    "attacking_approach": 7.0,
    "tactical_compatibility": 10.0,
}
TACTICAL_WEIGHT_TOTAL = sum(TACTICAL_WEIGHTS.values())

REQUIRED_METRICS = (
    "shot_share",
    "shots_on_target_for_per_match",
    "shots_on_target_against_per_match",
)


class TacticalRuleError(ValueError):
    """Raised when a tactical rank cannot be computed safely."""


def _rate(value: Any, field: str) -> float | None:
    if value is None or str(value).strip() == "":
        return None
    if isinstance(value, bool):
        raise TacticalRuleError(f"{field} must be a number, not a boolean")
    try:
        parsed = float(value)
    except (TypeError, ValueError) as error:
        raise TacticalRuleError(f"{field} must be numeric") from error
    if not math.isfinite(parsed) or parsed < 0:
        raise TacticalRuleError(f"{field} must be a finite non-negative number")
    return parsed


def percentile_ranks(values: Mapping[str, float]) -> dict[str, float]:
    """Return percentile ranks on [0, 1], with ties sharing their average rank.

    A rank of 0 is the lowest value and 1 is the highest. The function refuses
    to rank fewer than two teams because a one-team percentile is undefined.
    """
    if not isinstance(values, Mapping):
        raise TacticalRuleError("values must be a mapping of team_id to number")
    cleaned: dict[str, float] = {}
    for team_id, value in values.items():
        parsed = _rate(value, f"rank value for {team_id}")
        if parsed is not None:
            cleaned[str(team_id)] = parsed
    if len(cleaned) < 2:
        raise TacticalRuleError("at least two teams are required to compute a rank")

    ordered = sorted(cleaned.items(), key=lambda item: (item[1], item[0]))
    denominator = len(ordered) - 1
    ranks: dict[str, float] = {}
    index = 0
    while index < len(ordered):
        end = index
        while end + 1 < len(ordered) and ordered[end + 1][1] == ordered[index][1]:
            end += 1
        average_position = (index + end) / 2.0
        rank = average_position / denominator
        for position in range(index, end + 1):
            ranks[ordered[position][0]] = round(rank, 6)
        index = end + 1
    return ranks


def _shot_share(rates: Mapping[str, Any], team_id: str) -> float | None:
    explicit = _rate(rates.get("shot_share"), f"{team_id}.shot_share")
    if explicit is not None:
        if explicit > 1.0:
            raise TacticalRuleError(f"{team_id}.shot_share must be between 0 and 1")
        return explicit
    shots_for = _rate(
        rates.get("shots_for_per_match"), f"{team_id}.shots_for_per_match"
    )
    shots_against = _rate(
        rates.get("shots_against_per_match"), f"{team_id}.shots_against_per_match"
    )
    if shots_for is None or shots_against is None:
        return None
    total = shots_for + shots_against
    if total <= 0:
        return None
    return shots_for / total


def division_ranks(
    team_rates: Mapping[str, Mapping[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Rank every team in a division on the three tactical inputs.

    Each team needs a shot share, shots on target made per match and shots on
    target conceded per match. A metric with fewer than two observations is
    left unranked for every team rather than filled with a neutral value.
    """
    if not isinstance(team_rates, Mapping):
        raise TacticalRuleError("team_rates must be a mapping of team_id to rates")

    shares: dict[str, float] = {}
    attack: dict[str, float] = {}
    defence_conceded: dict[str, float] = {}
    missing: dict[str, list[str]] = {}

    for raw_team_id, raw_rates in team_rates.items():
        team_id = str(raw_team_id)
        if not isinstance(raw_rates, Mapping):
            raise TacticalRuleError(f"rates for {team_id} must be a mapping")
        team_missing: list[str] = []

        share = _shot_share(raw_rates, team_id)
        if share is None:
            team_missing.append("shot_share")
        else:
            shares[team_id] = share

        shots_on_target_for = _rate(
            raw_rates.get("shots_on_target_for_per_match"),
            f"{team_id}.shots_on_target_for_per_match",
        )
        if shots_on_target_for is None:
            team_missing.append("shots_on_target_for_per_match")
        else:
            attack[team_id] = shots_on_target_for

        shots_on_target_against = _rate(
            raw_rates.get("shots_on_target_against_per_match"),
            f"{team_id}.shots_on_target_against_per_match",
        )
        if shots_on_target_against is None:
            team_missing.append("shots_on_target_against_per_match")
        else:
            defence_conceded[team_id] = shots_on_target_against

        if team_missing:
            missing[team_id] = team_missing

    style_ranks = percentile_ranks(shares) if len(shares) >= 2 else {}
    attack_ranks = percentile_ranks(attack) if len(attack) >= 2 else {}
    conceded_ranks = (
        percentile_ranks(defence_conceded) if len(defence_conceded) >= 2 else {}
    )

    output: dict[str, dict[str, Any]] = {}
    for team_id in team_rates:
        team_id = str(team_id)
        style = style_ranks.get(team_id)
        attack_rank = attack_ranks.get(team_id)
        conceded_rank = conceded_ranks.get(team_id)
        defence = None if conceded_rank is None else round(1.0 - conceded_rank, 6)
        output[team_id] = {
            "playing_style_rank": style,
            "attacking_approach_rank": attack_rank,
            "defensive_structure_rank": defence,
            "missing_metrics": missing.get(team_id, []),
            "rank_basis": {
                "playing_style": "shot_share",
                "attacking_approach": "shots_on_target_for_per_match",
                "defensive_structure": "1 - shots_on_target_against_per_match_rank",
            },
        }
    return output


def _require_rank(ranks: Mapping[str, Any], key: str) -> float:
    value = ranks.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TacticalRuleError(f"missing or invalid rank {key}")
    parsed = float(value)
    if not 0.0 <= parsed <= 1.0:
        raise TacticalRuleError(f"rank {key} must be between 0 and 1")
    return parsed


def _sub_scores(ranks: Mapping[str, Any], matchup: float) -> dict[str, float]:
    style_rank = _require_rank(ranks, "playing_style_rank")
    defence_rank = _require_rank(ranks, "defensive_structure_rank")
    attack_rank = _require_rank(ranks, "attacking_approach_rank")
    return {
        "playing_style": round(style_rank * 100.0, 1),
        "defensive_structure": round(defence_rank * 100.0, 1),
        "attacking_approach": round(attack_rank * 100.0, 1),
        "tactical_compatibility": round(matchup * 10.0, 1),
    }


def _tactical_score(sub_scores: Mapping[str, float]) -> float:
    weighted = sum(
        sub_scores[name] * weight for name, weight in TACTICAL_WEIGHTS.items()
    )
    return round(weighted / TACTICAL_WEIGHT_TOTAL, 1)


def score_tactical_matchup(
    home_ranks: Mapping[str, Any],
    away_ranks: Mapping[str, Any],
    *,
    home_team_id: str,
    away_team_id: str,
    matches_reviewed: int,
    cross_division: bool = False,
) -> dict[str, Any]:
    """Score one match from the two teams' division ranks.

    The matchup formula is the one in Overcoming Blockers §1.6. The returned
    sub-scores are on 0–100 so they can be consumed by the existing seven-
    component model without a second scale.
    """
    if isinstance(matches_reviewed, bool) or not isinstance(matches_reviewed, int):
        raise TacticalRuleError("matches_reviewed must be an integer")
    if matches_reviewed < 0:
        raise TacticalRuleError("matches_reviewed must be non-negative")

    home_attack = _require_rank(home_ranks, "attacking_approach_rank")
    home_defence = _require_rank(home_ranks, "defensive_structure_rank")
    away_attack = _require_rank(away_ranks, "attacking_approach_rank")
    away_defence = _require_rank(away_ranks, "defensive_structure_rank")

    home_matchup = 10.0 * (
        0.5
        + (
            home_attack * (1.0 - away_defence)
            - away_attack * (1.0 - home_defence)
        )
        / 2.0
    )
    home_matchup = max(0.0, min(10.0, home_matchup))
    away_matchup = 10.0 - home_matchup

    home_subscores = _sub_scores(home_ranks, home_matchup)
    away_subscores = _sub_scores(away_ranks, away_matchup)

    return {
        "available": True,
        "assessment_basis": "rule_scored",
        "rules_version": TACTICAL_RULE_VERSION,
        "matches_reviewed": matches_reviewed,
        "cross_division": bool(cross_division),
        "home": {
            "team_id": str(home_team_id),
            "ranks": dict(home_ranks),
            "sub_scores": home_subscores,
            "weighted_contributions": {
                name: round(home_subscores[name] * weight / 100.0, 2)
                for name, weight in TACTICAL_WEIGHTS.items()
            },
            "tactical_score": _tactical_score(home_subscores),
        },
        "away": {
            "team_id": str(away_team_id),
            "ranks": dict(away_ranks),
            "sub_scores": away_subscores,
            "weighted_contributions": {
                name: round(away_subscores[name] * weight / 100.0, 2)
                for name, weight in TACTICAL_WEIGHTS.items()
            },
            "tactical_score": _tactical_score(away_subscores),
        },
    }


def unavailable_tactics(reason: str) -> dict[str, Any]:
    """Return an explicit unavailable assessment; never a neutral score."""
    return {
        "available": False,
        "assessment_basis": "unavailable",
        "rules_version": TACTICAL_RULE_VERSION,
        "reason": str(reason),
        "home": None,
        "away": None,
    }


def build_rule_scored_tactics(
    *,
    home_team_id: str,
    away_team_id: str,
    team_rates: Mapping[str, Mapping[str, Any]],
    matches_reviewed: int,
    cross_division: bool = False,
) -> dict[str, Any]:
    """Build a complete rule-scored assessment for one fixture."""
    ranks = division_ranks(team_rates)
    home_ranks = ranks.get(str(home_team_id))
    away_ranks = ranks.get(str(away_team_id))
    if home_ranks is None or away_ranks is None:
        return unavailable_tactics("both teams must be present in the division rates")
    missing = sorted(
        set(home_ranks.get("missing_metrics", []))
        | set(away_ranks.get("missing_metrics", []))
    )
    if missing:
        return unavailable_tactics("missing tactical metrics: " + ", ".join(missing))
    try:
        return score_tactical_matchup(
            home_ranks,
            away_ranks,
            home_team_id=home_team_id,
            away_team_id=away_team_id,
            matches_reviewed=matches_reviewed,
            cross_division=cross_division,
        )
    except TacticalRuleError as error:
        return unavailable_tactics(str(error))


def v3_tactics_block(assessment: Mapping[str, Any], side: str) -> dict[str, Any]:
    """Convert one side of a rule-scored assessment into the v3 tactics block."""
    if side not in {"home", "away"}:
        raise TacticalRuleError("side must be 'home' or 'away'")
    if assessment.get("available") is not True:
        return {
            "assessment_basis": "unavailable",
            "matches_reviewed": 0,
            "playing_style": None,
            "defensive_structure": None,
            "attacking_approach": None,
            "tactical_compatibility": None,
        }
    team = assessment[side]
    sub_scores = team["sub_scores"]
    return {
        "assessment_basis": "rule_scored",
        "matches_reviewed": int(assessment["matches_reviewed"]),
        "playing_style": sub_scores["playing_style"],
        "defensive_structure": sub_scores["defensive_structure"],
        "attacking_approach": sub_scores["attacking_approach"],
        "tactical_compatibility": sub_scores["tactical_compatibility"],
        "rules_version": assessment["rules_version"],
        "cross_division": bool(assessment.get("cross_division", False)),
    }
