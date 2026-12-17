"""Regression tests for the real-snapshot history and limited-coverage paths."""
from __future__ import annotations

from openfooty.prediction_evidence_package import (
    _history_rows,
    _readiness,
    _team_coverage,
)
from openfooty.prediction_policy import load_policy

HASH = "a" * 64


def _fixture(match_id: str, kickoff: str, retrieved: str, *, status: str = "finished") -> dict:
    day, time = kickoff.split("T")
    return {
        "source_id": "espn",
        "fixture_id": match_id,
        "source_record_id": match_id,
        "record_hash": HASH,
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": "t-home",
        "away_team_id": "t-away",
        "kickoff_date": day,
        "kickoff_time_local": time[:5],
        "kickoff_timezone": "UTC",
        "status": status,
        "source_url": f"https://example.test/{match_id}",
        "retrieved_at_utc": retrieved,
        "parser_version": "2",
    }


def _result(match_id: str, retrieved: str, home: int = 1, away: int = 0) -> dict:
    return {
        "source_id": "espn",
        "fixture_id": match_id,
        "home_score": str(home),
        "away_score": str(away),
        "result_status": "final",
        "source_url": f"https://example.test/result/{match_id}",
        "retrieved_at_utc": retrieved,
        "parser_version": "1",
        "source_record_id": f"result:{match_id}",
        "record_hash": HASH,
    }


def test_history_rows_use_result_availability_and_forecast_boundary():
    fixtures = [
        _fixture("m1", "2026-10-01T14:00:00Z", "2026-10-01T13:00:00Z"),
        _fixture("m2", "2026-10-08T14:00:00Z", "2026-10-08T13:00:00Z"),
        _fixture("m3", "2026-12-25T14:00:00Z", "2026-12-25T13:00:00Z"),
    ]
    results = [
        _result("m1", "2026-10-01T17:00:00Z"),
        _result("m2", "2026-12-21T00:00:00Z"),
        _result("m3", "2026-12-25T17:00:00Z"),
    ]
    rows, missing, diagnostics = _history_rows(
        fixtures,
        results,
        ["eng-pl:2026-27"],
        "eng-pl",
        {"t-home": "home", "t-away": "away"},
        as_of_kickoff_utc="2026-12-20T14:00:00Z",
    )

    assert {row["match_id"] for row in rows} == {"m1"}
    assert rows[0]["retrieved_at_utc"] == "2026-10-01T17:00:00Z"
    assert rows[0]["home_goals"] == 1
    assert missing == {}
    assert "history_fixture_retrieved_after_forecast_time" in diagnostics


def test_team_coverage_uses_individual_rated_opponent_count():
    coverage = _team_coverage(
        "home",
        {"recent_matches": []},
        {"rated_opponent_count": 9, "opponents": []},
        {"status": "unknown"},
        0,
        load_policy(),
    )

    assert coverage["rated_opponents"] == 9
    assert coverage["full_rated_opponents"] == 0


def test_readiness_marks_six_to_nine_rated_opponents_as_limited():
    coverage = {
        "home": {
            "recent_matches": 10,
            "venue_matches": 5,
            "rated_opponents": 9,
            "tactical_matches": 10,
            "tactical_status": "provisional",
            "availability_status": "unknown",
            "missing_results": 0,
        },
        "away": {
            "recent_matches": 10,
            "venue_matches": 5,
            "rated_opponents": 9,
            "tactical_matches": 10,
            "tactical_status": "provisional",
            "availability_status": "unknown",
            "missing_results": 0,
        },
    }
    fixture = {
        "identity_status": "evidence_reviewed",
        "lifecycle_status": "scheduled",
        "selection_ready": True,
        "kickoff_may_move": False,
        "kickoff_at_utc": "2026-12-20T15:00:00Z",
        "source": {
            "source_url": "https://example.test/fixture",
            "retrieved_at_utc": "2026-12-16T10:00:00Z",
        },
    }

    readiness = _readiness(fixture, coverage, policy=load_policy())

    assert readiness["status"] == "LIMITED"
    assert readiness["blockers"] == []
    assert "home:few_rated_opponents" in readiness["flags"]
    assert "away:few_rated_opponents" in readiness["flags"]
