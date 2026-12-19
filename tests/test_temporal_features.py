from __future__ import annotations

from datetime import date, timedelta

import pytest

from openfooty.temporal_features import build_pre_match_team_features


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
    retrieved_at="2026-11-25T12:00:00Z",
):
    return {
        "match_id": str(match_id),
        "source_id": "test-source",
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


def _target(*, fixture_id="target-1", kickoff="2026-11-25T18:00:00Z", season="2026-27"):
    return {
        "fixture_id": fixture_id,
        "competition_id": "premier-league",
        "season_id": season,
        "home_team_id": "A",
        "away_team_id": "B",
        "kickoff_utc": kickoff,
        "source_id": "espn",
        "source_record_id": fixture_id,
        "record_hash": f"target-hash-{fixture_id}",
        "source_url": "https://example.test/target.json",
        "retrieved_at_utc": "2026-11-25T12:00:00Z",
    }


def _ten_match_history():
    rows = []
    # Previous-season block: five losses, 0 goals for and 1 against.
    for i in range(5):
        day = date(2025, 10, 1) + timedelta(days=i)
        rows.append(_match(
            f"previous-{i}",
            f"{day.isoformat()}T15:00:00Z",
            "A", f"opponent-old-{i}", 0, 1,
            season="2025-26",
        ))
    # Latest five: five wins, 2 goals for and 0 against.
    for i in range(5):
        day = date(2026, 11, 1) + timedelta(days=i)
        rows.append(_match(
            f"current-{i}",
            f"{day.isoformat()}T15:00:00Z",
            "A", f"opponent-new-{i}", 2, 0,
            season="2026-27",
        ))
    return rows


def test_last_ten_uses_latest_five_sixty_percent_and_previous_five_forty_percent():
    result = build_pre_match_team_features(
        _ten_match_history(), [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]

    home = result["home_team"]
    history = home["history"]
    assert history["coverage_complete"] is True
    assert history["used_match_count"] == 10
    assert history["form_last_10"] == "LLLLLWWWWW"
    assert history["latest_five"]["form"] == "WWWWW"
    assert history["preceding_five"]["form"] == "LLLLL"
    assert history["weighted_features"] == {
        "latest_five_weight": 0.6,
        "preceding_five_weight": 0.4,
        "weighted_points_rate": 0.6,
        "weighted_goals_for_per_match": 1.2,
        "weighted_goals_against_per_match": 0.4,
        "weighted_goal_difference_per_match": 0.8,
    }
    assert home["venue_history"]["coverage_complete"] is True
    assert home["venue_history"]["weighted_features"] == history["weighted_features"]


def test_same_kickoff_future_and_incomplete_rows_never_enter_history():
    rows = _ten_match_history()
    rows.extend([
        _match("same-time", "2026-11-25T18:00:00Z", "A", "C", 9, 0),
        _match("future", "2026-11-26T18:00:00Z", "A", "D", 9, 0),
        _match("scheduled-past", "2026-11-10T18:00:00Z", "A", "E", None, None, status="scheduled"),
        _match("played-no-score", "2026-11-11T18:00:00Z", "A", "F", None, None),
        _match(
            "retrieved-late", "2026-11-10T18:00:00Z", "A", "late-source", 3, 0,
            retrieved_at="2026-11-25T20:00:00Z",
        ),
        _match("older-season", "2024-11-10T18:00:00Z", "A", "G", 9, 0, season="2024-25"),
        _match("other-competition", "2026-11-12T18:00:00Z", "A", "H", 9, 0, season="2025-26", competition="cup"),
    ])
    result = build_pre_match_team_features(
        rows, [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    home = result["home_team"]
    ids = home["history"]["history_match_ids"]
    assert "same-time" not in ids
    assert "future" not in ids
    assert "scheduled-past" not in ids
    assert "played-no-score" not in ids
    assert "retrieved-late" not in ids
    assert "older-season" not in ids
    assert "other-competition" not in ids
    excluded = home["excluded_history_counts"]
    assert excluded["not_prior"] == 2
    assert excluded["not_completed"] == 1
    assert excluded["missing_score"] == 1
    assert excluded["retrieved_after_target"] == 1
    assert excluded["out_of_scope_season"] == 1
    assert "SOURCE_RECORD_RETRIEVED_AFTER_TARGET_KICKOFF_EXCLUDED" in home["quality_flags"]
    assert excluded["other_competition"] == 1


def test_short_history_is_incomplete_and_does_not_fall_back_to_older_seasons():
    rows = _ten_match_history()[:7]
    rows.append(_match(
        "too-old", "2024-10-01T15:00:00Z", "A", "old-team", 4, 0,
        season="2024-25",
    ))
    result = build_pre_match_team_features(
        rows, [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    history = result["home_team"]["history"]
    assert history["used_match_count"] == 7
    assert history["coverage_complete"] is False
    assert history["weighted_features"] is None
    assert history["preceding_five"] is None
    assert len(history["form_last_10"]) == 7
    assert result["home_team"]["excluded_history_counts"]["out_of_scope_season"] == 1
    assert "INCOMPLETE_LAST_10_HISTORY" in result["home_team"]["quality_flags"]


def test_short_history_is_incomplete_and_weighted_features_are_none():
    rows = _ten_match_history()[:9]
    result = build_pre_match_team_features(
        rows, [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    history = result["home_team"]["history"]
    assert history["used_match_count"] == 9
    assert history["coverage_complete"] is False
    assert history["weighted_features"] is None
    assert history["preceding_five"] is None


def test_target_fixture_must_be_current_season():
    with pytest.raises(ValueError, match="outside current season"):
        build_pre_match_team_features(
            _ten_match_history(), [_target(season="2025-26")],
            current_season_id="2026-27",
            previous_season_id="2025-26",
        )


def test_timezone_naive_history_and_target_timestamps_are_rejected():
    rows = _ten_match_history()
    rows[0]["kickoff_utc"] = "2025-10-01T15:00:00"
    with pytest.raises(ValueError, match="timezone-naive kickoff_utc"):
        build_pre_match_team_features(
            rows, [_target()],
            current_season_id="2026-27",
            previous_season_id="2025-26",
        )

    with pytest.raises(ValueError, match="timezone-naive kickoff_utc"):
        build_pre_match_team_features(
            _ten_match_history(), [_target(kickoff="2026-11-25T18:00:00")],
            current_season_id="2026-27",
            previous_season_id="2025-26",
        )


def test_duplicate_match_ids_and_natural_keys_fail_closed():
    rows = _ten_match_history()
    with pytest.raises(ValueError, match="Duplicate source match ID"):
        build_pre_match_team_features(
            rows + [dict(rows[0])], [_target()],
            current_season_id="2026-27",
            previous_season_id="2025-26",
        )

    duplicate = dict(rows[0], match_id="different-id", source_record_id="different-id")
    with pytest.raises(ValueError, match="Duplicate natural match key"):
        build_pre_match_team_features(
            rows + [duplicate], [_target()],
            current_season_id="2026-27",
            previous_season_id="2025-26",
        )


def test_provenance_and_retrieval_timestamp_are_preserved_for_each_history_match():
    result = build_pre_match_team_features(
        _ten_match_history(), [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    provenance = result["home_team"]["history"]["provenance"]
    assert len(provenance) == 10
    assert all(row["source_id"] == "test-source" for row in provenance)
    assert all(row["record_hash"].startswith("sha256-") for row in provenance)
    assert all(row["retrieved_at_utc"] == "2026-11-25T12:00:00Z" for row in provenance)
    assert all("availability_basis" in row for row in provenance)
    assert result["history_policy"]["older_season_fallback"] is False


def test_cross_competition_history_is_excluded_by_default_and_explicit_when_enabled():
    rows = _ten_match_history()
    rows.extend([
        _match(
            f"cup-{i}",
            f"2026-11-{10 + i:02d}T15:00:00Z",
            "A", f"cup-opponent-{i}", 1, 0,
            season="2026-27", competition="cup",
        )
        for i in range(3)
    ])
    default = build_pre_match_team_features(
        rows, [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    cross = build_pre_match_team_features(
        rows, [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
        same_competition_only=False,
    )[0]
    assert default["home_team"]["history"]["used_match_count"] == 10
    assert default["home_team"]["excluded_history_counts"]["other_competition"] == 3
    assert cross["home_team"]["history"]["used_match_count"] == 10
    assert cross["home_team"]["history"]["history_match_ids"][:3] == [
        "cup-2", "cup-1", "cup-0"
    ]


def test_target_fixture_cannot_also_appear_in_history():
    rows = _ten_match_history()
    target = _target()
    rows.append(_match(
        target["fixture_id"],
        target["kickoff_utc"],
        target["home_team_id"],
        target["away_team_id"],
        2, 0,
    ))
    with pytest.raises(ValueError, match="also present in history"):
        build_pre_match_team_features(
            rows, [target],
            current_season_id="2026-27",
            previous_season_id="2025-26",
        )

def test_older_season_rows_are_excluded_without_requiring_active_feature_timestamps():
    older = _match(
        "old-opaque", "2024-10-01T15:00:00Z", "A", "old-team", 2, 0,
        season="2024-25",
    )
    older["kickoff_utc"] = "2024-10-01T15:00:00"
    older.pop("record_hash")
    older.pop("source_url")
    older.pop("retrieved_at_utc")
    result = build_pre_match_team_features(
        [older], [_target()],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    home = result["home_team"]
    assert home["history"]["used_match_count"] == 0
    assert home["excluded_history_counts"]["out_of_scope_season"] == 1
    assert home["history"]["weighted_features"] is None

def test_target_fixture_retrieval_must_precede_kickoff_and_have_provenance():
    target = _target()
    target["retrieved_at_utc"] = target["kickoff_utc"]
    with pytest.raises(ValueError, match="not retrieved before its kickoff"):
        build_pre_match_team_features(
            _ten_match_history(), [target],
            current_season_id="2026-27",
            previous_season_id="2025-26",
        )

    target = _target()
    target.pop("record_hash")
    with pytest.raises(ValueError, match="missing required record_hash"):
        build_pre_match_team_features(
            _ten_match_history(), [target],
            current_season_id="2026-27",
            previous_season_id="2025-26",
        )



def test_scheduled_target_fixture_row_in_archive_is_not_historical_collision():
    rows = _ten_match_history()
    target = _target()
    rows.append(_match(
        target["fixture_id"],
        target["kickoff_utc"],
        target["home_team_id"],
        target["away_team_id"],
        None,
        None,
        status="scheduled",
    ))
    result = build_pre_match_team_features(
        rows, [target],
        current_season_id="2026-27",
        previous_season_id="2025-26",
    )[0]
    assert result["home_team"]["history"]["used_match_count"] == 10
    assert target["fixture_id"] not in result["home_team"]["history"]["history_match_ids"]
