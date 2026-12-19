from __future__ import annotations

import pytest

from openfooty.availability_reconstruction import (
    EVALUATION_PATH,
    LIVE_PATH,
    OBSERVED_RETRIEVAL,
    RECONSTRUCTED_KICKOFF_PLUS_LAG,
    AvailabilityReconstructionError,
    load_policy,
    resolve_availability,
)
from openfooty.prediction_evidence_package import _history_rows
from openfooty.temporal_features import _normalise_history_row

HASH = "a" * 64


def _fixture(match_id: str, kickoff: str, retrieved: str) -> dict:
    day, time = kickoff.split("T")
    return {
        "source_id": "openfootball_football_json",
        "fixture_id": match_id,
        "source_record_id": match_id,
        "record_hash": HASH,
        "competition_id": "de-bundesliga",
        "season_id": "de-bundesliga:2025-26",
        "home_team_id": "t-home",
        "away_team_id": "t-away",
        "kickoff_date": day,
        "kickoff_time_local": time[:5],
        "kickoff_timezone": "UTC",
        "status": "finished",
        "source_url": f"https://example.test/{match_id}",
        "retrieved_at_utc": retrieved,
        "parser_version": "2",
    }


def _result(match_id: str, retrieved: str) -> dict:
    return {
        "source_id": "openfootball_football_json",
        "fixture_id": match_id,
        "home_score": "1",
        "away_score": "0",
        "result_status": "final",
        "source_url": f"https://example.test/result/{match_id}",
        "retrieved_at_utc": retrieved,
        "parser_version": "1",
        "source_record_id": f"result:{match_id}",
        "record_hash": HASH,
    }


def test_policy_declares_results_and_statistics_lags():
    policy = load_policy()
    assert policy["policy_version"] == "availability-reconstruction-v1"
    assert policy["default_mode"] == OBSERVED_RETRIEVAL
    entries = {(entry["source_id"], entry["dataset"]): entry for entry in policy["entries"]}
    assert entries[("*", "results")]["lag_hours"] == 3
    assert entries[("*", "match_statistics")]["lag_hours"] == 24
    assert entries[("openfootball_football_json", "results")]["lag_hours"] == 3


def test_observed_retrieval_uses_the_source_timestamp():
    resolved = resolve_availability(
        source_id="openfootball_football_json",
        dataset="results",
        kickoff_utc="2026-10-01T14:00:00Z",
        retrieved_at_utc="2026-10-01T17:30:00Z",
        mode=OBSERVED_RETRIEVAL,
        path=LIVE_PATH,
    )
    assert resolved["availability_basis"] == OBSERVED_RETRIEVAL
    assert resolved["availability_utc"] == "2026-10-01T17:30:00Z"
    assert "reconstructed_at_utc" not in resolved


def test_reconstruction_uses_kickoff_plus_lag_and_retains_provenance():
    resolved = resolve_availability(
        source_id="openfootball_football_json",
        dataset="results",
        kickoff_utc="2026-10-01T14:00:00Z",
        retrieved_at_utc="2026-12-19T09:00:00Z",
        mode=RECONSTRUCTED_KICKOFF_PLUS_LAG,
        path=EVALUATION_PATH,
        reconstructed_at_utc="2026-12-19T10:00:00Z",
    )
    assert resolved["availability_basis"] == RECONSTRUCTED_KICKOFF_PLUS_LAG
    assert resolved["availability_utc"] == "2026-10-01T17:00:00Z"
    assert resolved["availability_policy_version"] == "availability-reconstruction-v1"
    assert resolved["availability_source"] == "openfootball_football_json"
    assert resolved["reconstructed_at_utc"] == "2026-12-19T10:00:00Z"
    assert resolved["original_retrieved_at_utc"] == "2026-12-19T09:00:00Z"
    assert resolved["applied_lag_hours"] == 3


def test_reconstruction_is_refused_on_the_live_path():
    with pytest.raises(AvailabilityReconstructionError, match="not allowed"):
        resolve_availability(
            source_id="openfootball_football_json",
            dataset="results",
            kickoff_utc="2026-10-01T14:00:00Z",
            retrieved_at_utc="2026-12-21T00:00:00Z",
            mode=RECONSTRUCTED_KICKOFF_PLUS_LAG,
            path=LIVE_PATH,
        )


def test_reconstruction_requires_the_original_retrieval_timestamp():
    with pytest.raises(AvailabilityReconstructionError, match="retrieved_at_utc"):
        resolve_availability(
            source_id="openfootball_football_json",
            dataset="results",
            kickoff_utc="2026-10-01T14:00:00Z",
            retrieved_at_utc="",
            mode=RECONSTRUCTED_KICKOFF_PLUS_LAG,
            path=EVALUATION_PATH,
        )


def test_unknown_dataset_is_refused():
    with pytest.raises(AvailabilityReconstructionError, match="no availability policy entry"):
        resolve_availability(
            source_id="openfootball_football_json",
            dataset="lineups",
            kickoff_utc="2026-10-01T14:00:00Z",
            retrieved_at_utc="2026-12-01T00:00:00Z",
            mode=RECONSTRUCTED_KICKOFF_PLUS_LAG,
            path=EVALUATION_PATH,
            reconstructed_at_utc="2026-12-19T10:00:00Z",
        )


def test_history_rows_compare_reconstructed_availability_not_retrieval():
    fixtures = [_fixture("m1", "2026-10-01T14:00:00Z", "2026-10-01T13:00:00Z")]
    results = [_result("m1", "2026-12-21T00:00:00Z")]
    rows, _missing, diagnostics = _history_rows(
        fixtures,
        results,
        ["de-bundesliga:2025-26"],
        "de-bundesliga",
        {"t-home": "home", "t-away": "away"},
        as_of_kickoff_utc="2026-12-20T14:00:00Z",
    )
    assert rows == []
    assert "history_fixture_retrieved_after_forecast_time" in diagnostics

    rows, _missing, diagnostics = _history_rows(
        fixtures,
        results,
        ["de-bundesliga:2025-26"],
        "de-bundesliga",
        {"t-home": "home", "t-away": "away"},
        as_of_kickoff_utc="2026-12-20T14:00:00Z",
        availability_mode=RECONSTRUCTED_KICKOFF_PLUS_LAG,
        availability_path=EVALUATION_PATH,
        reconstructed_at_utc="2026-12-22T10:00:00Z",
    )
    assert len(rows) == 1
    assert rows[0]["availability_basis"] == RECONSTRUCTED_KICKOFF_PLUS_LAG
    assert rows[0]["availability_utc"] == "2026-10-01T17:00:00Z"
    assert rows[0]["retrieved_at_utc"] == "2026-12-21T00:00:00Z"
    assert diagnostics == []


def test_history_rows_refuse_reconstruction_in_live_mode():
    fixtures = [_fixture("m1", "2026-10-01T14:00:00Z", "2026-10-01T13:00:00Z")]
    results = [_result("m1", "2026-12-21T00:00:00Z")]
    rows, _missing, diagnostics = _history_rows(
        fixtures,
        results,
        ["de-bundesliga:2025-26"],
        "de-bundesliga",
        {"t-home": "home", "t-away": "away"},
        as_of_kickoff_utc="2026-12-20T14:00:00Z",
        availability_mode=RECONSTRUCTED_KICKOFF_PLUS_LAG,
        availability_path=LIVE_PATH,
    )
    assert rows == []
    assert any(item.startswith("history_availability_rejected:") for item in diagnostics)


def test_temporal_features_reject_reconstructed_row_without_full_provenance():
    row = {
        "match_id": "m1",
        "source_id": "openfootball_football_json",
        "source_record_id": "m1",
        "season_id": "de-bundesliga:2025-26",
        "competition_id": "de-bundesliga",
        "home_team_id": "home",
        "away_team_id": "away",
        "record_hash": HASH,
        "source_url": "https://example.test/m1",
        "retrieved_at_utc": "2026-12-21T00:00:00Z",
        "availability_basis": RECONSTRUCTED_KICKOFF_PLUS_LAG,
        "availability_utc": "2026-10-01T17:00:00Z",
        "kickoff_utc": "2026-10-01T14:00:00Z",
        "status": "finished",
        "home_goals": "1",
        "away_goals": "0",
    }
    with pytest.raises(ValueError, match="reconstructed availability is missing"):
        _normalise_history_row(row, {"de-bundesliga:2025-26"})
