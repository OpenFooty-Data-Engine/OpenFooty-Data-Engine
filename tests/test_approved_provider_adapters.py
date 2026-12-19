from __future__ import annotations

import json
from pathlib import Path

from openfooty.adapters.football_data_org import collect as collect_football_data
from openfooty.adapters.football_data_org import normalize_match as normalize_football_data_match
from openfooty.adapters.statsbomb_open_data import collect as collect_statsbomb
from openfooty.adapters.statsbomb_open_data import event_statistics, normalize_match as normalize_statsbomb_match
from openfooty.adapters.thesportsdb import collect as collect_thesportsdb
from openfooty.adapters.thesportsdb import normalize_event as normalize_thesportsdb_event


class FakeResponse:
    def __init__(self, payload):
        self.status = 200
        self._body = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._body

    def getcode(self):
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _config(tmp_path: Path, name: str, payload: dict) -> Path:
    path = tmp_path / name
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_football_data_match_normalization_preserves_utc_and_scores():
    row = normalize_football_data_match(
        {
            "id": 99,
            "utcDate": "2026-12-20T15:00:00Z",
            "status": "FINISHED",
            "matchday": 17,
            "homeTeam": {"id": 10, "name": "Alpha FC"},
            "awayTeam": {"id": 20, "name": "Beta FC"},
            "score": {"fullTime": {"home": 2, "away": 1}, "halfTime": {"home": 1, "away": 0}},
            "season": {"startDate": "2026-08-01", "endDate": "2027-05-30"},
        },
        competition={"code": "PL", "competition_id": "eng-pl", "name": "Premier League", "country": "England"},
        season_suffix="2026-27",
        season_name="2026/27",
        source_url="https://example.test/matches",
        retrieved_at_utc="2026-12-20T18:00:00Z",
    )
    assert row["status"] == "completed"
    assert row["kickoff_date"] == "2026-12-20"
    assert row["kickoff_timezone"] == "UTC"
    assert row["home_score"] == 2
    assert row["round"] == "Matchday 17"


def test_football_data_collection_writes_export_and_raw_evidence(tmp_path):
    config = _config(tmp_path, "fd.json", {
        "source_id": "football-data-org",
        "season_start_year": 2026,
        "season_id": "2026-27",
        "season_name": "2026/27",
        "competitions": [{"code": "PL", "competition_id": "eng-pl", "name": "Premier League", "country": "England"}],
    })

    def opener(request, timeout=0):
        if "standings" in request.full_url:
            return FakeResponse({"standings": [{"type": "TOTAL", "table": [{
                "position": 1,
                "team": {"id": 10, "name": "Alpha FC"},
                "playedGames": 1, "won": 1, "draw": 0, "lost": 0,
                "goalsFor": 2, "goalsAgainst": 1, "goalDifference": 1, "points": 3,
            }]}]})
        return FakeResponse({"matches": [{
            "id": 99,
            "utcDate": "2026-12-20T15:00:00Z",
            "status": "FINISHED",
            "matchday": 17,
            "homeTeam": {"id": 10, "name": "Alpha FC"},
            "awayTeam": {"id": 20, "name": "Beta FC"},
            "score": {"fullTime": {"home": 2, "away": 1}},
            "season": {"startDate": "2026-08-01", "endDate": "2027-05-30"},
        }]})

    report = collect_football_data(
        archive_dir=tmp_path / "archive",
        export_path=tmp_path / "export.json",
        max_requests=2,
        token="test-token",
        opener=opener,
        sleeper=lambda _: None,
        config_path=config,
    )
    assert report["status"] == "COMPLETED"
    assert report["fixture_observations"] == 1
    assert report["standing_observations"] == 1
    assert report["requests_attempted"] == 2
    export = json.loads((tmp_path / "export.json").read_text())
    assert export["create_missing_fixtures"] is True
    assert len(export["observations"]) == 1
    assert len(export["standings"]) == 1
    assert list((tmp_path / "archive" / "raw").glob("*.json"))


def test_statsbomb_match_and_event_statistics_are_normalized():
    season = {
        "competition_id": "eng-pl", "season_id": "eng-pl:2015-16",
        "competition_name": "Premier League", "country": "England", "season_name": "2015/16",
    }
    row = normalize_statsbomb_match(
        {
            "match_id": 1,
            "match_date": "2015-08-08",
            "kick_off": "12:45",
            "home_team": {"home_team_id": 10, "home_team_name": "Alpha FC"},
            "away_team": {"away_team_id": 20, "away_team_name": "Beta FC"},
            "home_score": 2,
            "away_score": 1,
            "stadium": {"name": "Alpha Park"},
            "match_week": 1,
        },
        season=season,
        source_url="https://example.test/matches",
        retrieved_at_utc="2026-12-20T18:00:00Z",
        season_start_date="2015-08-08",
        season_end_date="2016-05-15",
    )
    assert row["status"] == "completed"
    assert row["kickoff_timezone"] == ""
    assert row["venue"] == "Alpha Park"

    stats = event_statistics(
        [
            {"team": {"id": 10, "name": "Alpha FC"}, "type": {"name": "Shot"}, "shot": {"outcome": {"name": "Goal"}}},
            {"team": {"id": 10, "name": "Alpha FC"}, "type": {"name": "Pass"}},
            {"team": {"id": 10, "name": "Alpha FC"}, "type": {"name": "Pass"}, "pass": {"outcome": {"name": "Incomplete"}}},
            {"team": {"id": 20, "name": "Beta FC"}, "type": {"name": "Interception"}},
        ],
        match_id="1",
        source_url="https://example.test/events",
        retrieved_at_utc="2026-12-20T18:00:00Z",
    )
    values = {(row["team_id"], row["statistic"]): row["value"] for row in stats}
    assert values[("10", "shots")] == "1"
    assert values[("10", "shots_on_target")] == "1"
    assert values[("10", "passes")] == "2"
    assert values[("10", "accurate_passes")] == "1"
    assert values[("20", "interceptions")] == "1"


def test_statsbomb_collection_writes_fixture_and_statistics_export(tmp_path):
    config = _config(tmp_path, "sb.json", {
        "source_id": "statsbomb",
        "snapshot_commit": "abc123",
        "seasons": [{
            "statsbomb_competition_id": 2,
            "statsbomb_season_id": 27,
            "competition_id": "eng-pl",
            "competition_name": "Premier League",
            "country": "England",
            "season_id": "eng-pl:2015-16",
            "season_name": "2015/16",
        }],
    })

    def opener(request, timeout=0):
        if request.full_url.endswith("/data/matches/2/27.json"):
            return FakeResponse([{
                "match_id": 1,
                "match_date": "2015-08-08",
                "kick_off": "12:45",
                "home_team": {"home_team_id": 10, "home_team_name": "Alpha FC"},
                "away_team": {"away_team_id": 20, "away_team_name": "Beta FC"},
                "home_score": 2,
                "away_score": 1,
                "stadium": {"name": "Alpha Park"},
                "match_week": 1,
            }])
        return FakeResponse([
            {"team": {"id": 10, "name": "Alpha FC"}, "type": {"name": "Shot"}, "shot": {"outcome": {"name": "Goal"}}},
        ])

    report = collect_statsbomb(
        archive_dir=tmp_path / "archive",
        export_path=tmp_path / "export.json",
        max_requests=2,
        max_matches=10,
        max_event_matches=1,
        opener=opener,
        config_path=config,
    )
    assert report["status"] == "COMPLETED"
    assert report["fixture_observations"] == 1
    assert report["statistic_observations"] == 5
    export = json.loads((tmp_path / "export.json").read_text())
    assert export["observations"][0]["source_record_id"] == "1"
    assert export["statistics"][0]["statistic"] == "shots"


def test_thesportsdb_event_normalization_and_collection(tmp_path):
    event = normalize_thesportsdb_event(
        {
            "idEvent": "1",
            "dateEvent": "2026-12-20",
            "strTime": "15:00:00",
            "strTimestamp": "2026-12-20T15:00:00",
            "strHomeTeam": "Alpha FC",
            "strAwayTeam": "Beta FC",
            "idHomeTeam": "10",
            "idAwayTeam": "20",
            "intHomeScore": "2",
            "intAwayScore": "1",
            "strStatus": "Match Finished",
            "strVenue": "Alpha Park",
            "intRound": "17",
        },
        competition={"league_id": "4328", "competition_id": "eng-pl", "name": "Premier League", "country": "England"},
        season_suffix="2026-27",
        season_name="2026/27",
        source_url="https://example.test/events",
        retrieved_at_utc="2026-12-20T18:00:00Z",
    )
    assert event["status"] == "completed"
    assert event["home_score"] == 2
    assert event["kickoff_timezone"] == "UTC"
    assert event["round"] == "Round 17"

    config = _config(tmp_path, "tsdb.json", {
        "source_id": "thesportsdb",
        "api_key": "123",
        "season": "2026-2027",
        "season_id": "2026-27",
        "season_name": "2026/27",
        "competitions": [{"league_id": "4328", "competition_id": "eng-pl", "name": "Premier League", "country": "England"}],
    })

    def opener(request, timeout=0):
        if "lookuptable" in request.full_url:
            return FakeResponse({"table": [{
                "idTeam": "10", "strTeam": "Alpha FC", "intPosition": "1",
                "intPlayed": "1", "intWin": "1", "intDraw": "0", "intLoss": "0",
                "intGoalsFor": "2", "intGoalsAgainst": "1", "intGoalDifference": "1", "intPoints": "3",
            }]})
        return FakeResponse({"events": [{
            "idEvent": "1", "dateEvent": "2026-12-20", "strTime": "15:00:00",
            "strTimestamp": "2026-12-20T15:00:00+00:00",
            "strHomeTeam": "Alpha FC", "strAwayTeam": "Beta FC",
            "idHomeTeam": "10", "idAwayTeam": "20",
            "intHomeScore": "2", "intAwayScore": "1", "strStatus": "Match Finished",
        }]})

    report = collect_thesportsdb(
        archive_dir=tmp_path / "archive",
        export_path=tmp_path / "export.json",
        max_requests=2,
        opener=opener,
        sleeper=lambda _: None,
        config_path=config,
    )
    assert report["status"] == "COMPLETED"
    assert report["fixture_observations"] == 1
    assert report["standing_observations"] == 1
