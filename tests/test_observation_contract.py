from __future__ import annotations

import json

from openfooty.csv_store import CsvStore
from openfooty.observation_contract import (
    load_observation_records,
    natural_fixture_key,
    normalize_observation,
    observation_rows,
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
