from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from openfooty.csv_store import CsvStore
from openfooty.prediction_readiness import assess_fixture_readiness
from openfooty.readiness.model_requirements import (
    MarketContractError,
    build_market_readiness_report,
    evaluate_market_readiness,
    load_market_requirements,
)

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "docs/ande/contracts/ande_market_requirements.v1.example.json"
NOW = "2026-12-01T00:00:00Z"
KICKOFF_UTC = "2026-12-20T15:00:00Z"
CUTOFF_UTC = "2026-12-13T15:00:00Z"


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


def _performance(**overrides):
    row = {"matches_played": "10"}
    row.update(overrides)
    return {
        team: [{"team_id": team, "season_id": "eng-pl:2026-27", **row}]
        for team in ("home", "away")
    }


def _history(count, kickoff="2026-11-01T15:00:00Z"):
    return {
        team: [
            {
                "fixture_id": f"{team}-{index}",
                "kickoff_utc": kickoff,
                "home_score": "1",
                "away_score": "0",
                "result_status": "final",
            }
            for index in range(count)
        ]
        for team in ("home", "away")
    }


def _tier(market, fixture=None, performance=None, history=None):
    return assess_fixture_readiness(
        fixture or _fixture(),
        results_by_fixture={},
        team_ids={"home", "away"},
        performance_by_team=performance if performance is not None else _performance(),
        historical_matches_by_team=history if history is not None else _history(10),
        now_utc=NOW,
        freshness_hours=168,
        min_historical_matches=market.min_history_matches,
    )


def _evaluate(market, **kwargs):
    fixture = kwargs.pop("fixture", _fixture())
    performance = kwargs.pop("performance", _performance())
    history = kwargs.pop("history", _history(10))
    tier = _tier(market, fixture, performance, history)
    return evaluate_market_readiness(
        fixture,
        market,
        tier_assessment=tier,
        performance_by_team=performance,
        historical_matches_by_team=history,
        now_utc=NOW,
        **kwargs,
    )


def test_example_contract_loads_with_grounded_markets():
    requirements = load_market_requirements(CONTRACT)
    assert requirements.contract_version == "1.0.0"
    assert [market.market_id for market in requirements.markets] == [
        "match_outcome",
        "over_1_5",
        "over_2_5",
        "btts_yes",
        "corners",
        "cards",
    ]
    assert requirements.by_id()["match_outcome"].implementation_status == "IMPLEMENTED"
    assert requirements.by_id()["corners"].implementation_status == "NOT_IMPLEMENTED"


def test_contract_rejects_bad_version_duplicate_markets_and_unknown_keys(tmp_path):
    base = json.loads(CONTRACT.read_text(encoding="utf-8"))

    bad_version = copy.deepcopy(base)
    bad_version["contract_version"] = "2.0.0"
    bad_version_path = tmp_path / "bad-version.json"
    bad_version_path.write_text(json.dumps(bad_version), encoding="utf-8")
    with pytest.raises(MarketContractError):
        load_market_requirements(bad_version_path)

    duplicate = copy.deepcopy(base)
    duplicate["markets"].append(copy.deepcopy(duplicate["markets"][0]))
    duplicate_path = tmp_path / "duplicate.json"
    duplicate_path.write_text(json.dumps(duplicate), encoding="utf-8")
    with pytest.raises(MarketContractError):
        load_market_requirements(duplicate_path)

    unknown = copy.deepcopy(base)
    unknown["markets"][0]["unexpected_key"] = True
    unknown_path = tmp_path / "unknown.json"
    unknown_path.write_text(json.dumps(unknown), encoding="utf-8")
    with pytest.raises(MarketContractError):
        load_market_requirements(unknown_path)


def test_match_outcome_is_core_ready_when_mandatory_and_history_exist():
    market = load_market_requirements(CONTRACT).by_id()["match_outcome"]
    row = _evaluate(market)
    assert row["status"] == "CORE_READY"
    assert row["blockers"] == []
    assert row["mandatory_missing"] == []
    assert row["optional_missing"] == [
        "team_performance.form_last_5",
        "fixture_field_provenance.kickoff_timezone",
    ]
    assert row["history_matches"] == 10
    assert row["cutoff_utc"] == CUTOFF_UTC


def test_optional_inputs_upgrade_core_to_enhanced_and_full():
    market = load_market_requirements(CONTRACT).by_id()["match_outcome"]
    performance = _performance(form_last_5="WWWWW")
    enhanced = _evaluate(market, performance=performance)
    assert enhanced["status"] == "ENHANCED_READY"
    assert enhanced["optional_present"] == ["team_performance.form_last_5"]
    assert enhanced["optional_missing"] == ["fixture_field_provenance.kickoff_timezone"]

    provenance = {
        "f1": [
            {
                "fixture_id": "f1",
                "field_name": "kickoff_timezone",
                "provenance_status": "VERIFIED",
                "verified_at_utc": NOW,
            }
        ]
    }
    full = _evaluate(market, performance=performance, provenance_by_fixture=provenance)
    assert full["status"] == "FULL_READY"
    assert full["optional_missing"] == []


def test_missing_mandatory_statistics_blocks_the_market():
    market = load_market_requirements(CONTRACT).by_id()["over_2_5"]
    row = _evaluate(market)
    assert row["status"] == "NOT_READY"
    assert "team_performance.average_goals_for" in row["mandatory_missing"]
    assert "team_performance.average_goals_against" in row["mandatory_missing"]
    assert "MANDATORY_FIELD_MISSING:team_performance.average_goals_for" in row["blockers"]


def test_missing_value_is_not_substituted_with_zero():
    market = load_market_requirements(CONTRACT).by_id()["match_outcome"]
    performance = {
        team: [{"team_id": team, "matches_played": ""}]
        for team in ("home", "away")
    }
    row = _evaluate(market, performance=performance)
    assert row["status"] == "NOT_READY"
    assert "team_performance.matches_played" in row["mandatory_missing"]
    assert "team_performance.matches_played" not in row["mandatory_present"]
    assert "MANDATORY_FIELD_MISSING:team_performance.matches_played" in row["blockers"]


def test_history_below_minimum_blocks_the_market():
    market = load_market_requirements(CONTRACT).by_id()["match_outcome"]
    row = _evaluate(market, performance=_performance(matches_played="9"), history=_history(9))
    assert row["status"] == "NOT_READY"
    assert "HISTORY_BELOW_MINIMUM:9/10" in row["blockers"]


def test_history_after_the_market_cutoff_is_not_counted():
    market = load_market_requirements(CONTRACT).by_id()["match_outcome"]
    history = _history(6)
    for team in ("home", "away"):
        history[team].extend(
            {
                "fixture_id": f"{team}-late-{index}",
                "kickoff_utc": "2026-12-15T15:00:00Z",
                "home_score": "1",
                "away_score": "0",
                "result_status": "final",
            }
            for index in range(4)
        )
    tier = _tier(market, history=history)
    assert tier["outcome_prediction_ready"] is True
    row = _evaluate(market, history=history)
    assert row["status"] == "NOT_READY"
    assert "HISTORY_BELOW_MINIMUM:6/10" in row["blockers"]


def test_non_implemented_market_is_never_ready_even_with_data():
    market = load_market_requirements(CONTRACT).by_id()["corners"]
    statistics = {
        "f1": [
            {"fixture_id": "f1", "team_id": "home", "statistic": "corners", "value": "5"},
            {"fixture_id": "f1", "team_id": "away", "statistic": "corners", "value": "3"},
        ]
    }
    row = _evaluate(market, statistics_by_fixture=statistics)
    assert row["status"] == "NOT_READY"
    assert "MARKET_NOT_IMPLEMENTED" in row["blockers"]
    assert row["optional_present"] == ["match_statistics.corners"]


def test_fixture_tier_failure_blocks_every_market():
    market = load_market_requirements(CONTRACT).by_id()["match_outcome"]
    row = _evaluate(market, fixture=_fixture(record_hash=""))
    assert row["status"] == "NOT_READY"
    assert "FIXTURE_TIER_NOT_OUTCOME_READY" in row["blockers"]
    assert "PROVENANCE_FIELD_MISSING:record_hash" in row["tier_blockers"]


def test_report_covers_every_market_and_fixture(tmp_path):
    store = CsvStore(tmp_path)
    store.write(
        "seasons",
        [
            {
                "season_id": "eng-pl:2026-27",
                "competition_id": "eng-pl",
                "season_name": "2026-27",
                "is_current": "true",
            }
        ],
    )
    store.write(
        "teams",
        [{"team_id": "home", "name": "Home"}, {"team_id": "away", "name": "Away"}],
    )
    history_fixtures = [
        _fixture(
            fixture_id=f"history-{index}",
            kickoff_date=f"2026-11-{index + 1:02d}",
            status="completed",
            record_hash=f"{index + 1:064x}",
        )
        for index in range(10)
    ]
    store.write("fixtures", [_fixture(), *history_fixtures])
    store.write(
        "results",
        [
            {
                "fixture_id": f"history-{index}",
                "home_score": "1",
                "away_score": "0",
                "result_status": "final",
            }
            for index in range(10)
        ],
    )
    store.write(
        "team_performance",
        [
            {
                "competition_id": "eng-pl",
                "season_id": "eng-pl:2026-27",
                "team_id": team,
                "matches_played": "10",
                "average_goals_for": "1.5",
                "average_goals_against": "1.0",
                "clean_sheets": "3",
                "failed_to_score": "2",
                "form_last_5": "WWWWW",
            }
            for team in ("home", "away")
        ],
    )
    store.write(
        "match_statistics",
        [
            {"fixture_id": "f1", "team_id": "home", "statistic": "corners", "value": "5"},
            {"fixture_id": "f1", "team_id": "away", "statistic": "corners", "value": "3"},
        ],
    )
    store.write(
        "fixture_field_provenance",
        [
            {
                "fixture_id": "f1",
                "field_name": "kickoff_timezone",
                "provenance_status": "VERIFIED",
                "verified_at_utc": NOW,
                "source_id": "test",
                "source_url": "https://example.invalid/provenance",
                "record_hash": "b" * 64,
            }
        ],
    )

    report = build_market_readiness_report(
        store,
        load_market_requirements(CONTRACT),
        generated_at_utc=NOW,
        freshness_hours=168,
    )
    assert report["summary"]["fixtures"] == 11
    assert report["summary"]["markets"] == 6
    assert report["summary"]["by_market"]["match_outcome"]["ready"] == 1
    assert report["summary"]["by_market"]["corners"]["ready"] == 0
    target = next(
        row
        for row in report["assessments"]
        if row["fixture_id"] == "f1" and row["market_id"] == "match_outcome"
    )
    assert target["status"] == "FULL_READY"
    assert target["cutoff_utc"] == CUTOFF_UTC
