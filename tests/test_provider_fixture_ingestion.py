from __future__ import annotations

import json
from pathlib import Path

from openfooty.csv_store import CsvStore
from openfooty.provider_fixture_ingestion import ingest_provider_export


def _export(**overrides):
    payload = {
        "export_version": "provider-fixture-export-v1",
        "source_id": "football-data-org",
        "create_missing_fixtures": False,
        "observations": [{
            "source_record_id": "fd-1",
            "competition_id": "eng-pl",
            "season_id": "eng-pl:2026-27",
            "competition_name": "Premier League",
            "country": "England",
            "season_name": "2026/27",
            "kickoff_date": "2026-12-20",
            "kickoff_time_local": "15:00",
            "kickoff_timezone": "UTC",
            "home_team_id": "10",
            "home_team": "Alpha FC",
            "away_team_id": "20",
            "away_team": "Beta FC",
            "status": "completed",
            "home_score": 2,
            "away_score": 1,
            "source_url": "https://example.test/matches",
            "retrieved_at_utc": "2026-12-20T18:00:00Z",
        }],
        "standings": [{
            "source_record_id": "PL:10",
            "competition_id": "eng-pl",
            "season_id": "eng-pl:2026-27",
            "team_id": "10",
            "team_name": "Alpha FC",
            "position": 1,
            "played": 1,
            "won": 1,
            "drawn": 0,
            "lost": 0,
            "goals_for": 2,
            "goals_against": 1,
            "goal_difference": 1,
            "points": 3,
            "source_url": "https://example.test/standings",
            "retrieved_at_utc": "2026-12-20T18:00:00Z",
        }],
    }
    payload.update(overrides)
    return payload


def _seed(tmp_path: Path, *, existing_result: bool = False) -> CsvStore:
    store = CsvStore(tmp_path / "processed")
    store.write("teams", [
        {"team_id": "openfootball:team:a", "name": "Alpha FC", "source_id": "openfootball_football_json"},
        {"team_id": "openfootball:team:b", "name": "Beta FC", "source_id": "openfootball_football_json"},
    ])
    store.write("fixtures", [{
        "fixture_id": "openfootball:fixture:1",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": "openfootball:team:a",
        "away_team_id": "openfootball:team:b",
        "kickoff_date": "2026-12-20",
        "status": "completed",
        "source_id": "openfootball_football_json",
    }])
    if existing_result:
        store.write("results", [{
            "fixture_id": "openfootball:fixture:1",
            "home_score": "1",
            "away_score": "0",
            "result_status": "final",
            "source_id": "openfootball_football_json",
        }])
    return store


def _write_export(tmp_path: Path, payload: dict) -> Path:
    path = tmp_path / "export.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_matches_existing_fixture_and_writes_result_and_standing(tmp_path):
    store = _seed(tmp_path)
    report = ingest_provider_export(store, _write_export(tmp_path, _export()))

    assert report["matched_observation_count"] == 1
    assert report["results_written"] == 1
    assert report["standings_written"] == 1
    assert report["conflict_count"] == 0
    assert report["rows_written"] == 2
    assert store.read("results")[0]["home_score"] == "2"
    assert store.read("standings")[0]["team_id"] == "openfootball:team:a"


def test_existing_result_is_never_overwritten(tmp_path):
    store = _seed(tmp_path, existing_result=True)
    report = ingest_provider_export(store, _write_export(tmp_path, _export()))

    assert report["results_written"] == 0
    assert report["conflict_count"] == 1
    assert report["conflicts"][0]["reason"] == "result_conflict"
    assert store.read("results")[0]["home_score"] == "1"


def test_creates_missing_fixture_team_and_season_when_authorized(tmp_path):
    store = CsvStore(tmp_path / "processed")
    payload = _export(
        create_missing_fixtures=True,
        observations=[{
            **_export()["observations"][0],
            "competition_id": "eng-pl",
            "season_id": "eng-pl:2015-16",
            "season_name": "2015/16",
            "season_start_date": "2015-08-08",
            "season_end_date": "2016-05-15",
            "home_team": "Gamma FC",
            "away_team": "Delta FC",
            "home_team_id": "30",
            "away_team_id": "40",
        }],
        standings=[],
    )
    report = ingest_provider_export(store, _write_export(tmp_path, payload))

    assert report["created_fixture_count"] == 1
    assert report["created_team_count"] == 2
    assert report["created_season_count"] == 1
    assert len(store.read("fixtures")) == 1
    assert len(store.read("results")) == 1
    assert len(store.read("teams")) == 2
    assert store.read("seasons")[0]["season_id"] == "eng-pl:2015-16"


def test_statistics_are_promoted_for_matched_fixture(tmp_path):
    store = _seed(tmp_path)
    payload = _export(statistics=[{
        "source_record_id": "fd-1",
        "team_id": "10",
        "team_name": "Alpha FC",
        "statistic": "shots",
        "value": "14",
        "unit": "count",
        "source_url": "https://example.test/events",
        "retrieved_at_utc": "2026-12-20T18:00:00Z",
    }])
    report = ingest_provider_export(store, _write_export(tmp_path, payload))

    assert report["statistics_written"] == 1
    row = store.read("match_statistics")[0]
    assert row["fixture_id"] == "openfootball:fixture:1"
    assert row["team_id"] == "openfootball:team:a"
    assert row["statistic"] == "shots"
    assert row["source_id"] == "football-data-org"


def test_unresolved_team_is_reported_not_guessed(tmp_path):
    store = _seed(tmp_path)
    payload = _export(create_missing_fixtures=False)
    payload["observations"][0]["home_team"] = "Unknown FC"
    payload["standings"] = []
    report = ingest_provider_export(store, _write_export(tmp_path, payload))

    assert report["matched_observation_count"] == 0
    assert report["unmatched_count"] == 1
    assert report["unmatched"][0]["reason"] == "unresolved_team_identity"

def test_created_team_count_does_not_inflate_on_rerun(tmp_path):
    store = CsvStore(tmp_path / "processed")
    payload = _export(
        create_missing_fixtures=True,
        observations=[{
            **_export()["observations"][0],
            "season_id": "eng-pl:2015-16",
            "season_name": "2015/16",
            "home_team": "Gamma FC",
            "away_team": "Delta FC",
            "home_team_id": "30",
            "away_team_id": "40",
        }],
        standings=[],
    )
    path = _write_export(tmp_path, payload)

    first = ingest_provider_export(store, path)
    second = ingest_provider_export(store, path)

    assert first["created_team_count"] == 2
    assert second["created_team_count"] == 0
    assert second["created_fixture_count"] == 0


def test_standing_goal_difference_difference_is_a_conflict(tmp_path):
    store = _seed(tmp_path)
    store.write("standings", [{
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "team_id": "openfootball:team:a",
        "position": "1",
        "played": "1",
        "won": "1",
        "drawn": "0",
        "lost": "0",
        "goals_for": "2",
        "goals_against": "1",
        "goal_difference": "99",
        "points": "3",
    }])
    report = ingest_provider_export(store, _write_export(tmp_path, _export()))

    assert report["standings_written"] == 0
    assert report["conflict_count"] == 1
    assert report["conflicts"][0]["reason"] == "standing_conflict"


def test_empty_score_is_treated_as_missing(tmp_path):
    store = _seed(tmp_path)
    payload = _export(standings=[])
    payload["observations"][0]["home_score"] = ""
    payload["observations"][0]["away_score"] = ""
    report = ingest_provider_export(store, _write_export(tmp_path, payload))

    assert report["matched_observation_count"] == 1
    assert report["results_written"] == 0
    assert store.read("results") == []
