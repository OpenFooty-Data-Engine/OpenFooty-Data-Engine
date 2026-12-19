from __future__ import annotations

import json
from pathlib import Path

from openfooty.cornerflick_statistics_ingestion import ingest_cornerflick_statistics
from openfooty.csv_store import CsvStore

COMPETITION_ID = "it-serie-a"
SEASON_ID = f"{COMPETITION_ID}:2026-27"


def _store(tmp_path: Path) -> CsvStore:
    store = CsvStore(tmp_path / "data")
    store.write("seasons", [{
        "season_id": SEASON_ID,
        "competition_id": COMPETITION_ID,
        "season_name": "2026-27",
        "is_current": "true",
    }])
    store.write("teams", [
        {"team_id": "t-lecce", "name": "US Lecce"},
        {"team_id": "t-inter", "name": "FC Internazionale Milano"},
    ])
    store.write("fixtures", [{
        "fixture_id": "f1",
        "competition_id": COMPETITION_ID,
        "season_id": SEASON_ID,
        "home_team_id": "t-lecce",
        "away_team_id": "t-inter",
        "kickoff_date": "2026-12-18",
        "kickoff_time_local": "20:45",
        "kickoff_timezone": "Europe/Rome",
        "status": "completed",
        "venue": "Stadio Via del Mare",
        "round": "16",
    }])
    store.write("results", [{
        "fixture_id": "f1",
        "home_score": "1",
        "away_score": "5",
        "half_time_home_score": "0",
        "half_time_away_score": "2",
        "result_status": "final",
    }])
    return store


def _observation(
    *,
    home_team: str = "Lecce",
    away_team: str = "Inter",
    home_goals: int = 1,
    away_goals: int = 5,
) -> dict:
    return {
        "source_id": "cornerflick",
        "source_record_id": "cornerflick:match:lecce-vs-inter-serie-a-2026-12-18",
        "competition_id": COMPETITION_ID,
        "season_id": SEASON_ID,
        "kickoff_utc": "2026-12-18T19:45:00+00:00",
        "status": "finished",
        "home_team": home_team,
        "away_team": away_team,
        "home_goals": home_goals,
        "away_goals": away_goals,
        "source_url": "https://cornerflick.com/football/serie-a/matches/lecce-vs-inter-serie-a-2026-12-18",
        "source_retrieved_at_utc": "2026-12-19T08:50:50Z",
        "statistics": [
            {"metric": "ballPossession", "source_metric": "Possession", "home": "32", "away": "68", "unit": "percent", "period": "full_time"},
            {"metric": "totalShotsOnGoal", "source_metric": "Shots", "home": "18", "away": "8", "unit": "count", "period": "full_time"},
            {"metric": "expectedGoals", "source_metric": "xG", "home": "1.72", "away": "1.91", "unit": "decimal", "period": "full_time"},
        ],
    }


def _write_export(tmp_path: Path, observations: list[dict]) -> Path:
    path = tmp_path / "cornerflick_statistics.json"
    path.write_text(json.dumps({
        "schema_version": 2,
        "source_id": "cornerflick",
        "observations": observations,
    }), encoding="utf-8")
    return path


def test_exact_fixture_match_writes_provenanced_statistics(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "openfooty.cornerflick_statistics_ingestion.source_control.require_source_operation",
        lambda source, operation: None,
    )
    store = _store(tmp_path)
    report = ingest_cornerflick_statistics(store, _write_export(tmp_path, [_observation()]))
    assert report["rows_written"] == 6
    assert report["unmatched_count"] == 0
    assert report["conflict_count"] == 0
    rows = store.read("match_statistics")
    assert {(row["team_id"], row["statistic"], row["value"], row["unit"]) for row in rows} == {
        ("t-lecce", "ballPossession", "32", "percent"),
        ("t-lecce", "totalShotsOnGoal", "18", "count"),
        ("t-lecce", "expectedGoals", "1.72", "decimal"),
        ("t-inter", "ballPossession", "68", "percent"),
        ("t-inter", "totalShotsOnGoal", "8", "count"),
        ("t-inter", "expectedGoals", "1.91", "decimal"),
    }
    assert all(row["source_id"] == "cornerflick" for row in rows)
    assert all(row["parser_version"] == "cornerflick-canonical-statistics-v1" for row in rows)
    assert all(row["source_url"].startswith("https://cornerflick.com/") for row in rows)
    assert all(row["record_hash"] for row in rows)
    assert report["identity_matches"][0]["home_rule"] == "normalized_club_name"
    assert report["identity_matches"][0]["away_rule"] == "reviewed_alias"


def test_team_alias_row_can_match_a_short_name(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "openfooty.cornerflick_statistics_ingestion.source_control.require_source_operation",
        lambda source, operation: None,
    )
    store = _store(tmp_path)
    store.write("team_aliases", [{
        "team_id": "t-inter",
        "source_team_id": "",
        "source_team_name": "Inter Milan",
        "alias": "Inter Milan",
        "competition_id": COMPETITION_ID,
        "season_id": SEASON_ID,
        "source_id": "cornerflick",
    }])
    observation = _observation(away_team="Inter Milan")
    report = ingest_cornerflick_statistics(store, _write_export(tmp_path, [observation]))
    assert report["rows_written"] == 6
    assert report["identity_matches"][0]["away_rule"] == "reviewed_alias"


def test_score_conflict_blocks_statistics_promotion(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "openfooty.cornerflick_statistics_ingestion.source_control.require_source_operation",
        lambda source, operation: None,
    )
    store = _store(tmp_path)
    report = ingest_cornerflick_statistics(
        store, _write_export(tmp_path, [_observation(home_goals=2)])
    )
    assert report["rows_written"] == 0
    assert report["score_conflict_count"] == 1
    assert store.read("match_statistics") == []


def test_unmatched_fixture_is_quarantined_without_writes(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "openfooty.cornerflick_statistics_ingestion.source_control.require_source_operation",
        lambda source, operation: None,
    )
    store = _store(tmp_path)
    report = ingest_cornerflick_statistics(
        store, _write_export(tmp_path, [_observation(home_team="Some Other Club")])
    )
    assert report["rows_written"] == 0
    assert report["unmatched_count"] == 1
    assert report["unmatched"][0]["reason"] == "no_team_identity_match"
    assert store.read("match_statistics") == []


def test_existing_canonical_statistic_conflict_is_not_overwritten(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "openfooty.cornerflick_statistics_ingestion.source_control.require_source_operation",
        lambda source, operation: None,
    )
    store = _store(tmp_path)
    store.write("match_statistics", [{
        "fixture_id": "f1", "team_id": "t-lecce", "statistic": "totalShotsOnGoal",
        "value": "9", "unit": "count", "source_id": "pitchapi",
        "source_url": "https://example.test", "retrieved_at_utc": "2026-12-15T00:00:00Z",
        "parser_version": "v1", "source_record_id": "x", "record_hash": "hash",
    }])
    report = ingest_cornerflick_statistics(store, _write_export(tmp_path, [_observation()]))
    assert report["rows_written"] == 5
    assert report["conflict_count"] == 1
    assert len(store.read("match_statistics")) == 6


def test_repeat_ingestion_is_idempotent(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "openfooty.cornerflick_statistics_ingestion.source_control.require_source_operation",
        lambda source, operation: None,
    )
    store = _store(tmp_path)
    artifact = _write_export(tmp_path, [_observation()])
    first = ingest_cornerflick_statistics(store, artifact)
    second = ingest_cornerflick_statistics(store, artifact)
    assert first["rows_written"] == 6
    assert second["rows_written"] == 0
    assert second["already_present_rows"] == 6
    assert len(store.read("match_statistics")) == 6
