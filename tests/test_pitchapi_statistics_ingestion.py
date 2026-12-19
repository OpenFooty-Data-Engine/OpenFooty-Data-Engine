from __future__ import annotations

import json

import pytest
from datetime import datetime, timezone
from pathlib import Path

from openfooty.adapters.pitchapi import _season_id, _team_metrics, collect_pitchapi_statistics
from openfooty.csv_store import CsvStore
from openfooty.pitchapi_statistics_ingestion import ingest_pitchapi_statistics

COMPETITION_ID = "eng-premier-league"
SEASON_ID = f"{COMPETITION_ID}:2026-27"


def _store(tmp_path: Path, competition_id: str = COMPETITION_ID) -> CsvStore:
    store = CsvStore(tmp_path / "data")
    store.write("seasons", [{
        "season_id": f"{competition_id}:2026-27",
        "competition_id": competition_id,
        "season_name": "2026-27",
        "is_current": "true",
    }])
    store.write("teams", [
        {"team_id": "t-hull", "name": "Hull City"},
        {"team_id": "t-spurs", "name": "Tottenham Hotspur"},
    ])
    store.write("fixtures", [{
        "fixture_id": "f1",
        "competition_id": competition_id,
        "season_id": f"{competition_id}:2026-27",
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


def _observation(
    *,
    event_id: str = "m_test",
    kickoff: str = "2026-12-14T20:00:00Z",
    home: int = 2,
    away: int = 0,
    competition_id: str = COMPETITION_ID,
) -> dict:
    return {
        "source_id": "pitchapi",
        "source_event_id": event_id,
        "competition_id": competition_id,
        "season_id": f"{competition_id}:2026-27",
        "season_label": "2026/27",
        "kickoff_utc": kickoff,
        "status": "finished",
        "home_team_id": "t_hull_pitch",
        "home_team": "Hull City",
        "away_team_id": "t_spurs_pitch",
        "away_team": "Tottenham Hotspur",
        "home_goals": home,
        "away_goals": away,
        "source_url": f"https://api.pitchapi.dev/v1/matches/{event_id}/stats",
        "source_retrieved_at_utc": "2026-12-15T01:00:00Z",
        "teams": [
            {
                "home_away": "home",
                "team_id": "t_hull_pitch",
                "team_name": "Hull City",
                "metrics": {"BallPossesion": "20", "totalShotsOnGoal": "11", "expectedGoals": "1.4"},
                "metric_units": {"BallPossesion": "percent", "totalShotsOnGoal": "count", "expectedGoals": "decimal"},
            },
            {
                "home_away": "away",
                "team_id": "t_spurs_pitch",
                "team_name": "Tottenham Hotspur",
                "metrics": {"BallPossesion": "80", "totalShotsOnGoal": "21", "expectedGoals": "2.2"},
                "metric_units": {"BallPossesion": "percent", "totalShotsOnGoal": "count", "expectedGoals": "decimal"},
            },
        ],
    }


def _write_export(tmp_path: Path, observations: list[dict]) -> Path:
    path = tmp_path / "pitchapi_statistics.json"
    path.write_text(json.dumps({
        "schema_version": 1,
        "source_id": "pitchapi",
        "observations": observations,
    }), encoding="utf-8")
    return path


def test_exact_fixture_match_writes_provenanced_statistics(tmp_path):
    store = _store(tmp_path)
    report = ingest_pitchapi_statistics(store, _write_export(tmp_path, [_observation()]))
    assert report["rows_written"] == 6
    assert report["unmatched_count"] == 0
    rows = store.read("match_statistics")
    assert {(row["team_id"], row["statistic"], row["value"], row["unit"]) for row in rows} == {
        ("t-hull", "BallPossesion", "20", "percent"),
        ("t-hull", "totalShotsOnGoal", "11", "count"),
        ("t-hull", "expectedGoals", "1.4", "decimal"),
        ("t-spurs", "BallPossesion", "80", "percent"),
        ("t-spurs", "totalShotsOnGoal", "21", "count"),
        ("t-spurs", "expectedGoals", "2.2", "decimal"),
    }
    assert all(row["source_id"] == "pitchapi" for row in rows)
    assert all(row["parser_version"] == "pitchapi-canonical-statistics-v1" for row in rows)
    assert all(row["source_url"].startswith("https://api.pitchapi.dev/") for row in rows)
    assert all(row["record_hash"] for row in rows)


def test_reviewed_pitchapi_alias_can_match_a_different_display_name(tmp_path):
    store = _store(tmp_path)
    store.write("team_aliases", [
        {"team_id": "t-hull", "source_team_id": "t_hull_pitch", "alias": "Hull",
         "competition_id": COMPETITION_ID, "season_id": SEASON_ID,
         "source_id": "pitchapi"},
        {"team_id": "t-spurs", "source_team_id": "t_spurs_pitch", "alias": "Spurs",
         "competition_id": COMPETITION_ID, "season_id": SEASON_ID,
         "source_id": "pitchapi"},
    ])
    observation = _observation()
    observation["home_team"] = "Hull"
    observation["away_team"] = "Spurs"
    report = ingest_pitchapi_statistics(store, _write_export(tmp_path, [observation]))
    assert report["rows_written"] == 6
    assert report["conflict_count"] == 0


def test_normalized_club_name_matches_without_a_reviewed_alias(tmp_path):
    store = _store(tmp_path)
    observation = _observation()
    observation["home_team"] = "Hull City FC"
    observation["away_team"] = "Tottenham Hotspur FC"
    report = ingest_pitchapi_statistics(store, _write_export(tmp_path, [observation]))
    assert report["rows_written"] == 6
    assert report["identity_matches"][0]["home_rule"] == "normalized_club_name"
    assert report["identity_matches"][0]["away_rule"] == "normalized_club_name"


def test_short_club_name_is_a_unique_normalized_subset(tmp_path):
    store = _store(tmp_path)
    observation = _observation()
    observation["home_team"] = "Hull"
    observation["away_team"] = "Tottenham Hotspur"
    report = ingest_pitchapi_statistics(store, _write_export(tmp_path, [observation]))
    assert report["rows_written"] == 6
    assert report["identity_matches"][0]["home_rule"] == "normalized_club_name"


def test_unmatched_fixture_is_quarantined_without_writes(tmp_path):
    store = _store(tmp_path)
    observation = _observation()
    observation["home_team"] = "Some Other Club"
    report = ingest_pitchapi_statistics(store, _write_export(tmp_path, [observation]))
    assert report["rows_written"] == 0
    assert report["unmatched_count"] == 1
    assert report["unmatched"][0]["reason"] == "no_team_identity_match"
    assert store.read("match_statistics") == []


def test_score_conflict_blocks_statistics_promotion(tmp_path):
    store = _store(tmp_path)
    report = ingest_pitchapi_statistics(store, _write_export(tmp_path, [_observation(home=3)]))
    assert report["rows_written"] == 0
    assert report["score_conflict_count"] == 1
    assert store.read("match_statistics") == []


def test_existing_canonical_statistic_conflict_is_not_overwritten(tmp_path):
    store = _store(tmp_path)
    store.write("match_statistics", [{
        "fixture_id": "f1", "team_id": "t-hull", "statistic": "totalShotsOnGoal",
        "value": "9", "unit": "count", "source_id": "highlightly",
        "source_url": "https://example.test", "retrieved_at_utc": "2026-12-15T00:00:00Z",
        "parser_version": "v1", "source_record_id": "x", "record_hash": "hash",
    }])
    report = ingest_pitchapi_statistics(store, _write_export(tmp_path, [_observation()]))
    assert report["rows_written"] == 5
    assert report["conflict_count"] == 1
    assert len(store.read("match_statistics")) == 6


def test_ambiguous_canonical_fixture_is_not_promoted(tmp_path):
    store = _store(tmp_path)
    fixtures = store.read("fixtures")
    fixtures.append(dict(fixtures[0], fixture_id="f2", record_hash=""))
    store.write("fixtures", fixtures)
    report = ingest_pitchapi_statistics(store, _write_export(tmp_path, [_observation()]))
    assert report["rows_written"] == 0
    assert report["ambiguous_count"] == 1


def test_collector_extracts_units_and_detects_metric_conflicts():
    payload = {
        "data": {
            "periods": [{
                "period": "All",
                "groups": [
                    {"items": [
                        {"title": "Ball possession", "key": "BallPossesion", "home": "64", "away": "36", "format_type": "integer"},
                        {"title": "Expected goals", "key": "expectedGoals", "home": "2.25", "away": "2.11", "format_type": "double"},
                        {"title": "Accurate crosses", "key": "accurate_crosses", "home": "3 (18%)", "away": "1 (14%)", "format_type": "integerWithPercentage"},
                    ]},
                    {"items": [
                        {"title": "Duplicate shots", "key": "totalShotsOnGoal", "home": "18", "away": "14", "format_type": "integer"},
                        {"title": "Duplicate shots", "key": "totalShotsOnGoal", "home": "17", "away": "14", "format_type": "integer"},
                    ]},
                ],
            }],
        },
    }
    metrics, conflicts = _team_metrics(payload)
    assert metrics["home"]["BallPossesion"] == {"value": "64", "unit": "percent"}
    assert metrics["home"]["expectedGoals"] == {"value": "2.25", "unit": "decimal"}
    assert metrics["home"]["accurate_crosses"] == {"value": "3", "unit": "count"}
    assert metrics["home"]["totalShotsOnGoal"] == {"value": "18", "unit": "count"}
    assert conflicts == [{"side": "home", "statistic": "totalShotsOnGoal", "first_value": "18", "later_value": "17"}]


def test_pitchapi_season_id_matches_canonical_label():
    assert _season_id("eng-premier-league", "2026/2027") == "eng-premier-league:2026-27"
    assert _season_id("fifa-world-cup", "2026") == "fifa-world-cup:2026"


class _FakeResponse:
    def __init__(self, payload: dict):
        self._payload = json.dumps(payload).encode("utf-8")
        self.status = 200

    def read(self):
        return self._payload

    def getcode(self):
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_collector_selects_the_most_recent_match_globally_and_writes_archive(tmp_path):
    config = tmp_path / "competitions.json"
    config.write_text(json.dumps({
        "source_id": "pitchapi",
        "season": "2026/2027",
        "leagues": [
            {"competition_id": "eng-premier-league", "league_id": "l1", "name": "Premier League"},
            {"competition_id": "de-bundesliga", "league_id": "l2", "name": "Bundesliga"},
        ],
    }), encoding="utf-8")

    def match(match_id, home, away, kickoff, home_goals, away_goals):
        return {
            "id": match_id,
            "status": "finished",
            "time_utc": kickoff,
            "home_team": {"id": f"{match_id}-h", "name": home},
            "away_team": {"id": f"{match_id}-a", "name": away},
            "score_home": home_goals,
            "score_away": away_goals,
        }

    def opener(request, timeout):
        url = request.full_url
        if "/leagues/l1/matches" in url:
            return _FakeResponse({"data": {"matches": [
                match("m1", "Hull City", "Tottenham Hotspur", "2026-12-18T20:00:00Z", 2, 0),
            ]}})
        if "/leagues/l2/matches" in url:
            return _FakeResponse({"data": {"matches": [
                match("m2", "Bayern München", "Werder Bremen", "2026-12-19T14:30:00Z", 1, 1),
            ]}})
        if "/matches/m2/stats" in url:
            return _FakeResponse({"data": {"periods": [{"period": "All", "groups": [{"items": [
                {"title": "Ball possession", "key": "BallPossesion", "home": "60", "away": "40", "format_type": "integer"},
                {"title": "Total shots", "key": "totalShots", "home": "12", "away": "8", "format_type": "integer"},
            ]}]}]}})
        raise AssertionError(f"Unexpected URL: {url}")

    report = collect_pitchapi_statistics(
        archive_dir=tmp_path / "archive",
        output_dir=tmp_path / "out",
        config_path=config,
        lookback_days=7,
        max_matches=1,
        max_requests=10,
        now=datetime(2026, 12, 19, 20, 0, tzinfo=timezone.utc),
        api_key="test-key",
        opener=opener,
        sleeper=lambda _: None,
    )
    assert report["requests_attempted"] == 3
    assert report["observation_count"] == 1
    assert report["metric_row_count"] == 4
    assert report["errors"] == []
    export = json.loads(Path(report["export_path"]).read_text(encoding="utf-8"))
    assert export["observations"][0]["source_event_id"] == "m2"
    assert export["observations"][0]["season_id"] == "de-bundesliga:2026-27"
    assert (tmp_path / "archive" / "league_l1.json").exists()
    assert (tmp_path / "archive" / "match_m2_stats.json").exists()


def test_configured_reviewed_alias_resolves_a_short_provider_name(tmp_path, monkeypatch):
    from openfooty import pitchapi_statistics_ingestion as ingestion

    config = tmp_path / "pitchapi_team_aliases.json"
    config.write_text(json.dumps({
        "schema_version": 1,
        "source_id": "pitchapi",
        "aliases": [{
            "source_team_id": "t_3CPHHF",
            "source_team": "Inter",
            "canonical_team_name": "FC Internazionale Milano",
            "competition_id": "it-serie-a",
        }],
    }), encoding="utf-8")
    monkeypatch.setattr(ingestion, "CONFIG_ALIAS_PATH", config)

    store = CsvStore(tmp_path / "data")
    season_id = "it-serie-a:2026-27"
    store.write("seasons", [{
        "season_id": season_id,
        "competition_id": "it-serie-a",
        "season_name": "2026-27",
        "is_current": "true",
    }])
    store.write("teams", [
        {"team_id": "t-inter", "name": "FC Internazionale Milano"},
        {"team_id": "t-torino", "name": "Torino FC"},
    ])
    store.write("fixtures", [{
        "fixture_id": "f-inter",
        "competition_id": "it-serie-a",
        "season_id": season_id,
        "home_team_id": "t-inter",
        "away_team_id": "t-torino",
        "kickoff_date": "2026-12-13",
        "status": "completed",
    }])
    store.write("results", [{
        "fixture_id": "f-inter",
        "home_score": "2",
        "away_score": "0",
        "result_status": "completed",
    }])
    observation = _observation()
    observation.update({
        "competition_id": "it-serie-a",
        "season_id": season_id,
        "kickoff_utc": "2026-12-13T19:45:00Z",
        "home_team_id": "t_3CPHHF",
        "home_team": "Inter",
        "away_team_id": "t_torino_pitch",
        "away_team": "Torino",
    })
    report = ingest_pitchapi_statistics(store, _write_export(tmp_path, [observation]))
    assert report["rows_written"] == 6
    assert report["identity_matches"][0]["home_rule"] == "reviewed_alias"


def test_configured_pitchapi_competitions_resolve_to_canonical_rows_with_fixtures(tmp_path):
    from openfooty.pitchapi_statistics_ingestion import validate_pitchapi_competition_map

    config = json.loads((Path(__file__).resolve().parents[1] / "config/pitchapi_competitions.json").read_text())
    competition_rows = [
        {"competition_id": league["competition_id"]}
        for league in config["leagues"]
    ]
    fixture_rows = [
        {"competition_id": league["competition_id"]}
        for league in config["leagues"]
    ]
    assert validate_pitchapi_competition_map(competition_rows, fixture_rows) == []

    fixture_rows.pop()
    errors = validate_pitchapi_competition_map(competition_rows, fixture_rows)
    assert errors
    assert "has no canonical fixtures" in errors[0]


def test_actual_pitchapi_competition_map_is_not_empty_or_stale():
    import csv
    from openfooty.pitchapi_statistics_ingestion import validate_pitchapi_competition_map

    root = Path(__file__).resolve().parents[1]
    competitions_path = root / "data" / "processed" / "competitions.csv"
    fixtures_path = root / "data" / "processed" / "fixtures.csv"
    if not competitions_path.exists() or not fixtures_path.exists():
        pytest.skip("canonical CSV snapshot is not available")
    with competitions_path.open(newline="", encoding="utf-8") as handle:
        competitions = list(csv.DictReader(handle))
    with fixtures_path.open(newline="", encoding="utf-8") as handle:
        fixtures = list(csv.DictReader(handle))
    assert validate_pitchapi_competition_map(competitions, fixtures) == []


@pytest.mark.parametrize("competition_id", ["eng-pl", "es-laliga"])
def test_premier_league_and_laliga_observations_pass_the_competition_gate(tmp_path, competition_id):
    store = _store(tmp_path, competition_id)
    report = ingest_pitchapi_statistics(
        store, _write_export(tmp_path, [_observation(competition_id=competition_id)])
    )
    assert report["rows_written"] == 6
    assert report["unmatched_count"] == 0
