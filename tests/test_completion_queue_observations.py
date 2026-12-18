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


def test_reviewed_aliases_apply_to_canonical_team_names_too(tmp_path):
    store = _store(tmp_path)
    teams = store.read("teams")
    teams[0]["name"] = "Nottingham Forest FC"
    store.write("teams", teams)
    aliases = tmp_path / "aliases.json"
    aliases.write_text(json.dumps({"aliases": [{
        "provider_name": "Nottingham Forest FC",
        "canonical_display_name": "Nottingham Forest",
    }]}), encoding="utf-8")

    queue = build_completion_queue(
        store,
        generated_at_utc="2026-11-29T00:00:00Z",
        observations=[_observation(home_team="Nottingham Forest")],
        team_alias_path=aliases,
    )
    assert queue["summary"]["external_observation_match"]["matched"] == 1


def test_unique_adjacent_date_match_is_reported_as_a_date_shift(tmp_path):
    queue = build_completion_queue(
        _store(tmp_path),
        generated_at_utc="2026-11-29T00:00:00Z",
        observations=[_observation(kickoff_utc="2026-11-28T20:00:00Z")],
    )
    assert queue["summary"]["external_observation_match"]["matched"] == 1
    assert queue["summary"]["external_observation_match"]["date_shifted"] == 1


def test_unknown_canonical_status_is_missing_not_conflicting(tmp_path):
    store = _store(tmp_path)
    fixtures = store.read("fixtures")
    fixtures[0]["status"] = "unknown"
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
    assert status_items[0]["state"] == "MISSING"
    assert status_items[0]["observed_values"] == ["completed"]


def test_conflict_item_context_uses_its_own_fixture(tmp_path):
    store = _store(tmp_path)
    fixtures = store.read("fixtures")
    fixtures.append({
        **fixtures[0],
        "fixture_id": "f2",
        "home_team_id": "t-away",
        "away_team_id": "t-home",
        "kickoff_date": "2026-11-28",
    })
    fixtures[0]["status"] = "scheduled"
    fixtures[1]["status"] = "scheduled"
    store.write("fixtures", fixtures)
    observations = [
        _observation(),
        _observation(
            provider_event_id="235431",
            home_team="Chelsea",
            away_team="Nottingham Forest",
            kickoff_utc="2026-11-28T20:00:00Z",
            home_score=1,
            away_score=2,
        ),
    ]

    queue = build_completion_queue(
        store,
        generated_at_utc="2026-11-29T00:00:00Z",
        observations=observations,
    )
    conflicts = [item for item in queue["items"] if item["state"] == "CONFLICTING"]
    assert conflicts
    for item in conflicts:
        assert item["entity"]["fixture_id"] == item["entity_key"]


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


def test_observation_source_hint_preserves_provider_identity(tmp_path):
    raw = tmp_path / "quarantine" / "football-charts" / "raw"
    raw.mkdir(parents=True)
    (raw / "premier.json").write_text(json.dumps({
        "matches": [{
            "id": "fc-1",
            "league": "Premier League",
            "home_team": "Nottingham Forest",
            "away_team": "Chelsea",
            "match_date": "2026-11-27",
            "time": "20:00",
            "status": "scheduled",
        }]
    }), encoding="utf-8")

    queue = build_completion_queue(
        _store(tmp_path),
        generated_at_utc="2026-11-29T00:00:00Z",
        observation_paths=[("football-charts-free-api", raw.parent.parent)],
    )
    items = {
        (item["dataset"], item["entity_key"], item["field_name"]): item
        for item in queue["items"]
    }
    status = items[("fixtures", "f1", "status")]
    assert status["observed_values"] == ["scheduled"]
    assert status["source_id"] == "football-charts-free-api"
    assert ("fixtures", "f1", "kickoff_time_local") not in items or (
        items[("fixtures", "f1", "kickoff_time_local")]["observed_values"] == []
    )


def test_historical_football_charts_local_rows_are_ignored(tmp_path):
    store = _store(tmp_path)
    fixtures = store.read("fixtures")
    fixtures[0]["kickoff_time_local"] = ""
    store.write("fixtures", fixtures)
    observation = normalize_observation(
        {
            "provider": "football-charts-free-api",
            "id": "fc-legacy",
            "league": "Premier League",
            "home_team": "Nottingham Forest",
            "away_team": "Chelsea",
            "match_date": "2026-11-27",
            "kickoff_time_local": "20:00",
        },
        retrieved_at_utc="2026-11-28T00:00:00Z",
        source_url="https://www.football-charts.com/",
    )
    queue = build_completion_queue(
        store,
        generated_at_utc="2026-11-29T00:00:00Z",
        observations=[observation],
    )
    local_items = [
        item for item in queue["items"]
        if (item["dataset"], item["entity_key"], item["field_name"])
        == ("fixtures", "f1", "kickoff_time_local")
    ]
    assert local_items
    assert local_items[0]["observed_values"] == []


def test_shared_ledger_observations_reach_the_queue(tmp_path):
    store = _store(tmp_path)
    store.write("source_observations", [
        {
            "observation_id": f"fd-{index}",
            "dataset": "fixtures",
            "entity_key": "football-data-org:match:564698",
            "field_name": field_name,
            "observed_value": value,
            "source_id": "football-data-org",
            "source_url": "https://api.football-data.org/v4/matches?dateFrom=2026-11-27",
            "retrieved_at_utc": "2026-11-28T00:00:00Z",
        }
        for index, (field_name, value) in enumerate((
            ("competition_id", "eng-pl"),
            ("home_team", "Nottingham Forest"),
            ("away_team", "Chelsea"),
            ("kickoff_date", "2026-11-27"),
            ("venue", "City Ground"),
            ("home_score", "3"),
            ("away_score", "1"),
            ("result_status", "completed"),
        ))
    ])

    queue = build_completion_queue(store, generated_at_utc="2026-11-29T00:00:00Z")

    items = {
        (item["dataset"], item["entity_key"], item["field_name"]): item
        for item in queue["items"]
    }
    venue = items[("fixtures", "f1", "venue")]
    assert venue["observed_values"] == ["City Ground"]
    assert venue["source_id"] == "football-data-org"
    score = items[("results", "f1", "home_score")]
    assert score["observed_values"] == ["3"]
    assert queue["summary"]["ledger_observation_inputs"] == 1


def test_derived_utc_conflict_is_still_reported(tmp_path):
    store = _store(tmp_path)
    store.write("fixtures", [{
        "fixture_id": "f1",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": "t-home",
        "away_team_id": "t-away",
        "kickoff_date": "2026-11-27",
        "kickoff_time_local": "20:00",
        "kickoff_timezone": "Europe/London",
        "status": "",
        "venue": "",
        "round": "1",
    }])
    queue = build_completion_queue(
        store,
        generated_at_utc="2026-11-29T00:00:00Z",
        observations=[_observation(kickoff_utc="2026-11-27T21:00:00Z")],
    )
    items = {
        (item["dataset"], item["entity_key"], item["field_name"]): item
        for item in queue["items"]
    }
    conflict = items[("fixtures", "f1", "kickoff_time_local")]
    assert conflict["state"] == "CONFLICTING"
    assert conflict["observed_values"] == ["20:00", "21:00"]


def test_missing_result_row_is_queued_from_provider_observation(tmp_path):
    store = _store(tmp_path)
    store.write("results", [])

    queue = build_completion_queue(
        store,
        generated_at_utc="2026-11-29T00:00:00Z",
        observations=[_observation()],
    )
    items = {
        (item["dataset"], item["entity_key"], item["field_name"]): item
        for item in queue["items"]
    }

    score = items[("results", "f1", "home_score")]
    assert score["state"] == "MISSING"
    assert score["observed_values"] == ["2"]
    assert score["source_id"] == "datasportsapi"
    assert queue["summary"]["current_season_results"] == 0


def test_short_provider_names_match_canonical_teams_by_token_prefix(tmp_path):
    store = _store(tmp_path)
    teams = store.read("teams")
    teams[0]["name"] = "Hull City AFC"
    teams[1]["name"] = "Manchester United FC"
    store.write("teams", teams)

    queue = build_completion_queue(
        store,
        generated_at_utc="2026-11-29T00:00:00Z",
        observations=[_observation(home_team="Hull", away_team="Man United")],
    )
    items = {
        (item["dataset"], item["entity_key"], item["field_name"]): item
        for item in queue["items"]
    }

    score = items[("results", "f1", "home_score")]
    assert score["state"] == "MISSING"
    assert score["observed_values"] == ["2"]
    assert score["source_id"] == "datasportsapi"
    assert queue["summary"]["external_observation_match"]["fuzzy_matched"] == 1
