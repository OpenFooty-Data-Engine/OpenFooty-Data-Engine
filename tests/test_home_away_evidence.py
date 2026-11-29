from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from openfooty.home_away_evidence import (
    HomeAwayEvidenceError,
    build_home_away_performance_evidence,
)


HOME_ID = "11111111-1111-4111-8111-111111111111"
AWAY_ID = "22222222-2222-4222-8222-222222222222"
OPPONENT_ID = "33333333-3333-4333-8333-333333333333"
FIXTURE_ID = "44444444-4444-4444-8444-444444444444"


def _stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _profile(team_id: str, *, count: int = 10) -> dict:
    start = datetime(2026, 10, 1, 15, tzinfo=timezone.utc)
    matches = []
    for index in range(count):
        kickoff = start + timedelta(days=index * 2)
        venue = "home" if index % 2 == 0 else "away"
        goals_for = 2 if index % 3 else 0
        goals_against = 1 if index % 3 else 1
        matches.append({
            "source_fixture_id": f"{team_id}-fixture-{index}",
            "kickoff_at_utc": _stamp(kickoff),
            "venue": venue,
            "canonical_opponent_id": OPPONENT_ID,
            "goals_for": goals_for,
            "goals_against": goals_against,
            "source_provenance": [
                {
                    "source_id": "test-source",
                    "source_record_id": f"fixture-{index}",
                    "source_url": "https://example.test/fixtures.csv",
                    "retrieved_at_utc": _stamp(kickoff + timedelta(hours=1)),
                    "parser_version": "test-v1",
                    "payload_sha256": None,
                    "validation_status": "accepted",
                    "raw_evidence_ref": None,
                },
                {
                    "source_id": "test-source",
                    "source_record_id": f"result-{index}",
                    "source_url": "https://example.test/results.csv",
                    "retrieved_at_utc": _stamp(kickoff + timedelta(hours=2)),
                    "parser_version": "test-v1",
                    "payload_sha256": None,
                    "validation_status": "accepted",
                    "raw_evidence_ref": None,
                },
            ],
        })
    return {
        "canonical_team_id": team_id,
        "team_name": "Test team",
        "profile_version": "openfooty-canonical-team-history-profile-v1",
        "history_match_count": count,
        "history_complete": count == 10,
        "recent_matches": matches,
        "availability": None,
        "source_provenance": [],
    }


def _target() -> dict:
    return {
        "canonical_fixture_id": FIXTURE_ID,
        "source_id": "test-source",
        "source_fixture_id": "source-target-1",
        "source_record_hash": "a".repeat(64),
        "source_url": "https://example.test/target-fixture.json",
        "retrieved_at_utc": "2026-11-25T12:00:00Z",
        "competition_id": "premier-league",
        "season_id": "2026-27",
        "kickoff_at_utc": "2026-11-25T18:00:00Z",
        "canonical_home_team_id": HOME_ID,
        "canonical_away_team_id": AWAY_ID,
    }


def test_builds_descriptive_home_away_summaries_without_scoring():
    result = build_home_away_performance_evidence(
        _target(), _profile(HOME_ID), _profile(AWAY_ID, count=9)
    )
    assert result["home_team"]["history_complete"] is True
    assert result["away_team"]["history_complete"] is False
    assert result["home_team"]["home_venue"]["match_count"] == 5
    assert result["home_team"]["away_venue"]["match_count"] == 5
    assert result["away_team"]["history_match_count"] == 9
    assert result["history_policy"]["model_score_computed"] is False
    assert "home_rating" not in result["home_team"]
    assert result["home_team"]["matches"][0]["source_provenance"][0]["evidence_role"] == "fixture"
    assert result["home_team"]["matches"][0]["source_provenance"][1]["evidence_role"] == "result"


def test_empty_venue_sample_remains_null_not_imputed():
    profile = _profile(HOME_ID, count=1)
    result = build_home_away_performance_evidence(_target(), profile, _profile(AWAY_ID, count=1))
    assert result["home_team"]["home_venue"]["match_count"] == 1
    assert result["home_team"]["away_venue"]["match_count"] == 0
    assert result["home_team"]["away_venue"]["points_rate"] is None


def test_rejects_future_history_and_missing_fixture_or_result_provenance():
    future = _profile(HOME_ID)
    future["recent_matches"][0]["kickoff_at_utc"] = "2026-11-26T18:00:00Z"
    with pytest.raises(HomeAwayEvidenceError, match="same-time or future"):
        build_home_away_performance_evidence(_target(), future, _profile(AWAY_ID))

    missing = _profile(HOME_ID)
    missing["recent_matches"][0]["source_provenance"].pop()
    with pytest.raises(HomeAwayEvidenceError, match="fixture and result provenance"):
        build_home_away_performance_evidence(_target(), missing, _profile(AWAY_ID))


def test_rejects_profile_team_mismatch_and_inconsistent_history_metadata():
    with pytest.raises(HomeAwayEvidenceError, match="canonical team ID mismatch"):
        build_home_away_performance_evidence(_target(), _profile(AWAY_ID), _profile(AWAY_ID))
    incomplete = _profile(HOME_ID)
    incomplete["history_complete"] = False
    with pytest.raises(HomeAwayEvidenceError, match="completeness metadata"):
        build_home_away_performance_evidence(_target(), incomplete, _profile(AWAY_ID))


def test_rejects_invalid_score_and_non_chronological_history():
    bad_score = _profile(HOME_ID)
    bad_score["recent_matches"][0]["goals_for"] = -1
    with pytest.raises(HomeAwayEvidenceError, match="non-negative integers"):
        build_home_away_performance_evidence(_target(), bad_score, _profile(AWAY_ID))

    unordered = _profile(HOME_ID)
    unordered["recent_matches"][1]["kickoff_at_utc"] = unordered["recent_matches"][0]["kickoff_at_utc"]
    with pytest.raises(HomeAwayEvidenceError, match="strictly chronological"):
        build_home_away_performance_evidence(_target(), unordered, _profile(AWAY_ID))
