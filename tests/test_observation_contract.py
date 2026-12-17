from __future__ import annotations

import json

from openfooty.csv_store import CsvStore
from openfooty.observation_contract import (
    ObservationContractError,
    load_observation_records,
    natural_fixture_key,
    normalize_observation,
    observation_rows,
    validate_observation,
)
from openfooty.observation_ingestion import ingest_observation_paths


def _record(**overrides):
    base = {
        "provider": "datasportsapi",
        "provider_event_id": "235430",
        "target_competition": "Premier League",
        "target_season_id": "2026-27",
        "home_team": "Nottingham Forest",
        "away_team": "Chelsea",
        "kickoff_utc": "2026-11-27T20:00:00Z",
        "lifecycle_raw": "Finished",
        "home_score": 2,
        "away_score": 1,
    }
    base.update(overrides)
    return base


def test_normalize_observation_maps_provider_fields_and_preserves_status():
    observation = normalize_observation(
        _record(),
        retrieved_at_utc="2026-11-28T00:00:00Z",
        source_url="https://datasportsapi.com/docs/fixtures/list/",
    )
    assert observation["source_id"] == "datasportsapi"
    assert observation["source_record_id"] == "235430"
    assert observation["competition_id"] == "Premier League"
    assert observation["home_team"] == "Nottingham Forest"
    assert observation["status"] == "completed"
    assert observation["result_status"] == "completed"
    assert observation["home_score"] == "2"
    assert observation["kickoff_utc"] == "2026-11-27T20:00:00Z"
    assert natural_fixture_key(observation) == (
        "premier league|2026-11-27|nottingham forest|chelsea"
    )


def test_observation_rows_flatten_fixture_and_result_fields():
    observation = normalize_observation(
        _record(home_team="Nottingham Forest", away_team="Chelsea"),
        retrieved_at_utc="2026-11-28T00:00:00Z",
        source_url="https://datasportsapi.com/docs/fixtures/list/",
    )
    rows = observation_rows(observation)
    fields = {(row["dataset"], row["field_name"]): row for row in rows}
    assert fields[("fixtures", "status")]["observed_value"] == "completed"
    assert fields[("results", "home_score")]["observed_value"] == "2"
    assert fields[("fixtures", "home_team")]["entity_key"].startswith("premier league|")


def test_loader_reads_provider_reports_and_raw_match_lists(tmp_path):
    report = tmp_path / "qualification_report.json"
    report.write_text(json.dumps({
        "generated_at_utc": "2026-11-28T00:00:00Z",
        "providers": {"datasportsapi": {"records": [_record()]}},
    }), encoding="utf-8")
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "premier-league.json").write_text(json.dumps({
        "matches": [{
            "slug": "forest-chelsea",
            "match_date": "2026-11-27",
            "home_team": "Nottingham Forest",
            "away_team": "Chelsea",
            "time": "20:00",
            "status": "scheduled",
        }]
    }), encoding="utf-8")

    observations, failures = load_observation_records([report, raw])
    assert not failures
    assert {row["source_id"] for row in observations} == {
        "datasportsapi", "raw",
    }
    assert all(row["retrieved_at_utc"] for row in observations)


def test_ingestion_writes_only_the_shared_ledger(tmp_path):
    report = tmp_path / "report.json"
    report.write_text(json.dumps({
        "generated_at_utc": "2026-11-28T00:00:00Z",
        "source_url": "https://datasportsapi.com/docs/fixtures/list/",
        "providers": {"datasportsapi": {"records": [_record()]}},
    }), encoding="utf-8")
    store = CsvStore(tmp_path / "data")

    result = ingest_observation_paths(store, [report])
    assert result["summary"]["observations_accepted"] == 1
    assert result["summary"]["canonical_writes"] is False
    ledger = store.read("source_observations")
    assert ledger
    assert {row["source_id"] for row in ledger} == {"datasportsapi"}
    assert not (tmp_path / "data" / "fixtures.csv").exists()
    assert not (tmp_path / "data" / "results.csv").exists()


def test_loader_accepts_a_top_level_provider_list_without_generated_at(tmp_path):
    raw = tmp_path / "api-ninjas" / "snapshot.json"
    raw.parent.mkdir()
    raw.write_text(json.dumps([{
        "id": "ninja-1",
        "league": "Premier League",
        "home_team": "Nottingham Forest",
        "away_team": "Chelsea",
        "start_time": "2026-11-27T20:00:00Z",
        "status": "finished",
    }]), encoding="utf-8")

    observations, failures = load_observation_records(
        [raw.parent], source_hint="api-ninjas"
    )
    assert not failures
    assert len(observations) == 1
    assert observations[0]["source_id"] == "api-ninjas"
    assert observations[0]["retrieved_at_utc"]
    assert observations[0]["source_url"] == "https://api-ninjas.com/api/football"


def _valid_observation():
    return normalize_observation(
        _record(),
        retrieved_at_utc="2026-11-28T00:00:00Z",
        source_url="https://datasportsapi.com/docs/fixtures/list/",
    )


def test_fail_closed_validation_rejects_bad_provenance_and_scores():
    base = _valid_observation()
    assert validate_observation(base) == []

    cases = [
        ("source_url", "http://datasportsapi.com/docs/fixtures/list/", "source_url must be an HTTPS URL"),
        ("retrieved_at_utc", "2026-11-28", "retrieved_at_utc"),
        ("source_record_hash", "not-a-hash", "source_record_hash"),
        ("home_score", "-1", "home_score"),
        ("away_score", "", "full-time scores must be supplied together"),
        ("half_time_home_score", "3", "half-time scores must be supplied together"),
        ("status", "maybe", "unknown lifecycle value"),
        ("kickoff_utc", "2026-11-27 20:00:00", "kickoff_utc"),
        ("kickoff_timezone", "Mars/Olympus", "kickoff_timezone"),
    ]
    for field, value, expected in cases:
        broken = dict(base)
        broken[field] = value
        reasons = validate_observation(broken)
        assert any(expected in reason for reason in reasons), (field, reasons)


def test_observation_rows_refuses_an_invalid_envelope():
    broken = dict(_valid_observation())
    broken["source_url"] = "ftp://example.com/report"
    try:
        observation_rows(broken)
    except ObservationContractError as exc:
        assert "source_url" in str(exc)
    else:
        raise AssertionError("invalid observation was flattened")


def test_loader_reads_non_records_lists_under_a_provider_mapping(tmp_path):
    report = tmp_path / "goal.json"
    report.write_text(json.dumps({
        "generated_at_utc": "2026-11-28T00:00:00Z",
        "providers": {"goal-api": {"fixture_observations": [{
            "provider": "goal-api",
            "provider_fixture_id": "goal-1",
            "home_team": "Nottingham Forest",
            "away_team": "Chelsea",
            "kickoff_utc": "2026-11-27T20:00:00Z",
            "status": "finished",
        }]}},
    }), encoding="utf-8")
    observations, failures = load_observation_records([report])
    assert not failures
    assert [row["source_record_id"] for row in observations] == ["goal-1"]


def test_ingestion_failure_keeps_source_path_and_url(tmp_path):
    report = tmp_path / "bad.json"
    report.write_text(json.dumps({
        "generated_at_utc": "2026-11-28T00:00:00Z",
        "source_url": "http://insecure.example/report",
        "providers": {"datasportsapi": {"records": [_record(status="maybe")]}},
    }), encoding="utf-8")
    store = CsvStore(tmp_path / "data")
    result = ingest_observation_paths(store, [report])
    failure = result["failures"][0]
    assert failure["path"] == str(report)
    assert failure["source_url"] == "http://insecure.example/report"
    assert failure["source_record_id"] == "235430"

def test_football_charts_bare_time_is_utc_not_local():
    observation = normalize_observation(
        {
            "provider": "football-charts-free-api",
            "id": "fc-1",
            "league": "Premier League",
            "home_team": "Brentford",
            "away_team": "Newcastle",
            "match_date": "2026-12-19",
            "time": "12:30",
            "status": "scheduled",
        },
        retrieved_at_utc="2026-12-16T00:00:00Z",
        source_url="https://www.football-charts.com/",
    )
    assert observation["kickoff_utc"] == "2026-12-19T12:30:00Z"
    assert observation["kickoff_time_local"] == ""


def test_explicit_local_time_survives_utc_source_semantics():
    observation = normalize_observation(
        {
            "provider": "football-charts-free-api",
            "id": "fc-2",
            "league": "Premier League",
            "home_team": "Brentford",
            "away_team": "Newcastle",
            "kickoff_date": "2026-12-19",
            "kickoff_time_local": "12:30",
            "time": "12:30",
        },
        retrieved_at_utc="2026-12-16T00:00:00Z",
        source_url="https://www.football-charts.com/",
    )
    assert observation["kickoff_utc"] == "2026-12-19T12:30:00Z"
    assert observation["kickoff_time_local"] == "12:30"


def test_load_observation_records_reads_espn_fixture_report(tmp_path):
    report = {
        "source_id": "espn",
        "generated_at_utc": "2026-12-09T04:58:54Z",
        "fixtures": [{
            "source_id": "espn",
            "source_event_id": "401883120",
            "competition_slug": "eng.1",
            "season": 2026,
            "home_team": "Arsenal",
            "away_team": "Chelsea",
            "kickoff_utc": "2026-12-20T15:00:00Z",
            "venue": "Emirates Stadium",
            "status": "scheduled",
            "source_url": "https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard?dates=20261220",
            "retrieved_at_utc": "2026-12-09T04:58:54Z",
        }],
    }
    path = tmp_path / "espn_fixtures.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    observations, failures = load_observation_records([path])
    assert failures == []
    assert len(observations) == 1
    observation = observations[0]
    assert observation["source_id"] == "espn"
    assert observation["source_record_id"] == "401883120"
    assert observation["competition_id"] == "eng.1"
    assert observation["venue"] == "Emirates Stadium"
    assert observation["status"] == "scheduled"
    assert observation["kickoff_utc"] == "2026-12-20T15:00:00Z"
    assert observation["source_url"].startswith("https://site.api.espn.com/")


def test_normalize_observation_maps_upcoming_and_prematch_to_scheduled():
    for raw in ("UPCOMING", "PreMatch"):
        observation = normalize_observation(
            _record(lifecycle_raw=raw, home_score=None, away_score=None),
            retrieved_at_utc="2026-11-28T00:00:00Z",
            source_url="https://example.test/fixtures",
        )
        assert observation["status"] == "scheduled"
