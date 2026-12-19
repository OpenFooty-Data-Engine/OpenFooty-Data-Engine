"""Leakage-safe opponent-strength and strength-of-schedule features."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from openfooty.temporal_features import (
    COMPLETED_STATUSES,
    HISTORY_WINDOW,
    LATEST_FIVE_WEIGHT,
    PRECEDING_FIVE_WEIGHT,
    _normalise_history_row,
    _normalise_target,
    _team_match_view,
)


FEATURE_VERSION = "opponent-strength-asof-v2"
OPPONENT_RATING_WINDOW = 38
OPPONENT_RATING_MINIMUM = 10


def _natural_key(match: Mapping[str, Any]) -> tuple[str, ...]:
    return (
        str(match["competition_id"]),
        str(match["season_id"]),
        str(match["kickoff_utc_text"]),
        str(match["home_team_id"]),
        str(match["away_team_id"]),
    )


def _coverage_status(count: int, *, minimum: int, full: int) -> str:
    if count >= full:
        return "full"
    if count >= minimum:
        return "limited"
    return "insufficient"


def _provenance(rows: list[dict[str, Any]]) -> list[dict[str, str]]:
    return [
        {
            "match_id": row["match_id"],
            "season_id": row["season_id"],
            "kickoff_utc": row["kickoff_utc_text"],
            "source_id": row["source_id"],
            "source_record_id": row["source_record_id"],
            "record_hash": row["record_hash"],
            "source_url": row["source_url"],
            "retrieved_at_utc": row["retrieved_at_utc"],
            "availability_basis": row.get("availability_basis"),
            "availability_utc": row.get("availability_utc"),
        }
        for row in rows
    ]


def _opponent_rating(
    opponent_id: str,
    rated_match: dict[str, Any],
    all_matches: list[dict[str, Any]],
    active_season_ids: set[str],
    same_competition_only: bool,
    available_by: datetime,
) -> dict[str, Any]:
    excluded = Counter()
    eligible = []
    for match in all_matches:
        if match["out_of_scope"]:
            if opponent_id in (match["home_team_id"], match["away_team_id"]):
                excluded["out_of_scope_season"] += 1
            continue
        if opponent_id not in (match["home_team_id"], match["away_team_id"]):
            continue
        if same_competition_only and match["competition_id"] != rated_match["competition_id"]:
            excluded["other_competition"] += 1
            continue
        if match["kickoff_utc"] >= rated_match["kickoff_utc"]:
            excluded["not_prior"] += 1
            continue
        if match.get("availability_at", match["retrieved_at"]) >= available_by:
            excluded["retrieved_after_prediction_cutoff"] += 1
            continue
        if match["status"] not in COMPLETED_STATUSES:
            excluded["not_completed"] += 1
            continue
        if match["home_goals"] is None or match["away_goals"] is None:
            excluded["missing_score"] += 1
            continue
        eligible.append(match)

    eligible.sort(
        key=lambda row: (row["kickoff_utc"], row["match_id"]), reverse=True
    )
    selected = eligible[:OPPONENT_RATING_WINDOW]
    views = [_team_match_view(match, opponent_id) for match in selected]
    count = len(views)
    rated = count >= OPPONENT_RATING_MINIMUM
    if rated:
        points_per_game = sum(view["points"] for view in views) / count
        weighted_points_rate = round(points_per_game / 3, 6)
        ppg_x100 = round(100 * points_per_game / 3, 6)
    else:
        points_per_game = weighted_points_rate = ppg_x100 = None
    status = _coverage_status(
        count, minimum=OPPONENT_RATING_MINIMUM, full=OPPONENT_RATING_WINDOW
    )
    if status == "full":
        quality_flags: list[str] = []
    elif status == "limited":
        quality_flags = ["LIMITED_OPPONENT_RATING_WINDOW"]
    else:
        quality_flags = ["INCOMPLETE_OPPONENT_RATING_HISTORY"]
    return {
        "opponent_team_id": opponent_id,
        "as_of_kickoff_utc": rated_match["kickoff_utc_text"],
        "required_matches": OPPONENT_RATING_MINIMUM,
        "available_completed_matches": len(eligible),
        "used_match_count": count,
        "coverage_complete": rated,
        "coverage_status": status,
        "weighted_points_rate": weighted_points_rate,
        "points_per_game": points_per_game,
        "ppg_x100": ppg_x100,
        "rating_basis": "ppg38_x100",
        "rating_window": OPPONENT_RATING_WINDOW,
        "history_match_ids": [row["match_id"] for row in selected],
        "history_season_ids": sorted({row["season_id"] for row in selected}),
        "provenance": _provenance(selected),
        "excluded_history_counts": dict(sorted(excluded.items())),
        "quality_flags": quality_flags,
    }


def _team_schedule(
    team_id: str,
    target_role: str,
    target: dict[str, Any],
    all_matches: list[dict[str, Any]],
    active_season_ids: set[str],
    same_competition_only: bool,
    as_of_kickoff_utc: str | None = None,
    minimum_matches: int = HISTORY_WINDOW,
) -> dict[str, Any]:
    excluded = Counter()
    eligible = []
    cutoff_text = as_of_kickoff_utc or target["kickoff_utc_text"]
    cutoff = datetime.fromisoformat(cutoff_text.replace("Z", "+00:00"))
    for match in all_matches:
        if match["out_of_scope"]:
            if team_id in (match["home_team_id"], match["away_team_id"]):
                excluded["out_of_scope_season"] += 1
            continue
        if team_id not in (match["home_team_id"], match["away_team_id"]):
            continue
        if same_competition_only and match["competition_id"] != target["competition_id"]:
            excluded["other_competition"] += 1
            continue
        if match["kickoff_utc"] >= cutoff:
            excluded["not_prior"] += 1
            continue
        if match.get("availability_at", match["retrieved_at"]) >= cutoff:
            excluded["retrieved_after_target"] += 1
            continue
        if match["status"] not in COMPLETED_STATUSES:
            excluded["not_completed"] += 1
            continue
        if match["home_goals"] is None or match["away_goals"] is None:
            excluded["missing_score"] += 1
            continue
        eligible.append(match)

    eligible.sort(
        key=lambda row: (row["kickoff_utc"], row["match_id"]), reverse=True
    )
    selected = eligible[:HISTORY_WINDOW]
    opponent_rows = []
    for match in selected:
        opponent_id = (
            match["away_team_id"] if match["home_team_id"] == team_id
            else match["home_team_id"]
        )
        opponent_rows.append({
            "team_match_id": match["match_id"],
            "team_match_kickoff_utc": match["kickoff_utc_text"],
            "opponent_team_id": opponent_id,
            "opponent_strength": _opponent_rating(
                opponent_id,
                match,
                all_matches,
                active_season_ids,
                same_competition_only,
                cutoff,
            ),
        })

    complete_team_window = len(selected) >= HISTORY_WINDOW
    rated_opponent_count = sum(
        1 for row in opponent_rows
        if row["opponent_strength"]["coverage_status"] in {"full", "limited"}
    )
    fully_rated_opponent_count = sum(
        1 for row in opponent_rows
        if row["opponent_strength"]["coverage_complete"]
    )
    complete_opponent_ratings = (
        complete_team_window
        and len(opponent_rows) >= HISTORY_WINDOW
        and fully_rated_opponent_count >= HISTORY_WINDOW
    )
    weighted_strength = None
    if complete_opponent_ratings:
        # selected is newest-first: first five are the latest five.
        latest_five = sum(
            row["opponent_strength"]["weighted_points_rate"]
            for row in opponent_rows[:5]
        ) / 5
        preceding_five = sum(
            row["opponent_strength"]["weighted_points_rate"]
            for row in opponent_rows[5:10]
        ) / 5
        weighted_strength = round(
            LATEST_FIVE_WEIGHT * latest_five
            + PRECEDING_FIVE_WEIGHT * preceding_five,
            6,
        )

    flags = []
    if not complete_team_window:
        flags.append("INCOMPLETE_TEAM_LAST_10_HISTORY")
    if complete_team_window and not complete_opponent_ratings:
        flags.append("INCOMPLETE_OPPONENT_STRENGTH_COVERAGE")
    if excluded["out_of_scope_season"]:
        flags.append("OLDER_SEASON_ROWS_EXCLUDED")
    if excluded["other_competition"]:
        flags.append("CROSS_COMPETITION_ROWS_EXCLUDED")
    if excluded["not_prior"]:
        flags.append("SAME_KICKOFF_OR_FUTURE_ROWS_EXCLUDED")
    if excluded["retrieved_after_target"]:
        flags.append("SOURCE_RECORD_RETRIEVED_AFTER_TARGET_KICKOFF_EXCLUDED")

    return {
        "team_id": team_id,
        "target_role": target_role,
        "required_matches": minimum_matches,
        "available_completed_matches": len(eligible),
        "used_match_count": len(selected),
        "coverage_status": _coverage_status(
            len(selected), minimum=minimum_matches, full=HISTORY_WINDOW
        ),
        "team_history_complete": complete_team_window,
        "opponent_ratings_complete": complete_opponent_ratings,
        "opponent_coverage_status": _coverage_status(
            rated_opponent_count, minimum=minimum_matches, full=HISTORY_WINDOW
        ),
        "rated_opponent_count": rated_opponent_count,
        "fully_rated_opponent_count": fully_rated_opponent_count,
        "opponent_rating_coverage": {
            "rated": rated_opponent_count,
            "required": minimum_matches,
            "full": HISTORY_WINDOW,
        },
        "weighted_strength_of_schedule": weighted_strength,
        "latest_five_weight": LATEST_FIVE_WEIGHT,
        "preceding_five_weight": PRECEDING_FIVE_WEIGHT,
        "history_match_ids": [row["match_id"] for row in selected],
        "history_season_ids": sorted({row["season_id"] for row in selected}),
        "opponents": opponent_rows,
        "provenance": _provenance(selected),
        "excluded_history_counts": dict(sorted(excluded.items())),
        "quality_flags": sorted(set(flags)),
    }


def build_strength_of_schedule_features(
    history_matches: list[dict[str, Any]],
    target_fixtures: list[dict[str, Any]],
    *,
    current_season_id: str,
    previous_season_id: str,
    same_competition_only: bool = True,
    as_of_kickoff_utc: str | None = None,
    minimum_matches: int = HISTORY_WINDOW,
) -> list[dict[str, Any]]:
    """Rate each historical opponent using only that opponent's prior-ten form.

    Opponent form is calculated as of the kickoff of the historical fixture
    being rated. This prevents the opponent's later results from leaking
    backwards into the historical schedule-strength assessment.

    ``minimum_matches`` is the effective minimum for an opponent rating. The
    default of ten preserves the original full-window behaviour; a lower value
    (six to nine) produces an explicitly ``limited`` rating instead of a null.
    """
    if (
        isinstance(minimum_matches, bool)
        or not isinstance(minimum_matches, int)
        or not 6 <= minimum_matches <= HISTORY_WINDOW
    ):
        raise ValueError("minimum_matches must be an integer between 6 and 10")
    current_season_id = str(current_season_id).strip()
    previous_season_id = str(previous_season_id).strip()
    if not current_season_id or not previous_season_id:
        raise ValueError("Current and previous season IDs must be explicit")
    if current_season_id == previous_season_id:
        raise ValueError("Current and previous season IDs must be different")
    active_season_ids = {current_season_id, previous_season_id}

    matches = [
        _normalise_history_row(row, active_season_ids) for row in history_matches
    ]
    seen_source_ids: set[tuple[str, str]] = set()
    seen_natural_keys: set[tuple[str, ...]] = set()
    for match in matches:
        source_key = (match["source_id"], match["match_id"])
        if source_key in seen_source_ids:
            raise ValueError(f"Duplicate source match ID: {source_key}")
        seen_source_ids.add(source_key)
        if not match["out_of_scope"]:
            natural_key = _natural_key(match)
            if natural_key in seen_natural_keys:
                raise ValueError(f"Duplicate natural match key: {natural_key}")
            seen_natural_keys.add(natural_key)

    results = []
    seen_targets: set[str] = set()
    for raw_target in target_fixtures:
        target = _normalise_target(raw_target, current_season_id)
        as_of = as_of_kickoff_utc or target["kickoff_utc_text"]
        as_of_dt = datetime.fromisoformat(as_of.replace("Z", "+00:00"))
        if as_of_dt > target["kickoff_utc"]:
            raise ValueError("as_of_kickoff_utc must not be after the target kickoff")
        if target["fixture_id"] in seen_targets:
            raise ValueError(f"Duplicate target fixture ID: {target['fixture_id']}")
        seen_targets.add(target["fixture_id"])
        if _natural_key(target) in seen_natural_keys:
            raise ValueError(
                f"Target fixture {target['fixture_id']!r} is also present in history"
            )

        results.append({
            "feature_version": FEATURE_VERSION,
            "target_fixture": {
                "fixture_id": target["fixture_id"],
                "competition_id": target["competition_id"],
                "season_id": target["season_id"],
                "kickoff_utc": target["kickoff_utc_text"],
                "source_id": target["source_id"],
                "source_record_id": target["source_record_id"],
                "record_hash": target["record_hash"],
                "source_url": target["source_url"],
                "retrieved_at_utc": target["retrieved_at_utc"],
            },
            "history_policy": {
                "current_season_id": current_season_id,
                "previous_season_id": previous_season_id,
                "active_season_ids": [current_season_id, previous_season_id],
                "target_fixtures_current_season_only": True,
                "opponent_strength_as_of_historical_match_kickoff": True,
                "strict_kickoff_and_retrieval_time_boundaries": True,
                "same_competition_only": same_competition_only,
                "history_window": HISTORY_WINDOW,
                "minimum_matches": minimum_matches,
                "opponent_rating_window": OPPONENT_RATING_WINDOW,
                "opponent_rating_minimum_matches": OPPONENT_RATING_MINIMUM,
                "opponent_rating_basis": "ppg38_x100",
                "latest_five_weight": LATEST_FIVE_WEIGHT,
                "preceding_five_weight": PRECEDING_FIVE_WEIGHT,
                "older_season_fallback": False,
                "missing_data_policy": "preserve incomplete coverage; no imputation",
            },
            "as_of_kickoff_utc": as_of,
            "home_team": _team_schedule(
                target["home_team_id"], "home", target, matches,
                active_season_ids, same_competition_only, as_of, minimum_matches,
            ),
            "away_team": _team_schedule(
                target["away_team_id"], "away", target, matches,
                active_season_ids, same_competition_only, as_of, minimum_matches,
            ),
        })
    return results
