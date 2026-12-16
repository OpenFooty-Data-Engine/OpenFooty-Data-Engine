from __future__ import annotations

import json

from openfooty.completion_queue import build_completion_queue
from openfooty.csv_store import CsvStore
from openfooty.observation_contract import normalize_observation


def _store(tmp_path) -> CsvStore:
    store = CsvStore(tmp_path)
    store.write("seasons", [{
        "season_id": "eng-pl:2026-27",
        "competition_id": "eng-pl",
        "season_name": "2026-27",
        "is_current": "true",
    }])
    store.write("teams", [
        {"team_id": "t-home", "name": "Nottingham Forest"},
        {"team_id": "t-away", "name": "Chelsea"},
    ])
    store.write("fixtures", [{
        "fixture_id": "f1",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": "t-home",
        "away_team_id": "t-away",
        "kickoff_date": "2026-11-27",
        "kickoff_time_local": "20:00",
        "kickoff_timezone": "",
        "status": "",
        "venue": "",
        "round": "1",
    }])
    store.write("results", [{
        "fixture_id": "f1",
        "home_score": "",
        "away_score": "",
        "half_time_home_score": "",
        "half_time_away_score": "",
        "result_status": "",
    }])
    return store


def _observation(**overrides):
    record = {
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
    record.update(overrides)
    return normalize_observation(
        record,
        retrieved_at_utc="2026-11-28T00:00:00Z",
        source_url="https://datasportsapi.com/docs/fixtures/list/",
    )


def test_external_observations_are_matched_to_canonical_fixtures(tmp_path):
    queue = build_completion_queue(
        _store(tmp_path),
        generated_at_utc="2026-11-29T00:00:00Z",
        observations=[_observation()],
    )
    items = {
        (item["dataset"], item["entity_key"], item["field_name"]): item
        for item in queue["items"]
    }
    status = items[("fixtures", "f1", "status")]
    assert status["state"] == "MISSING"
    assert status["observed_values"] == ["completed"]
    assert status["source_id"] == "datasportsapi"
    assert queue["summary"]["external_observation_match"]["matched"] == 1

    score = items[("results", "f1", "home_score")]
    assert score["observed_values"] == ["2"]
    assert queue["summary"]["external_observation_match"]["unmatched"] == 0


def test_provider_conflict_with_canonical_value_is_reported(tmp_path):
    store = _store(tmp_path)
    fixtures = store.read("fixtures")
    fixtures[0]["status"] = "scheduled"
    store.write("fixtures", fixtures)

    queue = build_completion_queue(
        store,
        generated_at_utc="2026-11-29T00:00:00Z",
        observations=[_observation()],
    )
    status_items = [
        item for item in queue["items"]
        if (item["dataset"], item["entity_key"], item["field_name"])
        == ("fixtures", "f1", "status")
    ]
    assert len(status_items) == 1
    assert status_items[0]["state"] == "CONFLICTING"
    assert status_items[0]["observed_values"] == ["completed", "scheduled"]
    assert status_items[0]["source_id"] == "canonical,datasportsapi"


def test_unmatched_observations_are_counted_not_silently_dropped(tmp_path):
    queue = build_completion_queue(
        _store(tmp_path),
        generated_at_utc="2026-11-29T00:00:00Z",
        observations=[_observation(home_team="Arsenal", away_team="Chelsea")],
    )
    assert queue["summary"]["external_observation_match"]["unmatched"] == 1
    assert queue["summary"]["external_observation_match"]["matched"] == 0


def test_queue_accepts_quarantine_files(tmp_path):
    report = tmp_path / "report.json"
    report.write_text(json.dumps({
        "generated_at_utc": "2026-11-28T00:00:00Z",
        "source_url": "https://datasportsapi.com/docs/fixtures/list/",
        "providers": {"datasportsapi": {"records": [{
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
        }]}},
    }), encoding="utf-8")

    queue = build_completion_queue(
        _store(tmp_path),
        generated_at_utc="2026-11-29T00:00:00Z",
        observation_paths=[report],
    )
    assert queue["summary"]["external_observation_inputs"] == 1
    assert queue["summary"]["external_observation_match"]["matched"] == 1
