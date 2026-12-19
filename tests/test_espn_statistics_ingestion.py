from __future__ import annotations

import json
from pathlib import Path

from openfooty.adapters import espn_summaries
from openfooty.csv_store import CsvStore
from openfooty.espn_statistics_ingestion import ingest_espn_statistics

COMPETITION_ID = "eng-premier-league"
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
        {"team_id": "t-hull", "name": "Hull City"},
        {"team_id": "t-spurs", "name": "Tottenham Hotspur"},
    ])
    store.write("fixtures", [{
        "fixture_id": "f1",
        "competition_id": COMPETITION_ID,
        "season_id": SEASON_ID,
        "home_team_id": "t-hull",
        "away_team_id": "t-spurs",
        "kickoff_date": "2026-12-14",
        "kickoff_time_local": "20:00",
        "kickoff_timezone": "Europe/London",
        "status": "completed",
        "venue": "MKM Stadium",
        "round": "15",
    }])
    store.write("results", [{
        "fixture_id": "f1",
        "home_score": "2",
        "away_score": "0",
        "half_time_home_score": "1",
        "half_time_away_score": "0",
        "result_status": "completed",
    }])
    return store


def _observation(*, event_id: str = "401879205", kickoff: str = "2026-12-14T20:00:00Z", home: int = 2, away: int = 0):
    return {
        "schema_version": 1,
        "source_id": "espn",
        "source_event_id": event_id,
        "competition_slug": "eng.1",
        "season_year": 2026,
        "season_label": "2026/27",
        "kickoff_utc": kickoff,
        "home_team_id": "349",
        "home_team": "Hull City",
        "away_team_id": "367",
        "away_team": "Tottenham Hotspur",
        "home_score_raw": str(home),
        "away_score_raw": str(away),
        "home_goals": home,
        "away_goals": away,
        "score_complete": True,
        "summary_source_url": "https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/summary?event=401879205",
        "source_retrieved_at_utc": "2026-12-15T01:00:00Z",
        "team_stats_sha256": "a" * 64,
        "match_result_sha256": "b" * 64,
        "record_sha256": "c" * 64,
        "source_response_sha256": "d" * 64,
        "teams": [
            {"home_away": "home", "team_id": "349", "team_name": "Hull City",
             "metrics": {"possessionPct": 20.0, "totalShots": 11.0, "wonCorners": 5.0}},
            {"home_away": "away", "team_id": "367", "team_name": "Tottenham Hotspur",
             "metrics": {"possessionPct": 80.0, "totalShots": 21.0, "wonCorners": 12.0}},
        ],
    }


def _write_export(tmp_path: Path, observations: list[dict]) -> Path:
    path = tmp_path / "espn_statistics.json"
    path.write_text(json.dumps({
        "schema_version": 1,
        "source_id": "espn",
        "observation_count": len(observations),
        "observations": observations,
    }), encoding="utf-8")
    return path


def test_exact_fixture_match_writes_provenanced_statistics(tmp_path):
    store = _store(tmp_path)
    report = ingest_espn_statistics(store, _write_export(tmp_path, [_observation()]))
    assert report["rows_written"] == 6
    assert report["unmatched_count"] == 0
    rows = store.read("match_statistics")
    assert {(row["team_id"], row["statistic"], row["value"]) for row in rows} == {
        ("t-hull", "possessionPct", "20"),
        ("t-hull", "totalShots", "11"),
        ("t-hull", "wonCorners", "5"),
        ("t-spurs", "possessionPct", "80"),
        ("t-spurs", "totalShots", "21"),
        ("t-spurs", "wonCorners", "12"),
    }
    assert all(row["source_id"] == "espn" for row in rows)
    assert all(row["parser_version"] == "espn-canonical-statistics-v1" for row in rows)
    assert all(row["source_url"].startswith("https://site.api.espn.com/") for row in rows)
    assert all(row["record_hash"] for row in rows)


def test_reviewed_espn_team_alias_can_match_a_different_display_name(tmp_path):
    store = _store(tmp_path)
    store.write("team_aliases", [
        {"team_id": "t-hull", "source_team_id": "349", "alias": "Hull",
         "competition_id": COMPETITION_ID, "season_id": SEASON_ID,
         "source_id": "espn"},
        {"team_id": "t-spurs", "source_team_id": "367", "alias": "Spurs",
         "competition_id": COMPETITION_ID, "season_id": SEASON_ID,
         "source_id": "espn"},
    ])
    observation = _observation()
    observation["home_team"] = "Hull"
    observation["away_team"] = "Spurs"
    observation["teams"][0]["team_name"] = "Hull"
    observation["teams"][1]["team_name"] = "Spurs"
    report = ingest_espn_statistics(store, _write_export(tmp_path, [observation]))
    assert report["rows_written"] == 6
    assert report["conflict_count"] == 0


def test_unmatched_fixture_is_quarantined_without_writes(tmp_path):
    store = _store(tmp_path)
    observation = _observation()
    observation["home_team"] = "Some Other Club"
    report = ingest_espn_statistics(store, _write_export(tmp_path, [observation]))
    assert report["rows_written"] == 0
    assert report["unmatched_count"] == 1
    assert store.read("match_statistics") == []


def test_score_conflict_blocks_statistics_promotion(tmp_path):
    store = _store(tmp_path)
    report = ingest_espn_statistics(store, _write_export(tmp_path, [_observation(home=3)]))
    assert report["rows_written"] == 0
    assert report["score_conflict_count"] == 1
    assert store.read("match_statistics") == []


def test_existing_canonical_statistic_conflict_is_not_overwritten(tmp_path):
    store = _store(tmp_path)
    store.write("match_statistics", [{
        "fixture_id": "f1", "team_id": "t-hull", "statistic": "totalShots",
        "value": "9", "unit": "count", "source_id": "highlightly",
        "source_url": "https://example.test", "retrieved_at_utc": "2026-12-15T00:00:00Z",
        "parser_version": "v1", "source_record_id": "x", "record_hash": "hash",
    }])
    report = ingest_espn_statistics(store, _write_export(tmp_path, [_observation()]))
    assert report["rows_written"] == 5
    assert report["conflict_count"] == 1
    rows = store.read("match_statistics")
    assert [
        row["value"] for row in rows
        if row["statistic"] == "totalShots" and row["team_id"] == "t-hull"
    ] == ["9"]


def test_adjacent_local_date_is_accepted_only_for_unique_pair(tmp_path):
    store = _store(tmp_path)
    observation = _observation(kickoff="2026-12-15T00:30:00Z")
    report = ingest_espn_statistics(store, _write_export(tmp_path, [observation]))
    assert report["rows_written"] == 6


def test_export_reads_latest_archived_observation(tmp_path):
    archive = tmp_path / "archive"
    fixture = {
        "source_event_id": "401879205",
        "competition_slug": "eng.1",
        "season_year": 2026,
        "season_label": "2026/27",
        "kickoff_utc": "2026-12-14T20:00:00Z",
        "home_team_id": "349",
        "home_team": "Hull City",
        "away_team_id": "367",
        "away_team": "Tottenham Hotspur",
    }
    index = espn_summaries.load_archive_index(archive)
    espn_summaries.apply_observation(archive, index, fixture, _observation())
    (archive / "archive_index.json").write_text(json.dumps(index), encoding="utf-8")
    export = espn_summaries.export_observations(archive, tmp_path / "export.json")
    assert export["observation_count"] == 1
    assert export["observations"][0]["source_event_id"] == "401879205"
