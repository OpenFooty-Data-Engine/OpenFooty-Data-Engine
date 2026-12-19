"""Leakage-safe pre-match team features over the current + previous season only."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any


FEATURE_VERSION = "pre-match-team-features-v1"
HISTORY_WINDOW = 10
LIMITED_HISTORY_MIN = 6
VENUE_FULL_WINDOW = 5
VENUE_MINIMUM_WINDOW = 1
LATEST_FIVE_WEIGHT = 0.60
PRECEDING_FIVE_WEIGHT = 0.40
COMPLETED_STATUSES = frozenset({
    "played", "completed", "final", "finished", "ft", "aet", "pen",
    "full time", "match finished",
})


def _text(row: Mapping[str, Any], field: str, record_id: str) -> str:
    value = row.get(field)
    if value is None or not str(value).strip():
        raise ValueError(f"Record {record_id!r} is missing required {field}")
    return str(value).strip()


def _parse_utc(value: object, *, record_id: str, field: str = "kickoff_utc") -> datetime:
    raw = str(value or "").strip()
    if not raw:
        raise ValueError(f"Record {record_id!r} is missing {field}")
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError(f"Record {record_id!r} has invalid {field}: {raw!r}") from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"Record {record_id!r} has timezone-naive {field}: {raw!r}")
    return parsed.astimezone(timezone.utc)


def _score(value: object, *, record_id: str, field: str) -> int | None:
    if value is None or str(value).strip() == "":
        return None
    if isinstance(value, bool):
        raise ValueError(f"Record {record_id!r} has invalid {field}: {value!r}")
    raw = str(value).strip()
    if not raw.isdigit():
        raise ValueError(f"Record {record_id!r} has invalid {field}: {value!r}")
    return int(raw)


def _match_id(row: Mapping[str, Any], *, kind: str) -> str:
    primary = str(row.get("match_id") or "").strip()
    fixture = str(row.get("fixture_id") or "").strip()
    if primary and fixture and primary != fixture:
        raise ValueError(f"{kind} has conflicting match_id and fixture_id")
    value = primary or fixture
    if not value:
        raise ValueError(f"{kind} is missing match_id/fixture_id")
    return value


def _normalise_history_row(
    row: Mapping[str, Any], active_season_ids: set[str]
) -> dict[str, Any]:
    match_id = _match_id(row, kind="history match")
    source_id = _text(row, "source_id", match_id)
    source_record_id = str(row.get("source_record_id") or match_id).strip()
    season_id = _text(row, "season_id", match_id)
    competition_id = _text(row, "competition_id", match_id)
    home_team_id = _text(row, "home_team_id", match_id)
    away_team_id = _text(row, "away_team_id", match_id)
    if home_team_id == away_team_id:
        raise ValueError(f"History match {match_id!r} has identical teams")
    base = {
        "match_id": match_id,
        "source_id": source_id,
        "source_record_id": source_record_id,
        "season_id": season_id,
        "competition_id": competition_id,
        "home_team_id": home_team_id,
        "away_team_id": away_team_id,
    }
    # Older-season rows are counted and excluded without requiring their
    # timestamps or model provenance to be valid for active feature use.
    if season_id not in active_season_ids:
        return {**base, "out_of_scope": True}

    record_hash = _text(row, "record_hash", match_id)
    source_url = _text(row, "source_url", match_id)
    retrieved_at = _parse_utc(
        row.get("retrieved_at_utc"), record_id=match_id, field="retrieved_at_utc"
    )
    availability_basis = str(
        row.get("availability_basis") or "observed_retrieval"
    ).strip()
    if availability_basis not in {"observed_retrieval", "reconstructed_kickoff_plus_lag"}:
        raise ValueError(
            f"Record {match_id!r} has unsupported availability_basis: {availability_basis!r}"
        )
    availability_at = _parse_utc(
        row.get("availability_utc") or row.get("retrieved_at_utc"),
        record_id=match_id,
        field="availability_utc",
    )
    if availability_basis == "reconstructed_kickoff_plus_lag":
        required = (
            "availability_policy_version",
            "availability_source",
            "reconstructed_at_utc",
            "original_retrieved_at_utc",
            "applied_lag_hours",
        )
        missing = [field for field in required if row.get(field) in (None, "")]
        if missing:
            raise ValueError(
                f"Record {match_id!r} reconstructed availability is missing {missing}"
            )
    kickoff = _parse_utc(row.get("kickoff_utc"), record_id=match_id)
    status = str(row.get("status") or row.get("result_status") or "").strip().casefold()
    home_goals = _score(
        row.get("home_goals", row.get("home_score")),
        record_id=match_id,
        field="home_goals/home_score",
    )
    away_goals = _score(
        row.get("away_goals", row.get("away_score")),
        record_id=match_id,
        field="away_goals/away_score",
    )
    return {
        **base,
        "out_of_scope": False,
        "record_hash": record_hash,
        "source_url": source_url,
        "retrieved_at_utc": retrieved_at.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "retrieved_at": retrieved_at,
        "availability_basis": availability_basis,
        "availability_utc": availability_at.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "availability_at": availability_at,
        "availability_policy_version": row.get("availability_policy_version"),
        "availability_source": row.get("availability_source"),
        "reconstructed_at_utc": row.get("reconstructed_at_utc"),
        "original_retrieved_at_utc": row.get("original_retrieved_at_utc"),
        "applied_lag_hours": row.get("applied_lag_hours"),
        "kickoff_utc": kickoff,
        "kickoff_utc_text": kickoff.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "status": status,
        "home_goals": home_goals,
        "away_goals": away_goals,
    }


def _normalise_target(row: Mapping[str, Any], current_season_id: str) -> dict[str, Any]:
    fixture_id = _match_id(row, kind="target fixture")
    season_id = _text(row, "season_id", fixture_id)
    if season_id != current_season_id:
        raise ValueError(
            f"Target fixture {fixture_id!r} is outside current season {current_season_id!r}"
        )
    competition_id = _text(row, "competition_id", fixture_id)
    home_team_id = _text(row, "home_team_id", fixture_id)
    away_team_id = _text(row, "away_team_id", fixture_id)
    if home_team_id == away_team_id:
        raise ValueError(f"Target fixture {fixture_id!r} has identical teams")
    kickoff = _parse_utc(row.get("kickoff_utc"), record_id=fixture_id)
    retrieved_at = _parse_utc(
        row.get("retrieved_at_utc"), record_id=fixture_id, field="retrieved_at_utc"
    )
    if retrieved_at >= kickoff:
        raise ValueError(
            f"Target fixture {fixture_id!r} was not retrieved before its kickoff"
        )
    source_id = _text(row, "source_id", fixture_id)
    source_record_id = _text(row, "source_record_id", fixture_id)
    record_hash = _text(row, "record_hash", fixture_id)
    source_url = _text(row, "source_url", fixture_id)
    return {
        "fixture_id": fixture_id,
        "season_id": season_id,
        "competition_id": competition_id,
        "home_team_id": home_team_id,
        "away_team_id": away_team_id,
        "kickoff_utc": kickoff,
        "kickoff_utc_text": kickoff.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "source_id": source_id,
        "source_record_id": source_record_id,
        "record_hash": record_hash,
        "source_url": source_url,
        "retrieved_at_utc": retrieved_at.isoformat(timespec="seconds").replace("+00:00", "Z"),
    }


def _team_match_view(match: dict[str, Any], team_id: str) -> dict[str, Any]:
    if match["home_team_id"] == team_id:
        scored, conceded, venue = match["home_goals"], match["away_goals"], "home"
    elif match["away_team_id"] == team_id:
        scored, conceded, venue = match["away_goals"], match["home_goals"], "away"
    else:
        raise ValueError(f"Team {team_id!r} did not participate in match {match['match_id']!r}")
    if scored > conceded:
        outcome, points = "W", 3
    elif scored < conceded:
        outcome, points = "L", 0
    else:
        outcome, points = "D", 1
    return {
        "match_id": match["match_id"],
        "season_id": match["season_id"],
        "competition_id": match["competition_id"],
        "kickoff_utc": match["kickoff_utc_text"],
        "venue": venue,
        "outcome": outcome,
        "points": points,
        "goals_for": scored,
        "goals_against": conceded,
        "source_id": match["source_id"],
        "source_record_id": match["source_record_id"],
        "record_hash": match["record_hash"],
        "source_url": match["source_url"],
        "retrieved_at_utc": match["retrieved_at_utc"],
        "availability_basis": match.get("availability_basis"),
        "availability_utc": match.get("availability_utc"),
        "availability_policy_version": match.get("availability_policy_version"),
        "reconstructed_at_utc": match.get("reconstructed_at_utc"),
        "original_retrieved_at_utc": match.get("original_retrieved_at_utc"),
        "applied_lag_hours": match.get("applied_lag_hours"),
    }


def _component(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not rows:
        return None
    chronological = list(reversed(rows))
    points = sum(row["points"] for row in rows)
    goals_for = sum(row["goals_for"] for row in rows)
    goals_against = sum(row["goals_against"] for row in rows)
    count = len(rows)
    return {
        "match_count": count,
        "form": "".join(row["outcome"] for row in chronological),
        "points": points,
        "points_rate": round(points / (3 * count), 6),
        "goals_for": goals_for,
        "goals_against": goals_against,
        "goals_for_per_match": round(goals_for / count, 6),
        "goals_against_per_match": round(goals_against / count, 6),
        "goal_difference_per_match": round((goals_for - goals_against) / count, 6),
    }


def _weighted_core(
    latest: dict[str, Any], previous: dict[str, Any]
) -> dict[str, Any]:
    return {
        "latest_five_weight": LATEST_FIVE_WEIGHT,
        "preceding_five_weight": PRECEDING_FIVE_WEIGHT,
        "weighted_points_rate": round(
            LATEST_FIVE_WEIGHT * latest["points_rate"]
            + PRECEDING_FIVE_WEIGHT * previous["points_rate"],
            6,
        ),
        "weighted_goals_for_per_match": round(
            LATEST_FIVE_WEIGHT * latest["goals_for_per_match"]
            + PRECEDING_FIVE_WEIGHT * previous["goals_for_per_match"],
            6,
        ),
        "weighted_goals_against_per_match": round(
            LATEST_FIVE_WEIGHT * latest["goals_against_per_match"]
            + PRECEDING_FIVE_WEIGHT * previous["goals_against_per_match"],
            6,
        ),
        "weighted_goal_difference_per_match": round(
            LATEST_FIVE_WEIGHT * latest["goal_difference_per_match"]
            + PRECEDING_FIVE_WEIGHT * previous["goal_difference_per_match"],
            6,
        ),
    }


def _weighted_features(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    if len(rows) != HISTORY_WINDOW:
        return None
    latest = _component(rows[:5])
    previous = _component(rows[5:10])
    assert latest is not None and previous is not None
    return _weighted_core(latest, previous)


def _weighted_features_limited(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Weighted features for a 6-9 match window.

    The 60/40 split still applies to the latest-five and preceding group
    because both sides of the split are per-match rates. The shorter preceding
    group is never padded, and the caller must treat the result as limited.
    """
    if not LIMITED_HISTORY_MIN <= len(rows) < HISTORY_WINDOW:
        return None
    latest = _component(rows[:5])
    previous = _component(rows[5:10])
    if latest is None or previous is None:
        return None
    result = _weighted_core(latest, previous)
    result.update(
        {
            "matches_used": len(rows),
            "latest_five_count": len(rows[:5]),
            "previous_count": len(rows[5:10]),
            "coverage_status": "limited",
            "padded_missing_matches": False,
        }
    )
    return result


def _coverage_status(count: int, *, minimum: int, full: int) -> str:
    if count >= full:
        return "full"
    if count >= minimum:
        return "limited"
    return "insufficient"


def _build_team_block(
    team_id: str,
    target_role: str,
    target: dict[str, Any],
    history: list[dict[str, Any]],
    excluded: Counter,
) -> dict[str, Any]:
    team_rows = [
        _team_match_view(match, team_id)
        for match in history
        if team_id in (match["home_team_id"], match["away_team_id"])
    ]
    team_rows.sort(key=lambda row: (row["kickoff_utc"], row["match_id"]), reverse=True)
    latest_ten = team_rows[:HISTORY_WINDOW]
    venue_rows = [row for row in team_rows if row["venue"] == target_role]
    latest_venue_ten = venue_rows[:HISTORY_WINDOW]
    full_window = len(latest_ten) == HISTORY_WINDOW
    full_venue_window = len(latest_venue_ten) == HISTORY_WINDOW
    coverage_status = _coverage_status(
        len(team_rows), minimum=LIMITED_HISTORY_MIN, full=HISTORY_WINDOW
    )
    venue_coverage_status = _coverage_status(
        len(venue_rows), minimum=VENUE_MINIMUM_WINDOW, full=VENUE_FULL_WINDOW
    )
    latest_five = _component(latest_ten[:5])
    preceding_five = _component(latest_ten[5:10]) if full_window else None
    venue_latest_five = _component(latest_venue_ten[:5])
    venue_preceding_five = (
        _component(latest_venue_ten[5:10]) if full_venue_window else None
    )
    quality_flags = []
    if not full_window:
        quality_flags.append("INCOMPLETE_LAST_10_HISTORY")
    if not full_venue_window:
        quality_flags.append("INCOMPLETE_LAST_10_VENUE_HISTORY")
    if excluded["out_of_scope_season"]:
        quality_flags.append("OLDER_SEASON_ROWS_EXCLUDED")
    if excluded["other_competition"]:
        quality_flags.append("CROSS_COMPETITION_ROWS_EXCLUDED")
    if excluded["not_prior"]:
        quality_flags.append("SAME_KICKOFF_OR_FUTURE_ROWS_EXCLUDED")
    if excluded["retrieved_after_target"]:
        quality_flags.append("SOURCE_RECORD_RETRIEVED_AFTER_TARGET_KICKOFF_EXCLUDED")
    if excluded["not_completed"]:
        quality_flags.append("NON_COMPLETED_ROWS_EXCLUDED")
    if excluded["missing_score"]:
        quality_flags.append("COMPLETED_ROWS_WITHOUT_SCORE_EXCLUDED")

    def provenance(rows: list[dict[str, Any]]) -> list[dict[str, str]]:
        return [
            {
                "match_id": row["match_id"],
                "season_id": row["season_id"],
                "kickoff_utc": row["kickoff_utc"],
                "source_id": row["source_id"],
                "source_record_id": row["source_record_id"],
                "record_hash": row["record_hash"],
                "source_url": row["source_url"],
                "retrieved_at_utc": row["retrieved_at_utc"],
                "availability_basis": row.get("availability_basis"),
                "availability_utc": row.get("availability_utc"),
                "availability_policy_version": row.get("availability_policy_version"),
                "reconstructed_at_utc": row.get("reconstructed_at_utc"),
                "original_retrieved_at_utc": row.get("original_retrieved_at_utc"),
                "applied_lag_hours": row.get("applied_lag_hours"),
            }
            for row in rows
        ]

    return {
        "team_id": team_id,
        "target_role": target_role,
        "history": {
            "required_matches": HISTORY_WINDOW,
            "minimum_matches": LIMITED_HISTORY_MIN,
            "available_completed_matches": len(team_rows),
            "used_match_count": len(latest_ten),
            "coverage_complete": full_window,
            "coverage_status": coverage_status,
            "form_last_10": preceding_five["form"] + latest_five["form"]
            if full_window and latest_five and preceding_five
            else "".join(row["outcome"] for row in reversed(latest_ten)),
            "latest_five": latest_five,
            "preceding_five": preceding_five,
            "weighted_features": _weighted_features(latest_ten),
            "limited_weighted_features": _weighted_features_limited(latest_ten),
            "latest_history_kickoff_utc": latest_ten[0]["kickoff_utc"] if latest_ten else None,
            "history_match_ids": [row["match_id"] for row in latest_ten],
            "history_season_ids": sorted({row["season_id"] for row in latest_ten}),
            "provenance": provenance(latest_ten),
        },
        "venue_history": {
            "venue": target_role,
            "required_matches": HISTORY_WINDOW,
            "minimum_matches": VENUE_MINIMUM_WINDOW,
            "full_matches": VENUE_FULL_WINDOW,
            "available_completed_matches": len(venue_rows),
            "used_match_count": len(latest_venue_ten),
            "coverage_complete": full_venue_window,
            "coverage_status": venue_coverage_status,
            "latest_five": venue_latest_five,
            "preceding_five": venue_preceding_five,
            "weighted_features": _weighted_features(latest_venue_ten),
            "history_match_ids": [row["match_id"] for row in latest_venue_ten],
            "provenance": provenance(latest_venue_ten),
        },
        "excluded_history_counts": dict(sorted(excluded.items())),
        "quality_flags": sorted(set(quality_flags)),
    }


def build_pre_match_team_features(
    history_matches: list[dict[str, Any]],
    target_fixtures: list[dict[str, Any]],
    *,
    current_season_id: str,
    previous_season_id: str,
    same_competition_only: bool = True,
) -> list[dict[str, Any]]:
    """Build results-based team features using only matches strictly before kickoff.

    The function deliberately requires explicit current and previous season IDs.
    It never guesses season IDs from calendar years and never falls back to older
    seasons when the ten-match history is incomplete.
    """
    current_season_id = str(current_season_id).strip()
    previous_season_id = str(previous_season_id).strip()
    if not current_season_id or not previous_season_id:
        raise ValueError("Current and previous season IDs must be explicit")
    if current_season_id == previous_season_id:
        raise ValueError("Current and previous season IDs must be different")

    active_season_ids = {current_season_id, previous_season_id}
    normalized_matches = [
        _normalise_history_row(row, active_season_ids) for row in history_matches
    ]
    seen_ids: set[tuple[str, str]] = set()
    seen_natural: set[tuple[str, ...]] = set()
    for match in normalized_matches:
        source_key = (match["source_id"], match["match_id"])
        if source_key in seen_ids:
            raise ValueError(f"Duplicate source match ID: {source_key}")
        seen_ids.add(source_key)
        # Scheduled/future fixture rows can coexist in a source archive with
        # completed history. Only completed, scored records belong to the
        # historical identity set used to detect a target/history collision.
        if (
            not match["out_of_scope"]
            and match["status"] in COMPLETED_STATUSES
            and match["home_goals"] is not None
            and match["away_goals"] is not None
        ):
            natural_key = (
                match["competition_id"], match["season_id"], match["kickoff_utc_text"],
                match["home_team_id"], match["away_team_id"],
            )
            if natural_key in seen_natural:
                raise ValueError(f"Duplicate natural match key: {natural_key}")
            seen_natural.add(natural_key)

    output = []
    seen_targets: set[str] = set()
    for raw_target in target_fixtures:
        target = _normalise_target(raw_target, current_season_id)
        if target["fixture_id"] in seen_targets:
            raise ValueError(f"Duplicate target fixture ID: {target['fixture_id']}")
        seen_targets.add(target["fixture_id"])
        target_natural_key = (
            target["competition_id"], target["season_id"], target["kickoff_utc_text"],
            target["home_team_id"], target["away_team_id"],
        )
        if target_natural_key in seen_natural:
            raise ValueError(
                f"Target fixture {target['fixture_id']!r} is also present in history"
            )

        team_blocks = {}
        for team_id, role in (
            (target["home_team_id"], "home"),
            (target["away_team_id"], "away"),
        ):
            excluded = Counter()
            selected = []
            for match in normalized_matches:
                if team_id not in (match["home_team_id"], match["away_team_id"]):
                    continue
                if match["out_of_scope"]:
                    excluded["out_of_scope_season"] += 1
                    continue
                if same_competition_only and match["competition_id"] != target["competition_id"]:
                    excluded["other_competition"] += 1
                    continue
                if match["kickoff_utc"] >= target["kickoff_utc"]:
                    excluded["not_prior"] += 1
                    continue
                if match["availability_at"] >= target["kickoff_utc"]:
                    excluded["retrieved_after_target"] += 1
                    continue
                if match["status"] not in COMPLETED_STATUSES:
                    excluded["not_completed"] += 1
                    continue
                if match["home_goals"] is None or match["away_goals"] is None:
                    excluded["missing_score"] += 1
                    continue
                selected.append(match)
            selected.sort(
                key=lambda row: (row["kickoff_utc"], row["match_id"]), reverse=True
            )
            team_blocks[role] = _build_team_block(
                team_id, role, target, selected, excluded
            )

        output.append({
            "feature_version": FEATURE_VERSION,
            "target_fixture": {
                "fixture_id": target["fixture_id"],
                "competition_id": target["competition_id"],
                "season_id": target["season_id"],
                "kickoff_utc": target["kickoff_utc_text"],
                "home_team_id": target["home_team_id"],
                "away_team_id": target["away_team_id"],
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
                "strictly_before_target_kickoff": True,
                "same_competition_only": same_competition_only,
                "history_window": HISTORY_WINDOW,
                "latest_five_weight": LATEST_FIVE_WEIGHT,
                "preceding_five_weight": PRECEDING_FIVE_WEIGHT,
                "older_season_fallback": False,
                "missing_data_policy": "preserve incomplete coverage; no imputation",
            },
            "as_of_kickoff_utc": target["kickoff_utc_text"],
            "home_team": team_blocks["home"],
            "away_team": team_blocks["away"],
        })
    return output
