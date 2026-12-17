from __future__ import annotations

from openfooty.csv_store import CsvStore
from openfooty.prediction_readiness import (
    assess_fixture_readiness,
    build_prediction_readiness_report,
)


def _fixture(**overrides):
    base = {
        "fixture_id": "f1",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": "home",
        "away_team_id": "away",
        "kickoff_date": "2026-12-20",
        "kickoff_time_local": "15:00",
        "kickoff_timezone": "Europe/London",
        "status": "scheduled",
        "source_id": "openfootball",
        "source_url": "https://example.invalid/data",
        "retrieved_at_utc": "2026-11-30T10:00:00Z",
        "parser_version": "1",
        "record_hash": "a" * 64,
    }
    base.update(overrides)
    return base


def _performance():
    return {
        "home": [{"team_id": "home", "matches_played": "10"}],
        "away": [{"team_id": "away", "matches_played": "10"}],
    }


def _write_history(store):
    fixtures = []
    results = []
    for index in range(10):
        fixture_id = f"history-{index}"
        fixtures.append(_fixture(
            fixture_id=fixture_id,
            kickoff_date=f"2026-11-{index + 1:02d}",
            status="completed",
            record_hash=f"{index + 1:064x}",
        ))
        results.append({
            "fixture_id": fixture_id,
            "home_score": "1",
            "away_score": "0",
            "result_status": "final",
        })
    store.append("fixtures", fixtures)
    store.append("results", results)


def test_ready_fixture_passes_every_gate():
    assessment = assess_fixture_readiness(
        _fixture(),
        results_by_fixture={},
        team_ids={"home", "away"},
        performance_by_team=_performance(),
        now_utc="2026-12-01T00:00:00Z",
        freshness_hours=168,
    )
    assert assessment["prediction_ready"] is True
    assert assessment["status"] == "READY"
    assert assessment["blockers"] == []


def test_missing_timezone_and_stale_provenance_block_readiness():
    assessment = assess_fixture_readiness(
        _fixture(kickoff_timezone="", retrieved_at_utc="2026-01-01T00:00:00Z"),
        results_by_fixture={},
        team_ids={"home", "away"},
        performance_by_team=_performance(),
        now_utc="2026-12-01T00:00:00Z",
        freshness_hours=168,
    )
    assert assessment["prediction_ready"] is False
    assert "KICKOFF_UNRESOLVED:kickoff_timezone_missing" in assessment["blockers"]
    assert "CANONICAL_ROW_STALE" in assessment["blockers"]


def test_missing_team_history_blocks_readiness():
    assessment = assess_fixture_readiness(
        _fixture(),
        results_by_fixture={},
        team_ids={"home", "away"},
        performance_by_team={},
        now_utc="2026-12-01T00:00:00Z",
    )
    assert assessment["prediction_ready"] is False
    assert "HOME_TEAM_HISTORY_BELOW_MINIMUM" in assessment["blockers"]
    assert "AWAY_TEAM_HISTORY_BELOW_MINIMUM" in assessment["blockers"]


def test_empty_result_row_does_not_claim_a_result_exists():
    assessment = assess_fixture_readiness(
        _fixture(),
        results_by_fixture={"f1": {
            "fixture_id": "f1",
            "home_score": "",
            "away_score": "",
            "result_status": "",
        }},
        team_ids={"home", "away"},
        performance_by_team=_performance(),
        now_utc="2026-12-01T00:00:00Z",
    )
    assert "RESULT_PRESENT_BEFORE_COMPLETION" not in assessment["blockers"]
    assert assessment["prediction_ready"] is True


def test_report_counts_ready_and_blocked_fixtures(tmp_path):
    store = CsvStore(tmp_path)
    store.write("seasons", [{
        "season_id": "eng-pl:2026-27", "competition_id": "eng-pl",
        "season_name": "2026-27", "is_current": "true",
    }])
    store.write("teams", [
        {"team_id": "home", "name": "Home"},
        {"team_id": "away", "name": "Away"},
    ])
    store.write("fixtures", [_fixture()])
    _write_history(store)
    store.write("team_performance", [
        {"team_id": "home", "season_id": "eng-pl:2026-27", "matches_played": "10"},
        {"team_id": "away", "season_id": "eng-pl:2026-27", "matches_played": "10"},
    ])
    report = build_prediction_readiness_report(
        store, generated_at_utc="2026-12-01T00:00:00Z"
    )
    assert report["summary"]["fixtures_assessed"] == 11
    assert report["summary"]["prediction_ready"] == 1
    assert report["summary"]["blocked"] == 10


def test_bad_timezone_local_time_and_date_consistency_block_readiness():
    assessment = assess_fixture_readiness(
        _fixture(
            kickoff_timezone="Mars/Olympus",
            kickoff_time_local="25:99",
            kickoff_date="2026-12-21",
        ),
        results_by_fixture={},
        team_ids={"home", "away"},
        performance_by_team=_performance(),
        now_utc="2026-12-01T00:00:00Z",
    )
    assert assessment["prediction_ready"] is False
    assert "KICKOFF_TIMEZONE_NOT_IANA" in assessment["blockers"]
    assert "KICKOFF_LOCAL_TIME_NOT_HH_MM" in assessment["blockers"]


def test_missing_timezone_keeps_outcome_prediction_available():
    assessment = assess_fixture_readiness(
        _fixture(kickoff_timezone=""),
        results_by_fixture={},
        team_ids={"home", "away"},
        performance_by_team=_performance(),
        now_utc="2026-12-01T00:00:00Z",
    )
    assert assessment["schedule_confirmed"] is True
    assert assessment["outcome_prediction_ready"] is True
    assert assessment["exact_time_ready"] is False
    assert assessment["prediction_ready"] is False
    assert assessment["readiness_level"] == "OUTCOME_PREDICTION_READY"
    assert assessment["capability_blockers"]["exact_time"] == [
        "IDENTITY_OR_SCHEDULE_FIELD_MISSING:kickoff_timezone",
        "KICKOFF_UNRESOLVED:kickoff_timezone_missing",
    ]


def test_missing_history_blocks_outcome_but_not_schedule_confirmation():
    assessment = assess_fixture_readiness(
        _fixture(),
        results_by_fixture={},
        team_ids={"home", "away"},
        performance_by_team={},
        now_utc="2026-12-01T00:00:00Z",
    )
    assert assessment["schedule_confirmed"] is True
    assert assessment["outcome_prediction_ready"] is False
    assert assessment["exact_time_ready"] is False
    assert assessment["readiness_level"] == "SCHEDULE_CONFIRMED"


def test_past_kickoff_date_blocks_outcome_prediction():
    assessment = assess_fixture_readiness(
        _fixture(kickoff_date="2026-11-30"),
        results_by_fixture={},
        team_ids={"home", "away"},
        performance_by_team=_performance(),
        now_utc="2026-12-01T00:00:00Z",
    )
    assert assessment["schedule_confirmed"] is True
    assert assessment["outcome_prediction_ready"] is False
    assert "KICKOFF_DATE_IN_PAST" in assessment["blockers"]
    assert assessment["readiness_level"] == "SCHEDULE_CONFIRMED"


def test_complete_fixture_is_exact_time_ready():
    assessment = assess_fixture_readiness(
        _fixture(),
        results_by_fixture={},
        team_ids={"home", "away"},
        performance_by_team=_performance(),
        now_utc="2026-12-01T00:00:00Z",
    )
    assert assessment["schedule_confirmed"] is True
    assert assessment["outcome_prediction_ready"] is True
    assert assessment["exact_time_ready"] is True
    assert assessment["readiness_level"] == "EXACT_TIME_READY"


def test_report_exposes_capability_counts(tmp_path):
    store = CsvStore(tmp_path)
    store.write("seasons", [{
        "season_id": "eng-pl:2026-27", "competition_id": "eng-pl",
        "season_name": "2026-27", "is_current": "true",
    }])
    store.write("teams", [
        {"team_id": "home", "name": "Home"},
        {"team_id": "away", "name": "Away"},
    ])
    store.write("fixtures", [_fixture(kickoff_timezone="")])
    _write_history(store)
    store.write("team_performance", [
        {"team_id": "home", "season_id": "eng-pl:2026-27", "matches_played": "10"},
        {"team_id": "away", "season_id": "eng-pl:2026-27", "matches_played": "10"},
    ])
    report = build_prediction_readiness_report(
        store, generated_at_utc="2026-12-01T00:00:00Z"
    )
    assert report["summary"]["fixtures_assessed"] == 11
    assert report["summary"]["schedule_confirmed"] == 1
    assert report["summary"]["outcome_prediction_ready"] == 1
    assert report["summary"]["exact_time_ready"] == 0
    assert report["summary"]["prediction_ready"] == 0
    assert report["competitions"][0]["outcome_prediction_ready"] == 1


def test_default_schedule_freshness_is_twenty_four_hours():
    assessment = assess_fixture_readiness(
        _fixture(retrieved_at_utc="2026-11-29T00:00:00Z"),
        results_by_fixture={},
        team_ids={"home", "away"},
        performance_by_team=_performance(),
        now_utc="2026-12-01T00:00:00Z",
    )
    assert "CANONICAL_ROW_STALE" in assessment["blockers"]


def test_ten_historical_matches_are_required_and_counted_before_kickoff():
    history = {
        "home": [
            {
                "fixture_id": f"h-{index}",
                "kickoff_utc": f"2026-11-{index + 1:02d}T15:00:00Z",
                "home_score": "1",
                "away_score": "0",
                "result_status": "final",
            }
            for index in range(9)
        ],
        "away": [
            {
                "fixture_id": f"a-{index}",
                "kickoff_utc": f"2026-11-{index + 1:02d}T15:00:00Z",
                "home_score": "1",
                "away_score": "0",
                "result_status": "final",
            }
            for index in range(9)
        ],
    }
    assessment = assess_fixture_readiness(
        _fixture(),
        results_by_fixture={},
        team_ids={"home", "away"},
        performance_by_team=_performance(),
        historical_matches_by_team=history,
        now_utc="2026-12-01T00:00:00Z",
    )
    assert "HOME_TEAM_HISTORY_BELOW_MINIMUM" in assessment["blockers"]
    assert assessment["evidence"]["home_historical_matches"] == 9


def test_ten_historical_matches_pass_the_history_contract():
    history = {
        team: [
            {
                "fixture_id": f"{team}-{index}",
                "kickoff_utc": f"2026-11-{index + 1:02d}T15:00:00Z",
                "home_score": "1",
                "away_score": "0",
                "result_status": "final",
            }
            for index in range(10)
        ]
        for team in ("home", "away")
    }
    assessment = assess_fixture_readiness(
        _fixture(),
        results_by_fixture={},
        team_ids={"home", "away"},
        performance_by_team=_performance(),
        historical_matches_by_team=history,
        now_utc="2026-12-01T00:00:00Z",
    )
    assert "HOME_TEAM_HISTORY_BELOW_MINIMUM" not in assessment["blockers"]
    assert "AWAY_TEAM_HISTORY_BELOW_MINIMUM" not in assessment["blockers"]
    assert assessment["prediction_ready"] is True
