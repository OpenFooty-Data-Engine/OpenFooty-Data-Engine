import csv
import json
from pathlib import Path

from openfooty.csv_store import CsvStore
from openfooty.data_pipeline_consistency import canonical_counts
from openfooty.quarantine_provider_ingestion import ingest


def _base_store(root: Path) -> CsvStore:
    store = CsvStore(root)
    store.write("teams", [
        {"team_id": "t1", "name": "Arsenal FC"},
        {"team_id": "t2", "name": "Chelsea FC"},
        {"team_id": "t3", "name": "Tottenham Hotspur FC"},
    ])
    store.write("fixtures", [
        {
            "fixture_id": "f1", "competition_id": "eng-premier-league",
            "season_id": "eng-premier-league:2026-27", "home_team_id": "t1",
            "away_team_id": "t2", "kickoff_date": "2026-12-19",
            "kickoff_time_local": "15:00", "kickoff_timezone": "UTC",
            "status": "scheduled",
        },
        {
            "fixture_id": "f2", "competition_id": "eng-premier-league",
            "season_id": "eng-premier-league:2026-27", "home_team_id": "t1",
            "away_team_id": "t3", "kickoff_date": "2026-12-21",
            "kickoff_time_local": "15:00", "kickoff_timezone": "UTC",
            "status": "scheduled",
        },
    ])
    return store


def _write_json(path: Path, payload) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_api_ninjas_snapshot_promotes_fixture_and_keeps_premium_nulls(tmp_path):
    data = tmp_path / "data"
    _base_store(data)
    artifact = tmp_path / "artifact"
    _write_json(artifact / "api_ninjas_daily_snapshot.json", {
        "generated_at_utc": "2026-12-19T09:00:00Z",
        "api_ninjas": {"observations": [{
            "game_id": "epl-1", "league": "epl", "home_team": "Arsenal",
            "away_team": "Chelsea", "home_team_id": "soccer-arsenal",
            "away_team_id": "soccer-chelsea", "start_time": "2026-12-19T15:00:00Z",
            "status": "scheduled", "raw_provider_row": {
                "season_label": "2026-27", "venue": {"name": "Emirates"},
                "round": "17", "home_score": "premium", "away_score": "premium",
            },
        }]},
    })
    report = ingest("api-ninjas", artifact, data, data)
    assert report["updated_fixture_count"] == 1
    assert report["matched_observation_count"] == 1
    rows = list(csv.DictReader((data / "fixtures.csv").open()))
    fixture = next(row for row in rows if row["fixture_id"] == "f1")
    assert fixture["venue"] == "Emirates"
    assert not (data / "results.csv").exists() or not (data / "results.csv").read_text().strip().splitlines()[1:]


def test_goal_api_report_promotes_fixture(tmp_path):
    data = tmp_path / "data"
    _base_store(data)
    artifact = tmp_path / "artifact"
    _write_json(artifact / "report.json", {
        "fixture_observations": [{
            "target_competition_id": "eng-premier-league",
            "target_season_id": "eng-premier-league:2026-27",
            "provider_fixture_id": "goal-1", "home_team_name": "Arsenal",
            "away_team_name": "Chelsea", "home_team_id": "h", "away_team_id": "a",
            "kickoff_utc": "2026-12-19T15:00:00Z", "status_raw": "SCHEDULED",
            "source_url": "https://api.goal-api.com/v1/fixtures/date/2026-12-19",
            "retrieved_at_utc": "2026-12-19T09:00:00Z",
        }],
    })
    report = ingest("goal-api", artifact, data, data)
    assert report["matched_observation_count"] == 1
    assert report["rows_written"] == 0


def test_football_charts_only_promotes_exact_matches(tmp_path):
    data = tmp_path / "data"
    _base_store(data)
    artifact = tmp_path / "artifact"
    _write_json(artifact / "football-charts-results/raw/premier.json", {
        "league": "premier", "season": "2026-2027",
        "source_url": "https://api.football-charts.com/api/v1/premier/results",
        "matches": [
            {"id": 1, "homeTeam": "Arsenal", "awayTeam": "Chelsea",
             "score": "2:1", "ht_result": "1:0", "kickoff_utc": "2026-12-19T15:00:00Z"},
            {"id": 2, "homeTeam": "Unknown", "awayTeam": "Other",
             "score": "1:0", "kickoff_utc": "2026-12-20T15:00:00Z"},
        ],
    })
    report = ingest("football-charts-free-api", artifact, data, data)
    assert report["results_written"] == 1
    assert report["created_fixture_count"] == 0
    assert report["unmatched_count"] == 1
    results = list(csv.DictReader((data / "results.csv").open()))
    assert results[0]["fixture_id"] == "f1"
    assert results[0]["home_score"] == "2"


def test_sportsapipro_statistics_are_promoted(tmp_path):
    data = tmp_path / "data"
    _base_store(data)
    artifact = tmp_path / "artifact"
    _write_json(artifact / "sportsapipro_statistics.json", {
        "generated_at_utc": "2026-12-19T09:00:00Z", "season": "2026/27",
        "observations": [{
            "competition_id": "eng-premier-league", "kickoff_utc": "2026-12-19T15:00:00Z",
            "home_team": "Arsenal", "away_team": "Chelsea", "home_team_id": "1",
            "away_team_id": "2", "home_goals": 2, "away_goals": 1,
            "metrics": [{"statistic": "shots", "home_value": 12, "away_value": 8, "unit": "count"}],
        }],
    })
    report = ingest("sportsapipro", artifact, data, data)
    assert report["statistics_written"] == 2
    stats = list(csv.DictReader((data / "match_statistics.csv").open()))
    assert {(row["team_id"], row["value"]) for row in stats} == {("t1", "12"), ("t2", "8")}


def test_premier_league_statistics_are_promoted(tmp_path):
    data = tmp_path / "data"
    _base_store(data)
    artifact = tmp_path / "artifact"
    _write_json(artifact / "fixtures.json", [{
        "provider_event_id": "129068", "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27", "home_team": {"id": "1", "name": "Arsenal"},
        "away_team": {"id": "2", "name": "Chelsea"}, "kickoff_utc": "2026-12-19T15:00:00Z",
        "home_score": "2", "away_score": "1", "status": "Finished",
        "source_url": "https://footballapi.pulselive.com/football/fixtures",
        "retrieved_at_utc": "2026-12-19T09:00:00Z",
    }])
    _write_json(artifact / "statistics.json", [{
        "provider_event_id": "129068", "competition_id": "eng-pl",
        "teams": [{"team_id": "1", "team_name": "Arsenal", "metrics": {"shots": {"value": "12", "unit": "count"}}}],
        "source_url": "https://footballapi.pulselive.com/football/stats/match/129068",
        "retrieved_at_utc": "2026-12-19T09:00:00Z",
    }])
    report = ingest("premier-league-pulselive", artifact, data, data)
    assert report["statistics_written"] == 1


def test_football_data_co_uk_observation_promotes_result(tmp_path):
    data = tmp_path / "data"
    _base_store(data)
    artifact = tmp_path / "artifact"
    _write_json(artifact / "football_data_co_uk_observations.json", [{
        "source_record_id": "E0:2026-12-19:arsenal:chelsea",
        "competition_id": "eng-pl", "home_team": "Arsenal", "away_team": "Chelsea",
        "kickoff_date": "2026-12-19", "home_score": "2", "away_score": "1",
        "result_status": "completed", "source_url": "https://www.football-data.co.uk/mmz4281/2627/E0.csv",
        "retrieved_at_utc": "2026-12-19T09:00:00Z",
    }])
    report = ingest("football-data-co-uk", artifact, data, data)
    assert report["results_written"] == 1
    assert report["created_fixture_count"] == 0


def test_fpl_snapshot_writes_availability_and_team_aggregate(tmp_path):
    data = tmp_path / "data"
    _base_store(data)
    artifact = tmp_path / "artifact"
    _write_json(artifact / "fpl_availability_snapshot.json", {
        "snapshot_id": "2026-12-19T01:00:00Z", "retrieved_at_utc": "2026-12-19T01:00:00Z",
        "players": [
            {"element_id": 1, "team_id": 1, "status": "a", "element_type": 1},
            {"element_id": 2, "team_id": 2, "status": "i", "element_type": 3},
        ],
        "team_summaries": [
            {"team_id": 1, "team_name": "Arsenal", "player_records": 1, "status_counts": {"a": 1}},
            {"team_id": 2, "team_name": "Spurs", "player_records": 1, "status_counts": {"i": 1}},
        ],
    })
    report = ingest("fpl", artifact, data, data)
    assert report["rows_written"] == 4
    availability = list(csv.DictReader((data / "availability.csv").open()))
    assert {row["availability"] for row in availability} == {"available", "unavailable"}
    assert all(row["fixture_id"] for row in availability)
    teams = list(csv.DictReader((data / "team_availability.csv").open()))
    assert {row["team_id"] for row in teams} == {"t1", "t3"}
    assert canonical_counts(data)["team_availability"]["fpl"] == 2


def test_canonical_competition_prefers_populated_coverage_alias():
    from openfooty.quarantine_provider_ingestion import _canonical_competition_id

    assert _canonical_competition_id("eng-premier-league", {"eng-pl": 380}) == "eng-pl"
    assert _canonical_competition_id("eng-premier-league", {}) == "eng-premier-league"


def test_season_uses_selected_canonical_competition_id():
    from openfooty.quarantine_provider_ingestion import _season

    assert _season("eng-pl", "eng-premier-league:2026-27") == "eng-pl:2026-27"
    assert _season("eng-premier-league", "2026/27") == "eng-premier-league:2026-27"
