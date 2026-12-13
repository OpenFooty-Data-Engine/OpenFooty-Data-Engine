from __future__ import annotations

from datetime import date, timedelta

from openfooty.temporal_features import (
    LIMITED_HISTORY_MIN,
    _weighted_features_limited,
    build_pre_match_team_features,
)


def _match(match_id, kickoff, home, away, home_goals, away_goals, *, season="2026-27"):
    return {
        "match_id": str(match_id),
        "source_id": "test-source",
        "source_record_id": str(match_id),
        "record_hash": f"sha256-{match_id}",
        "source_url": "https://example.test/matches.json",
        "retrieved_at_utc": "2026-11-25T12:00:00Z",
        "season_id": season,
        "competition_id": "premier-league",
        "home_team_id": home,
        "away_team_id": away,
        "kickoff_utc": kickoff,
        "status": "played",
        "home_goals": str(home_goals),
        "away_goals": str(away_goals),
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
        "record_hash": "target-hash",
        "source_url": "https://example.test/target.json",
        "retrieved_at_utc": "2026-11-25T12:00:00Z",
    }


def _history(count, *, home_matches):
    rows = []
    for index in range(count):
        day = date(2026, 10, 1) + timedelta(days=index)
        if index < home_matches:
            rows.append(_match(f"m-{index}", f"{day.isoformat()}T15:00:00Z", "A", f"opp-{index}", 2, 0))
        else:
            rows.append(_match(f"m-{index}", f"{day.isoformat()}T15:00:00Z", f"opp-{index}", "A", 0, 1))
    return rows


def test_weighted_features_limited_only_covers_six_to_nine_matches():
    for count in (5, 10):
        assert _weighted_features_limited([{}] * count) is None

    rows = [{"points": 0, "goals_for": 0, "goals_against": 0, "outcome": "L"} for _ in range(7)]
    result = _weighted_features_limited(rows)
    assert result is not None
    assert result["coverage_status"] == "limited"
    assert result["matches_used"] == 7
    assert result["latest_five_count"] == 5
    assert result["previous_count"] == 2
    assert result["padded_missing_matches"] is False


def test_seven_match_history_is_limited_and_never_padded():
    result = build_pre_match_team_features(
        _history(7, home_matches=7), [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    history = result["home_team"]["history"]
    assert history["available_completed_matches"] == 7
    assert history["coverage_status"] == "limited"
    assert history["coverage_complete"] is False
    assert history["weighted_features"] is None
    limited = history["limited_weighted_features"]
    assert limited is not None
    assert limited["matches_used"] == 7
    assert limited["previous_count"] == 2
    assert limited["padded_missing_matches"] is False


def test_ten_match_history_is_full_and_has_no_limited_block():
    result = build_pre_match_team_features(
        _history(10, home_matches=10), [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    history = result["home_team"]["history"]
    assert history["coverage_status"] == "full"
    assert history["weighted_features"] is not None
    assert history["limited_weighted_features"] is None


def test_five_match_history_is_insufficient():
    result = build_pre_match_team_features(
        _history(5, home_matches=5), [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    history = result["home_team"]["history"]
    assert history["coverage_status"] == "insufficient"
    assert history["limited_weighted_features"] is None


def test_venue_coverage_uses_one_minimum_and_five_full():
    # Seven total matches, two at home: venue coverage is limited (1-4).
    result = build_pre_match_team_features(
        _history(7, home_matches=2), [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    venue = result["home_team"]["venue_history"]
    assert venue["available_completed_matches"] == 2
    assert venue["coverage_status"] == "limited"
    assert venue["minimum_matches"] == 1
    assert venue["full_matches"] == 5

    # Five at home: full venue coverage.
    result = build_pre_match_team_features(
        _history(7, home_matches=5), [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    assert result["home_team"]["venue_history"]["coverage_status"] == "full"

    # No home matches: insufficient.
    result = build_pre_match_team_features(
        _history(7, home_matches=0), [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    assert result["home_team"]["venue_history"]["coverage_status"] == "insufficient"
    assert LIMITED_HISTORY_MIN == 6
