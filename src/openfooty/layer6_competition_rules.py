"""Pure, offline evaluators for the explicitly transcribed RFEF Primera and Segunda rules.

This module is not wired into ingestion, canonical standings, feature generation,
training or prediction. It only evaluates supplied evidence and returns unresolved
states whenever the rule text or required inputs do not decide an order.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def rank_segunda_two_club_tie(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Apply Article 17's two-club final-classification order."""
    if len(rows) != 2:
        return {"status": "INVALID_TWO_CLUB_INPUT", "ordered_team_ids": []}
    if any(not isinstance(row, dict) for row in rows):
        return {"status": "INVALID_TWO_CLUB_INPUT", "ordered_team_ids": []}
    ids = [str(row.get("team_id") or "") for row in rows]
    if not all(ids) or len(set(ids)) != 2:
        return {"status": "INVALID_TEAM_IDENTITY", "ordered_team_ids": []}
    fields = (
        "head_to_head_goal_difference",
        "overall_goal_difference",
        "overall_goals_scored",
        "fair_play_rank",
    )
    if any(not all(_number(row.get(field)) for field in fields) for row in rows):
        return {
            "status": "UNRESOLVED_REQUIRED_TIE_BREAK_EVIDENCE_MISSING",
            "ordered_team_ids": [],
        }
    ranked = sorted(
        rows,
        key=lambda row: (
            -row["head_to_head_goal_difference"],
            -row["overall_goal_difference"],
            -row["overall_goals_scored"],
            row["fair_play_rank"],
        ),
    )
    first_key = (
        -ranked[0]["head_to_head_goal_difference"],
        -ranked[0]["overall_goal_difference"],
        -ranked[0]["overall_goals_scored"],
        ranked[0]["fair_play_rank"],
    )
    second_key = (
        -ranked[1]["head_to_head_goal_difference"],
        -ranked[1]["overall_goal_difference"],
        -ranked[1]["overall_goals_scored"],
        ranked[1]["fair_play_rank"],
    )
    if first_key == second_key:
        return {
            "status": "NEUTRAL_VENUE_DECIDER_REQUIRED",
            "ordered_team_ids": [],
            "decider": "RFEF_DESIGNATED_NEUTRAL_VENUE_MATCH",
        }
    return {
        "status": "ORDERED_BY_ARTICLE_17_TWO_CLUB_CRITERIA",
        "ordered_team_ids": [str(row["team_id"]) for row in ranked],
        "decider": None,
    }


def rank_segunda_multi_club_tie(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Apply the stated mini-table rule without inventing recursive behaviour."""
    if len(rows) < 3 or any(not isinstance(row, dict) for row in rows):
        return {"status": "INVALID_MULTI_CLUB_INPUT", "ordered_team_ids": []}
    ids = [str(row.get("team_id") or "") for row in rows]
    if not all(ids) or len(set(ids)) != len(ids):
        return {"status": "INVALID_TEAM_IDENTITY", "ordered_team_ids": []}
    if not all(_number(row.get("mini_table_points")) for row in rows):
        return {
            "status": "UNRESOLVED_MINI_TABLE_POINTS_MISSING",
            "ordered_team_ids": [],
        }
    grouped: dict[float, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(float(row["mini_table_points"]), []).append(row)
    if all(len(group) == 1 for group in grouped.values()):
        ordered = sorted(rows, key=lambda row: -float(row["mini_table_points"]))
        return {
            "status": "ORDERED_BY_UNIQUE_MINI_TABLE_POINTS",
            "ordered_team_ids": [str(row["team_id"]) for row in ordered],
        }
    tied_groups = [group for group in grouped.values() if len(group) > 1]
    if len(tied_groups) != 1 or len(tied_groups[0]) != 2:
        return {
            "status": "UNRESOLVED_ARTICLE_17_MULTI_CLUB_MINI_TABLE_TIE",
            "ordered_team_ids": [],
        }
    pair_result = rank_segunda_two_club_tie(tied_groups[0])
    if pair_result["status"] != "ORDERED_BY_ARTICLE_17_TWO_CLUB_CRITERIA":
        return {
            "status": pair_result["status"],
            "ordered_team_ids": [],
            "decider": pair_result.get("decider"),
        }
    tied_ids = set(pair_result["ordered_team_ids"])
    ordered_ids: list[str] = []
    for points in sorted(grouped, reverse=True):
        group = grouped[points]
        if len(group) == 2:
            ordered_ids.extend(pair_result["ordered_team_ids"])
        else:
            ordered_ids.append(str(group[0]["team_id"]))
    if not tied_ids.issubset(set(ordered_ids)):
        return {"status": "UNRESOLVED_ARTICLE_17_MULTI_CLUB_MINI_TABLE_TIE", "ordered_team_ids": []}
    return {
        "status": "ORDERED_BY_MINI_TABLE_THEN_TWO_CLUB_CRITERIA",
        "ordered_team_ids": ordered_ids,
    }



def rank_primera_two_club_tie(
    rows: list[dict[str, Any]],
    *,
    competition: str,
    season: str,
) -> dict[str, Any]:
    """Apply RFEF Circular 84 Article 10 to Primera División 2026/27 only.

    Article 10 has the same ordered criteria as Segunda Article 17. The explicit
    scope arguments prevent the Segunda evaluator from being silently reused for
    another competition or season.
    """
    if competition != "Primera División" or season != "2026/27":
        return {
            "status": "UNSUPPORTED_COMPETITION_OR_SEASON_SCOPE",
            "ordered_team_ids": [],
        }
    result = rank_segunda_two_club_tie(rows)
    if result["status"] == "ORDERED_BY_ARTICLE_17_TWO_CLUB_CRITERIA":
        result["status"] = "ORDERED_BY_ARTICLE_10_TWO_CLUB_CRITERIA"
    return result


def rank_primera_multi_club_tie(
    rows: list[dict[str, Any]],
    *,
    competition: str,
    season: str,
) -> dict[str, Any]:
    """Apply RFEF Circular 84 Article 10's multi-club clause to Primera 2026/27."""
    if competition != "Primera División" or season != "2026/27":
        return {
            "status": "UNSUPPORTED_COMPETITION_OR_SEASON_SCOPE",
            "ordered_team_ids": [],
        }
    result = rank_segunda_multi_club_tie(rows)
    if result["status"] == "UNRESOLVED_ARTICLE_17_MULTI_CLUB_MINI_TABLE_TIE":
        result["status"] = "UNRESOLVED_ARTICLE_10_MULTI_CLUB_MINI_TABLE_TIE"
    return result


def classify_primera_table_scope(
    competition: str, season: str, stage: str
) -> dict[str, Any]:
    """Keep the single-group Primera regular league scope explicit."""
    if competition != "Primera División" or season != "2026/27":
        return {"status": "UNKNOWN_COMPETITION_OR_SEASON_SCOPE", "table_scope": None}
    if stage != "regular_league":
        return {"status": "UNKNOWN_STAGE_NOT_INFERRED", "table_scope": None}
    return {
        "status": "VERIFIED_REGULAR_LEAGUE_SCOPE",
        "table_scope": "SINGLE_GROUP_20_CLUBS_38_MATCHDAYS_HOME_AND_AWAY",
        "promotion_playoff_positions": [],
    }


def apply_explicit_points_deduction_events(
    standings: list[dict[str, Any]],
    events: list[dict[str, Any]],
    *,
    competition: str,
    season: str,
) -> dict[str, Any]:
    """Apply only explicit, source-backed deduction events to supplied base points."""
    if not competition or not season:
        raise ValueError("exact competition and season are required")
    if not isinstance(standings, list) or not isinstance(events, list):
        raise ValueError("standings and events must be lists")
    base: dict[str, float] = {}
    for row in standings:
        if not isinstance(row, dict):
            raise ValueError("standings rows must be objects")
        team_id = str(row.get("team_id") or "")
        points = row.get("points_before_deductions")
        if not team_id or team_id in base or not _number(points):
            raise ValueError("standings require unique team IDs and numeric points_before_deductions")
        base[team_id] = float(points)
    deltas = {team_id: 0.0 for team_id in base}
    counts = {team_id: 0 for team_id in base}
    for event in events:
        if not isinstance(event, dict):
            raise ValueError("deduction events must be objects")
        if event.get("competition") != competition or event.get("season") != season:
            raise ValueError("deduction event competition/season scope mismatch")
        team_id = str(event.get("team_id") or "")
        delta = event.get("points_delta")
        if team_id not in base or not isinstance(delta, int) or isinstance(delta, bool) or delta >= 0:
            raise ValueError("deduction event requires a known team and negative integer points_delta")
        if not event.get("decision_ref") or not event.get("source_url"):
            raise ValueError("deduction event requires decision_ref and source_url")
        effective_at = str(event.get("effective_at") or "")
        try:
            parsed = datetime.fromisoformat(effective_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("deduction event effective_at must be ISO-8601") from exc
        if parsed.tzinfo is None:
            raise ValueError("deduction event effective_at must include a timezone")
        deltas[team_id] += delta
        counts[team_id] += 1
    output = []
    for row in standings:
        team_id = str(row["team_id"])
        output.append(
            {
                **row,
                "explicit_deduction_points_delta": int(deltas[team_id]),
                "deduction_events_applied": counts[team_id],
                "points_after_explicit_deductions": base[team_id] + deltas[team_id],
                "deduction_event_status": (
                    "EXPLICIT_EVENTS_APPLIED" if counts[team_id] else "NO_EXPLICIT_EVENT_IN_INPUT"
                ),
                "absence_of_event_is_not_proof_of_no_deduction": True,
            }
        )
    return {
        "competition": competition,
        "season": season,
        "rows": output,
        "policy": "EXPLICIT_SOURCE_BACKED_EVENTS_ONLY_NO_ARITHMETIC_INFERENCE",
    }


def classify_segunda_suspended_match(cause_resolved_within_24h: bool | None) -> dict[str, Any]:
    """Return Article 31 timing treatment; never choose or schedule a new date."""
    if cause_resolved_within_24h is True:
        status = "CONTINUATION_WITHIN_24H_WINDOW_IF_POSSIBLE"
    elif cause_resolved_within_24h is False:
        status = "NEW_DATE_REQUIRES_LALIGA_DECISION_AFTER_HEARING_CLUBS_AND_RFEF"
    else:
        status = "POSTPONEMENT_TIMING_UNRESOLVED"
    return {
        "status": status,
        "auto_schedule": False,
        "article": 31,
        "note": "Away team remains in or near the locality so play can resume within the following 24 hours if the cause ends.",
    }


def classify_segunda_table_scope(
    competition: str, season: str, stage: str
) -> dict[str, Any]:
    """Keep regular league and promotion play-off tables in separate scopes."""
    if competition != "Segunda División" or season != "2026/27":
        return {"status": "UNKNOWN_COMPETITION_OR_SEASON_SCOPE", "table_scope": None}
    if stage == "regular_league":
        return {
            "status": "VERIFIED_REGULAR_LEAGUE_SCOPE",
            "table_scope": "REGULAR_LEAGUE_CLASSIFICATION_42_MATCHDAYS_HOME_AND_AWAY",
            "promotion_playoff_positions": [3, 4, 5, 6],
        }
    if stage == "promotion_playoff":
        return {
            "status": "SEPARATE_PROMOTION_PLAYOFF_SCOPE",
            "table_scope": "PROMOTION_PLAYOFF_SEPARATE_SCOPE",
            "promotion_playoff_positions": [3, 4, 5, 6],
        }
    return {"status": "UNKNOWN_STAGE_NOT_INFERRED", "table_scope": None}


def rank_dfl_two_club_tie(
    rows: list[dict[str, Any]],
    *,
    both_direct_fixtures_played: bool,
    classification_stage: str = "ongoing_season",
) -> dict[str, Any]:
    """Apply the DFL §2(3) two-club tie sequence without inventing missing evidence.

    This evaluator is limited to two clubs in the 2026/27 Bundesliga or
    2. Bundesliga. Before both direct fixtures have been played, only overall
    goal difference and goals scored apply. Later criteria are used only when
    both direct fixtures are confirmed played. The neutral-venue decider is
    available only for final classification, never for a live table.
    """
    if not isinstance(both_direct_fixtures_played, bool):
        return {"status": "INVALID_HEAD_TO_HEAD_COMPLETION_FLAG", "ordered_team_ids": []}
    if classification_stage not in {"ongoing_season", "final_classification"}:
        return {"status": "UNKNOWN_CLASSIFICATION_STAGE", "ordered_team_ids": []}
    if len(rows) != 2 or any(not isinstance(row, dict) for row in rows):
        return {"status": "INVALID_TWO_CLUB_INPUT", "ordered_team_ids": []}
    ids = [str(row.get("team_id") or "") for row in rows]
    if not all(ids) or len(set(ids)) != 2:
        return {"status": "INVALID_TEAM_IDENTITY", "ordered_team_ids": []}

    live_fields = ("overall_goal_difference", "overall_goals_scored")
    if any(not all(_number(row.get(field)) for field in live_fields) for row in rows):
        return {
            "status": "UNRESOLVED_REQUIRED_TIE_BREAK_EVIDENCE_MISSING",
            "ordered_team_ids": [],
        }

    def key(row: dict[str, Any], fields: tuple[str, ...]) -> tuple[float, ...]:
        return tuple(float(row[field]) for field in fields)

    ranked = sorted(
        rows,
        key=lambda row: (
            -float(row["overall_goal_difference"]),
            -float(row["overall_goals_scored"]),
        ),
    )
    first_live = key(ranked[0], live_fields)
    second_live = key(ranked[1], live_fields)
    if first_live != second_live:
        return {
            "status": "ORDERED_BY_DFL_LIVE_CRITERIA",
            "ordered_team_ids": [str(row["team_id"]) for row in ranked],
            "criteria_applied": ["overall_goal_difference", "overall_goals_scored"],
        }

    if not both_direct_fixtures_played:
        return {
            "status": "SHARED_TABLE_POSITION_BOTH_DIRECT_FIXTURES_NOT_COMPLETED",
            "ordered_team_ids": [],
            "criteria_applied": ["overall_goal_difference", "overall_goals_scored"],
        }

    later_fields = (
        "head_to_head_goal_difference",
        "head_to_head_away_goals",
        "total_away_goals",
    )
    if any(not all(_number(row.get(field)) for field in later_fields) for row in rows):
        return {
            "status": "UNRESOLVED_REQUIRED_TIE_BREAK_EVIDENCE_MISSING",
            "ordered_team_ids": [],
            "criteria_applied": ["overall_goal_difference", "overall_goals_scored"],
        }

    full_fields = live_fields + later_fields
    ranked = sorted(
        rows,
        key=lambda row: tuple(-float(row[field]) for field in full_fields),
    )
    first_key = tuple(float(ranked[0][field]) for field in full_fields)
    second_key = tuple(float(ranked[1][field]) for field in full_fields)
    if first_key != second_key:
        return {
            "status": "ORDERED_BY_DFL_DIRECT_COMPARISON_CRITERIA",
            "ordered_team_ids": [str(row["team_id"]) for row in ranked],
            "criteria_applied": list(full_fields),
        }
    if classification_stage == "final_classification":
        return {
            "status": "NEUTRAL_VENUE_DECIDER_REQUIRED",
            "ordered_team_ids": [],
            "decider": "DFL_DESIGNATED_NEUTRAL_VENUE_MATCH",
            "criteria_applied": list(full_fields),
        }
    return {
        "status": "SHARED_TABLE_POSITION_ALL_IN_SEASON_CRITERIA_EXHAUSTED",
        "ordered_team_ids": [],
        "criteria_applied": list(full_fields),
    }
