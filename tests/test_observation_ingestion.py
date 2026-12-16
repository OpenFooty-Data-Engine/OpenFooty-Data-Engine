from __future__ import annotations

import json

from openfooty.completion_queue import build_completion_queue
from openfooty.csv_store import CsvStore
from openfooty.observation_ingestion import ingest_observation_paths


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


def test_real_provider_report_shapes_are_ingested_and_matched(tmp_path):
    quarantine = tmp_path / "quarantine"
    quarantine.mkdir()
    (quarantine / "qualification.json").write_text(json.dumps({
        "generated_at_utc": "2026-11-28T00:00:00Z",
        "providers": {"datasportsapi": {"records": [{
            "provider": "datasportsapi",
            "provider_event_id": "235430",
            "competition_name": "Premier League",
            "provider_season_id": "2026-27",
            "home_team": "Nottingham Forest",
            "away_team": "Chelsea",
            "kickoff_utc": "2026-11-27T20:00:00Z",
            "lifecycle_raw": "Finished",
            "home_score": 2,
            "away_score": 1,
        }]}},
    }), encoding="utf-8")
    (quarantine / "goal.json").write_text(json.dumps({
        "generated_at_utc": "2026-11-28T00:00:00Z",
        "fixture_observations": [{
            "provider": "goal_api",
            "provider_fixture_id": "goal-1",
            "target_competition_name": "Premier League",
            "target_season_id": "2026-27",
            "home_team_name": "Nottingham Forest",
            "away_team_name": "Chelsea",
            "kickoff_utc": "2026-11-27T20:00:00Z",
            "status_raw": "finished",
            "venue": "City Ground",
        }],
    }), encoding="utf-8")
    (quarantine / "api-ninjas.json").write_text(json.dumps({
        "generated_at_utc": "2026-11-28T00:00:00Z",
        "api_ninjas": {"observations": [{
            "game_id": "ninja-1",
            "league": "Premier League",
            "home_team": "Nottingham Forest",
            "away_team": "Chelsea",
            "start_time": "2026-11-27T20:00:00Z",
            "status": "finished",
        }]},
    }), encoding="utf-8")

    store = _store(tmp_path)
    report = ingest_observation_paths(store, [quarantine])
    assert report["summary"]["observations_accepted"] == 3
    assert report["summary"]["missing_source_url"] == 0
    assert store.read("source_observations")

    queue = build_completion_queue(
        store,
        generated_at_utc="2026-11-29T00:00:00Z",
        observation_paths=[quarantine],
    )
    items = {
        (item["dataset"], item["entity_key"], item["field_name"]): item
        for item in queue["items"]
    }
    score = items[("results", "f1", "home_score")]
    assert score["state"] == "MISSING"
    assert score["observed_values"] == ["2"]
    assert queue["summary"]["external_observation_match"]["matched"] >= 3
    assert queue["summary"]["external_observation_match"]["unmatched"] == 0


def test_report_digest_covers_generated_time_failures_and_dry_run():
    from openfooty.observation_ingestion import build_ingestion_report

    first = build_ingestion_report([], [], written_rows=0, generated_at_utc="2026-12-01T00:00:00Z")
    second = build_ingestion_report([], [], written_rows=0, generated_at_utc="2026-12-02T00:00:00Z")
    dry = build_ingestion_report(
        [], [], written_rows=0, generated_at_utc="2026-12-01T00:00:00Z", dry_run=True
    )
    failed = build_ingestion_report(
        [], [{"path": "x", "reason": "bad"}], written_rows=0,
        generated_at_utc="2026-12-01T00:00:00Z",
    )
    assert len({first["report_sha256"], second["report_sha256"], dry["report_sha256"], failed["report_sha256"]}) == 4
