from __future__ import annotations

from datetime import date, timedelta

import pytest

from openfooty.strength_of_schedule import build_strength_of_schedule_features


def _match(
    match_id,
    kickoff,
    home,
    away,
    home_goals,
    away_goals,
    *,
    season="2026-27",
    competition="premier-league",
    status="played",
    retrieved_at="2026-10-31T12:00:00Z",
    source_id="test-source",
):
    return {
        "match_id": str(match_id),
        "source_id": source_id,
        "source_record_id": str(match_id),
        "record_hash": f"sha256-{match_id}",
        "source_url": "https://example.test/matches.json",
        "retrieved_at_utc": retrieved_at,
        "season_id": season,
        "competition_id": competition,
        "home_team_id": home,
        "away_team_id": away,
        "kickoff_utc": kickoff,
        "status": status,
        "home_goals": "" if home_goals is None else str(home_goals),
        "away_goals": "" if away_goals is None else str(away_goals),
    }


def _target():
    return {
        "fixture_id": "target-1",
        "competition_id": "premier-league",
        "season_id": "2026-27",
        "home_team_id": "A",
        "away_team_id": "B",
        "kickoff_utc": "2026-11-25T18:00:00Z",
        "source_id": "espn",
        "source_record_id": "target-1",
        "record_hash": "sha256-target",
        "source_url": "https://example.test/target.json",
        "retrieved_at_utc": "2026-11-25T12:00:00Z",
    }


def _history():
    rows = []
    for i in range(10):
        day = date(2026, 11, 1) + timedelta(days=i)
        opponent = f"O{i}"
        rows.append(_match(
            f"a-match-{i}",
            f"{day.isoformat()}T15:00:00Z",
            "A",
            opponent,
            1 + (i % 2),
            0,
            retrieved_at="2026-11-24T12:00:00Z",
        ))
        # Ten matches available to this opponent before its match against A:
        # oldest five losses, latest five wins => 60% weighted points rate.
        for j in range(10):
            prior_day = date(2026, 10, 1) + timedelta(days=j)
            won = j >= 5
            rows.append(_match(
                f"{opponent}-prior-{j}",
                f"{prior_day.isoformat()}T12:00:00Z",
                opponent,
                f"{opponent}-rival-{j}",
                2 if won else 0,
                0 if won else 1,
            ))
    return rows


def test_opponent_strength_is_as_of_each_historical_match_and_uses_points_per_game_over_38():
    result = build_strength_of_schedule_features(
        _history(), [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]

    home = result["home_team"]
    assert home["team_history_complete"] is True
    assert home["opponent_ratings_complete"] is True
    assert home["weighted_strength_of_schedule"] == 0.5
    assert len(home["opponents"]) == 10
    assert home["opponents"][0]["opponent_team_id"] == "O9"
    rating = home["opponents"][0]["opponent_strength"]
    assert rating["coverage_complete"] is True
    assert rating["coverage_status"] == "limited"
    assert rating["weighted_points_rate"] == 0.5
    assert rating["points_per_game"] == 1.5
    assert rating["ppg_x100"] == 50.0
    assert rating["rating_basis"] == "ppg38_x100"
    assert rating["rating_window"] == 38
    assert len(rating["history_match_ids"]) == 10
    assert all(p["retrieved_at_utc"] for p in rating["provenance"])
    assert result["history_policy"]["opponent_strength_as_of_historical_match_kickoff"] is True


def test_same_time_future_and_post_cutoff_retrieval_opponent_rows_are_excluded():
    rows = _history()
    rated_kickoff = "2026-11-01T15:00:00Z"
    rows.extend([
        _match("o0-same-time", rated_kickoff, "O0", "same-time-rival", 9, 0),
        _match("o0-future", "2026-11-01T16:00:00Z", "O0", "future-rival", 9, 0),
        _match(
            "o0-retrieved-late", "2026-10-30T12:00:00Z", "O0", "late-rival", 9, 0,
            retrieved_at="2026-11-26T00:00:00Z",
        ),
    ])
    result = build_strength_of_schedule_features(
        rows, [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    o0 = next(x for x in result["home_team"]["opponents"] if x["opponent_team_id"] == "O0")
    rating = o0["opponent_strength"]
    assert "a-match-0" not in rating["history_match_ids"]
    assert "o0-same-time" not in rating["history_match_ids"]
    assert "o0-future" not in rating["history_match_ids"]
    assert "o0-retrieved-late" not in rating["history_match_ids"]
    assert rating["excluded_history_counts"]["not_prior"] == 3
    assert rating["excluded_history_counts"]["retrieved_after_prediction_cutoff"] == 1


def test_one_incomplete_opponent_rating_makes_aggregate_schedule_strength_null():
    rows = _history()
    rows = [
        row for row in rows
        if row["match_id"] != "O9-prior-0"
    ]
    result = build_strength_of_schedule_features(
        rows, [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    home = result["home_team"]
    assert home["team_history_complete"] is True
    assert home["opponent_ratings_complete"] is False
    assert home["weighted_strength_of_schedule"] is None
    assert "INCOMPLETE_OPPONENT_STRENGTH_COVERAGE" in home["quality_flags"]
    o9 = next(x for x in home["opponents"] if x["opponent_team_id"] == "O9")
    assert o9["opponent_strength"]["used_match_count"] == 9
    assert o9["opponent_strength"]["weighted_points_rate"] is None


def test_older_season_and_cross_competition_rows_do_not_silently_enter_ratings():
    rows = _history()
    rows.append(_match(
        "o0-old-season", "2024-10-01T12:00:00Z", "O0", "old-rival", 9, 0,
        season="2024-25",
    ))
    rows.append(_match(
        "o0-cup", "2026-10-20T12:00:00Z", "O0", "cup-rival", 9, 0,
        competition="cup",
    ))
    result = build_strength_of_schedule_features(
        rows, [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    o0 = next(x for x in result["home_team"]["opponents"] if x["opponent_team_id"] == "O0")
    rating = o0["opponent_strength"]
    assert "o0-old-season" not in rating["history_match_ids"]
    assert "o0-cup" not in rating["history_match_ids"]
    assert rating["excluded_history_counts"]["out_of_scope_season"] == 1
    assert rating["excluded_history_counts"]["other_competition"] == 1


def test_cross_competition_history_requires_explicit_option():
    rows = _history()
    rows.append(_match(
        "o0-cup", "2026-10-20T12:00:00Z", "O0", "cup-rival", 2, 0,
        competition="cup",
    ))
    default = build_strength_of_schedule_features(
        rows, [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    cross = build_strength_of_schedule_features(
        rows, [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
        same_competition_only=False,
    )[0]
    default_o0 = next(x for x in default["home_team"]["opponents"] if x["opponent_team_id"] == "O0")
    cross_o0 = next(x for x in cross["home_team"]["opponents"] if x["opponent_team_id"] == "O0")
    assert "o0-cup" not in default_o0["opponent_strength"]["history_match_ids"]
    assert "o0-cup" in cross_o0["opponent_strength"]["history_match_ids"]


def test_duplicate_match_ids_and_natural_keys_fail_closed():
    rows = _history()
    with pytest.raises(ValueError, match="Duplicate source match ID"):
        build_strength_of_schedule_features(
            rows + [dict(rows[0])], [_target()],
            current_season_id="2026-27",
            previous_season_id="2025-26",
        )
    duplicate = dict(rows[0], match_id="different-id", source_record_id="different-id")
    with pytest.raises(ValueError, match="Duplicate natural match key"):
        build_strength_of_schedule_features(
            rows + [duplicate], [_target()],
            current_season_id="2026-27",
            previous_season_id="2025-26",
        )


def test_target_fixture_cannot_appear_in_history_and_target_must_be_current_season():
    target = _target()
    row = _match(
        target["fixture_id"], target["kickoff_utc"],
        target["home_team_id"], target["away_team_id"], 2, 0,
        retrieved_at="2026-11-25T12:00:00Z",
    )
    with pytest.raises(ValueError, match="also present in history"):
        build_strength_of_schedule_features(
            _history() + [row], [target],
            current_season_id="2026-27",
            previous_season_id="2025-26",
        )
    target["season_id"] = "2025-26"
    with pytest.raises(ValueError, match="outside current season"):
        build_strength_of_schedule_features(
            _history(), [target],
            current_season_id="2026-27",
            previous_season_id="2025-26",
        )

def test_previous_season_opponent_history_is_allowed_within_two_season_boundary():
    rows = _history()
    previous = next(row for row in rows if row["match_id"] == "O0-prior-0")
    previous["season_id"] = "2025-26"
    result = build_strength_of_schedule_features(
        rows, [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    o0 = next(x for x in result["home_team"]["opponents"] if x["opponent_team_id"] == "O0")
    assert o0["opponent_strength"]["coverage_complete"] is True
    assert "2025-26" in o0["opponent_strength"]["history_season_ids"]


def test_short_target_team_history_keeps_schedule_strength_null():
    rows = [
        row for row in _history()
        if row["match_id"] != "a-match-0"
    ]
    result = build_strength_of_schedule_features(
        rows, [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    home = result["home_team"]
    assert home["used_match_count"] == 9
    assert home["team_history_complete"] is False
    assert home["opponent_ratings_complete"] is False
    assert home["weighted_strength_of_schedule"] is None



def test_strength_of_schedule_v1_schema_and_semantics_accept_builder_output():
    from openfooty.strength_of_schedule_contract import (
        validate_strength_of_schedule_feature,
    )

    feature = build_strength_of_schedule_features(
        _history(), [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    validated = validate_strength_of_schedule_feature(feature)
    assert validated == feature
    assert validated["home_team"]["weighted_strength_of_schedule"] == 0.5
    assert validated["away_team"]["weighted_strength_of_schedule"] is None


def test_strength_of_schedule_contract_rejects_value_when_opponent_history_incomplete():
    from openfooty.strength_of_schedule_contract import (
        StrengthOfScheduleContractError,
        validate_strength_of_schedule_feature,
    )

    rows = [row for row in _history() if row["match_id"] != "O9-prior-0"]
    feature = build_strength_of_schedule_features(
        rows, [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    feature["home_team"]["weighted_strength_of_schedule"] = 0.5
    with pytest.raises(StrengthOfScheduleContractError, match="contradicts evidence completeness"):
        validate_strength_of_schedule_feature(feature)


def test_strength_of_schedule_contract_rejects_opponent_history_temporal_leakage():
    from openfooty.strength_of_schedule_contract import (
        StrengthOfScheduleContractError,
        validate_strength_of_schedule_feature,
    )

    feature = build_strength_of_schedule_features(
        _history(), [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    rating = feature["home_team"]["opponents"][0]["opponent_strength"]
    rating["provenance"][0]["kickoff_utc"] = rating["as_of_kickoff_utc"]
    with pytest.raises(StrengthOfScheduleContractError, match="same-time or future"):
        validate_strength_of_schedule_feature(feature)


def _opponent(feature, side, opponent_id):
    return next(
        item["opponent_strength"]
        for item in feature[f"{side}_team"]["opponents"]
        if item["opponent_team_id"] == opponent_id
    )


def test_opponent_rating_requires_ten_prior_matches_regardless_of_team_minimum():
    rows = [
        row for row in _history()
        if row["match_id"] not in {f"O0-prior-{index}" for index in range(4)}
    ]
    default = build_strength_of_schedule_features(
        rows, [_target()],
        current_season_id="2026-27", previous_season_id="2025-26",
    )[0]
    o0 = _opponent(default, "home", "O0")
    assert o0["used_match_count"] == 6
    assert o0["coverage_status"] == "insufficient"
    assert o0["coverage_complete"] is False
    assert o0["weighted_points_rate"] is None
    assert o0["points_per_game"] is None
    assert o0["required_matches"] == 10

    six = build_strength_of_schedule_features(
        rows, [_target()],
        current_season_id="2026-27", previous_season_id="2025-26",
        minimum_matches=6,
    )[0]
    o0 = _opponent(six, "home", "O0")
    assert o0["coverage_status"] == "insufficient"
    assert o0["coverage_complete"] is False
    assert o0["weighted_points_rate"] is None
    assert o0["required_matches"] == 10


def test_team_minimum_matches_does_not_change_the_opponent_rating_threshold():
    rows = [
        row for row in _history()
        if row["match_id"] not in {f"O0-prior-{index}" for index in range(3)}
    ]
    default = build_strength_of_schedule_features(
        rows, [_target()],
        current_season_id="2026-27", previous_season_id="2025-26",
    )[0]
    explicit_ten = build_strength_of_schedule_features(
        rows, [_target()],
        current_season_id="2026-27", previous_season_id="2025-26",
        minimum_matches=10,
    )[0]
    assert default == explicit_ten
    o0 = _opponent(default, "home", "O0")
    assert o0["coverage_status"] == "insufficient"
    assert o0["coverage_complete"] is False
    seven = build_strength_of_schedule_features(
        rows, [_target()],
        current_season_id="2026-27", previous_season_id="2025-26",
        minimum_matches=7,
    )[0]
    assert _opponent(seven, "home", "O0")["coverage_status"] == "insufficient"


def test_minimum_matches_rejects_out_of_range_values():
    for value in (0, 5, 11):
        with pytest.raises(ValueError, match="minimum_matches"):
            build_strength_of_schedule_features(
                _history(), [_target()],
                current_season_id="2026-27", previous_season_id="2025-26",
                minimum_matches=value,
            )
