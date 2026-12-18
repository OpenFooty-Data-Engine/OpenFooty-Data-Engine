from __future__ import annotations

import json
from pathlib import Path

from openfooty.adapters.highlightly import collect_highlightly
from openfooty.csv_store import CsvStore
from openfooty.highlightly_ingestion import ingest_highlightly

COMPETITION_ID = "eng-premier-league"
SEASON_ID = f"{COMPETITION_ID}:2026-27"


def _control_path(
    tmp_path: Path,
    status: str = "DOWNSTREAM_USE_APPROVED",
    *,
    canonical_ingestion: bool = True,
) -> Path:
    payload = json.loads(Path("config/source_controls.json").read_text(encoding="utf-8"))
    payload["sources"]["highlightly"]["status"] = status
    payload["sources"]["highlightly"]["activity_permissions"]["canonical_ingestion"] = (
        canonical_ingestion
    )
    if not canonical_ingestion:
        payload["sources"]["highlightly"]["source_register"]["public_access_evidence"] = []
        payload["sources"]["highlightly"]["owner_authorized_use"] = False
    path = tmp_path / "source_controls.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _store(tmp_path: Path) -> CsvStore:
    store = CsvStore(tmp_path / "data")
    store.write("seasons", [{
        "season_id": SEASON_ID,
        "competition_id": COMPETITION_ID,
        "season_name": "2026-27",
        "is_current": "true",
    }])
    store.write("teams", [
        {"team_id": "t-arsenal", "name": "Arsenal FC"},
        {"team_id": "t-chelsea", "name": "Chelsea FC"},
    ])
    store.write("fixtures", [{
        "fixture_id": "f1",
        "competition_id": COMPETITION_ID,
        "season_id": SEASON_ID,
        "home_team_id": "t-arsenal",
        "away_team_id": "t-chelsea",
        "kickoff_date": "2026-12-17",
        "kickoff_time_local": "20:00",
        "kickoff_timezone": "Europe/London",
        "status": "completed",
        "venue": "Emirates Stadium",
        "round": "1",
    }])
    store.write("results", [{
        "fixture_id": "f1",
        "home_score": "2",
        "away_score": "1",
        "half_time_home_score": "1",
        "half_time_away_score": "0",
        "result_status": "completed",
    }])
    return store


def _fixture_record() -> dict:
    return {
        "source_id": "highlightly",
        "provider_event_id": "100",
        "competition_id": COMPETITION_ID,
        "season_id": SEASON_ID,
        "home_team": {"name": "Arsenal", "id": "10"},
        "away_team": {"name": "Chelsea", "id": "20"},
        "kickoff_utc": "2026-12-17T20:00:00Z",
        "kickoff_date": "2026-12-17",
        "status": "Finished",
        "home_score": "2",
        "away_score": "1",
        "source_url": "https://soccer.highlightly.net/matches?date=2026-12-17",
        "retrieved_at_utc": "2026-12-18T00:00:00Z",
        "raw_payload_sha256": "a" * 64,
    }


def _statistics_record() -> dict:
    return {
        "source_id": "highlightly",
        "provider_event_id": "100",
        "competition_id": COMPETITION_ID,
        "season_id": SEASON_ID,
        "kickoff_utc": "2026-12-17T20:00:00Z",
        "home_team": {"name": "Arsenal", "id": "10"},
        "away_team": {"name": "Chelsea", "id": "20"},
        "teams": [
            {"team_id": "10", "team_name": "Arsenal", "metrics": {
                "expected_goals": {"value": "1.8", "unit": ""},
                "possession": {"value": "55", "unit": "%"},
            }},
            {"team_id": "20", "team_name": "Chelsea", "metrics": {
                "expected_goals": {"value": "0.9", "unit": ""},
                "possession": {"value": "45", "unit": "%"},
            }},
        ],
        "source_url": "https://soccer.highlightly.net/statistics/100",
        "retrieved_at_utc": "2026-12-18T00:01:00Z",
        "raw_payload_sha256": "b" * 64,
    }


def _lineup_record() -> dict:
    starters = [
        {"player_id": f"p{index}", "player_name": f"Player {index}", "number": str(index), "position": "Defender"}
        for index in range(11)
    ]
    return {
        "source_id": "highlightly",
        "provider_event_id": "100",
        "competition_id": COMPETITION_ID,
        "season_id": SEASON_ID,
        "kickoff_utc": "2026-12-17T20:00:00Z",
        "home_team": {"name": "Arsenal", "id": "10"},
        "away_team": {"name": "Chelsea", "id": "20"},
        "home_lineup": {
            "team_id": "10",
            "team_name": "Arsenal",
            "formation": "4-3-3",
            "starters": starters,
            "substitutes": [],
        },
        "away_lineup": {
            "team_id": "20",
            "team_name": "Chelsea",
            "formation": "4-2-3-1",
            "starters": [{**row, "player_id": f"a{row['player_id']}"} for row in starters],
            "substitutes": [],
        },
        "source_url": "https://soccer.highlightly.net/lineups/100",
        "retrieved_at_utc": "2026-12-18T00:02:00Z",
        "raw_payload_sha256": "c" * 64,
    }


def _standings_record() -> dict:
    return {
        "source_id": "highlightly",
        "competition_id": COMPETITION_ID,
        "season_id": SEASON_ID,
        "league_id": "33973",
        "season": "2026",
        "rows": [
            {
                "group": "Premier League",
                "team_id": "10",
                "team_name": "Arsenal",
                "position": "1",
                "points": "40",
                "played": "17",
                "won": "13",
                "drawn": "1",
                "lost": "3",
                "goals_for": "35",
                "goals_against": "15",
                "goal_difference": "20",
            },
            {
                "group": "Premier League",
                "team_id": "20",
                "team_name": "Chelsea",
                "position": "2",
                "points": "36",
                "played": "17",
                "won": "11",
                "drawn": "3",
                "lost": "3",
                "goals_for": "30",
                "goals_against": "18",
                "goal_difference": "12",
            },
        ],
        "source_url": "https://soccer.highlightly.net/standings?leagueId=33973&season=2026",
        "retrieved_at_utc": "2026-12-18T00:03:00Z",
        "raw_payload_sha256": "d" * 64,
    }


def _artifact(tmp_path: Path) -> Path:
    artifact = tmp_path / "artifact"
    artifact.mkdir()
    (artifact / "fixtures.json").write_text(json.dumps([_fixture_record()]), encoding="utf-8")
    (artifact / "statistics.json").write_text(json.dumps([_statistics_record()]), encoding="utf-8")
    (artifact / "lineups.json").write_text(json.dumps([_lineup_record()]), encoding="utf-8")
    (artifact / "standings.json").write_text(json.dumps([_standings_record()]), encoding="utf-8")
    return artifact


def test_highlightly_ingestion_writes_observations_statistics_standings_and_availability(tmp_path):
    store = _store(tmp_path)
    output = tmp_path / "data"
    report = ingest_highlightly(
        store,
        _artifact(tmp_path),
        output_dir=output,
        control_path=_control_path(tmp_path),
    )

    assert report["fixture_observations_accepted"] == 1
    assert report["statistics_rows_written"] == 4
    assert report["standings_rows_written"] == 2
    assert report["availability_rows_written"] == 22
    assert not report["statistics_conflicts"]

    observations = store.read("source_observations")
    assert {row["field_name"] for row in observations} >= {"home_score", "away_score", "status"}
    statistics = store.read("match_statistics")
    assert {(row["fixture_id"], row["team_id"], row["statistic"]) for row in statistics} == {
        ("f1", "t-arsenal", "expected_goals"),
        ("f1", "t-arsenal", "possession"),
        ("f1", "t-chelsea", "expected_goals"),
        ("f1", "t-chelsea", "possession"),
    }
    standings = store.read("standings")
    assert {(row["team_id"], row["points"]) for row in standings} == {
        ("t-arsenal", "40"),
        ("t-chelsea", "36"),
    }
    availability = (output / "availability.csv").read_text(encoding="utf-8")
    assert "f1,t-arsenal,p0" in availability
    assert "f1,t-chelsea,ap0" in availability


def test_highlightly_ingestion_skips_ambiguous_fixture_and_preserves_conflict(tmp_path):
    store = _store(tmp_path)
    duplicate = dict(store.read("fixtures")[0])
    duplicate["fixture_id"] = "f2"
    duplicate["record_hash"] = ""
    store.append("fixtures", [duplicate])
    store.append("match_statistics", [{
        "fixture_id": "f1",
        "team_id": "t-arsenal",
        "statistic": "possession",
        "value": "99",
        "unit": "%",
        "source_id": "espn",
        "source_url": "https://example.invalid/stats",
        "retrieved_at_utc": "2026-12-18T00:00:00Z",
        "parser_version": "1",
        "source_record_id": "existing",
    }])

    report = ingest_highlightly(
        store,
        _artifact(tmp_path),
        output_dir=tmp_path / "data",
        control_path=_control_path(tmp_path),
    )

    assert report["statistics_rows_written"] == 0
    assert report["statistics_unmatched"][0]["reason"] == "ambiguous_fixture"
    assert store.read("match_statistics")[0]["value"] == "99"


def test_highlightly_ingestion_refuses_source_without_canonical_permission(tmp_path):
    store = _store(tmp_path)
    try:
        ingest_highlightly(
            store,
            _artifact(tmp_path),
            output_dir=tmp_path / "data",
            control_path=_control_path(
                tmp_path,
                status="QUARANTINE_ONLY",
                canonical_ingestion=False,
            ),
        )
    except Exception as error:
        assert "SOURCE_ACTIVITY_NOT_APPROVED" in str(error)
    else:
        raise AssertionError("a source without canonical permission must not write canonical data")


class _Response:
    def __init__(self, payload: dict):
        self.status = 200
        self.headers = {}
        self._body = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def getcode(self) -> int:
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def test_highlightly_collector_uses_bounded_target_requests(tmp_path):
    def opener(request, timeout=30):
        url = request.full_url
        if "/matches?" in url:
            return _Response({
                "data": [
                    {
                        "id": 100,
                        "date": "2026-12-17T20:00:00.000Z",
                        "round": "Regular Season - 1",
                        "country": {"name": "England"},
                        "state": {"clock": 90, "description": "Finished", "score": {"current": "2 - 1"}},
                        "homeTeam": {"id": 10, "name": "Arsenal"},
                        "awayTeam": {"id": 20, "name": "Chelsea"},
                        "league": {"id": 33973, "name": "Premier League", "season": 2026},
                    },
                    {
                        "id": 101,
                        "date": "2026-12-17T20:00:00.000Z",
                        "round": "Regular Season - 1",
                        "country": {"name": "Brazil"},
                        "state": {"clock": 90, "description": "Finished", "score": {"current": "0 - 0"}},
                        "homeTeam": {"id": 11, "name": "Team A"},
                        "awayTeam": {"id": 21, "name": "Team B"},
                        "league": {"id": 1, "name": "Campeonato Brasileiro", "season": 2026},
                    },
                ],
                "pagination": {"totalCount": 2, "offset": 0, "limit": 100},
                "plan": {"tier": "BASIC", "message": "All data available with current plan."},
            })
        if "/statistics/" in url:
            return _Response([
                {"team": {"id": 10, "name": "Arsenal"}, "statistics": [
                    {"displayName": "Expected Goals", "value": "1.8"},
                    {"displayName": "Possession", "value": "55%"},
                ]},
                {"team": {"id": 20, "name": "Chelsea"}, "statistics": [
                    {"displayName": "Expected Goals", "value": "0.9"},
                    {"displayName": "Possession", "value": "45%"},
                ]},
            ])
        if "/lineups/" in url:
            starters = [
                {"id": index, "name": f"Player {index}", "number": index, "position": "Defender"}
                for index in range(11)
            ]
            return _Response({
                "homeTeam": {
                    "id": 10,
                    "name": "Arsenal",
                    "formation": "4-3-3",
                    "initialLineup": [starters],
                    "substitutes": [],
                },
                "awayTeam": {
                    "id": 20,
                    "name": "Chelsea",
                    "formation": "4-2-3-1",
                    "initialLineup": [starters],
                    "substitutes": [],
                },
            })
        if "/standings?" in url:
            return _Response({"groups": [{"name": "Premier League", "standings": [
                {
                    "position": 1,
                    "points": 40,
                    "team": {"id": 10, "name": "Arsenal"},
                    "total": {"games": 17, "wins": 13, "draws": 1, "loses": 3, "scoredGoals": 35, "receivedGoals": 15},
                },
                {
                    "position": 2,
                    "points": 36,
                    "team": {"id": 20, "name": "Chelsea"},
                    "total": {"games": 17, "wins": 11, "draws": 3, "loses": 3, "scoredGoals": 30, "receivedGoals": 18},
                },
            ]}]})
        raise AssertionError(url)

    report = collect_highlightly(
        tmp_path / "quarantine",
        dates=["2026-12-17"],
        max_requests=10,
        max_matches=2,
        max_standings=2,
        competitions=["eng-premier-league"],
        api_key="test-key",
        opener=opener,
        sleeper=lambda _seconds: None,
    )

    assert report["fixture_observation_count"] == 1
    assert report["selected_completed_matches"] == 1
    assert report["statistics_responses"] == 1
    assert report["lineup_responses"] == 1
    assert report["standings_responses"] == 1
    assert report["requests_attempted"] == 4
    assert report["fixtures_by_competition"] == {COMPETITION_ID: 1}
    assert (tmp_path / "quarantine" / "fixtures.json").is_file()
    assert (tmp_path / "quarantine" / "raw").is_dir()


class _FakeResponse:
    def __init__(self, payload: dict):
        self.status = 200
        self.headers = {}
        self._body = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_highlightly_collector_filters_by_league_id_and_stays_within_budget(tmp_path):
    from urllib.parse import parse_qs, urlparse

    from openfooty.adapters.highlightly import collect_highlightly

    calls: list[str] = []

    def opener(request, timeout):
        url = request.full_url
        calls.append(url)
        query = parse_qs(urlparse(url).query)
        if url.startswith("https://soccer.highlightly.net/matches"):
            assert query["leagueId"] == ["33973"]
            return _FakeResponse({
                "data": [{
                    "id": 100,
                    "date": "2026-12-12T15:00:00.000Z",
                    "country": {"name": "England"},
                    "state": {"description": "Finished", "score": {"current": "2 - 1"}},
                    "homeTeam": {"id": 10, "name": "Arsenal"},
                    "awayTeam": {"id": 20, "name": "Chelsea"},
                    "league": {"id": 33973, "name": "Premier League", "season": 2026},
                }],
                "pagination": {"totalCount": 1, "limit": 100, "offset": 0},
            })
        if url.endswith("/statistics/100"):
            return _FakeResponse([
                {"team": {"id": 10, "name": "Arsenal"}, "statistics": [
                    {"displayName": "Possession", "value": "55%"},
                ]},
                {"team": {"id": 20, "name": "Chelsea"}, "statistics": [
                    {"displayName": "Possession", "value": "45%"},
                ]},
            ])
        if url.endswith("/lineups/100"):
            starters = [
                {"id": f"p{index}", "name": f"Player {index}", "number": index, "position": "D"}
                for index in range(11)
            ]
            return _FakeResponse({
                "homeTeam": {"id": 10, "name": "Arsenal", "initialLineup": [starters], "substitutes": []},
                "awayTeam": {"id": 20, "name": "Chelsea", "initialLineup": [starters], "substitutes": []},
            })
        raise AssertionError(f"unexpected URL: {url}")

    report = collect_highlightly(
        tmp_path / "highlightly",
        dates=["2026-12-12"],
        max_requests=3,
        max_matches=1,
        max_standings=0,
        competitions=["eng-premier-league"],
        api_key="test-key",
        opener=opener,
        sleeper=lambda _: None,
    )

    assert report["status"] == "COMPLETED"
    assert report["competition_selection"] == "REQUESTED"
    assert report["competitions_requested"] == ["eng-premier-league"]
    assert report["fixture_observation_count"] == 1
    assert report["statistics_responses"] == 1
    assert report["lineup_responses"] == 1
    assert report["requests_attempted"] == 3
    assert all("leagueId=33973" in call for call in calls if "/matches?" in call)


def test_highlightly_competition_rotation_is_deterministic_and_bounded():
    from openfooty.adapters.highlightly import _select_competitions
    from openfooty.free_tier_provider_qualification import load_target_definitions

    targets = load_target_definitions()
    first = _select_competitions(
        targets, requested=None, run_date="2026-12-18", max_competitions=5
    )
    second = _select_competitions(
        targets, requested=None, run_date="2026-12-18", max_competitions=5
    )
    next_day = _select_competitions(
        targets, requested=None, run_date="2026-12-19", max_competitions=5
    )

    assert [item["competition_id"] for item in first] == [
        item["competition_id"] for item in second
    ]
    assert len(first) == 5
    assert [item["competition_id"] for item in first] != [
        item["competition_id"] for item in next_day
    ]


def test_highlightly_ingestion_promotes_unique_team_pair_and_reports_kickoff_conflict(tmp_path):
    store = _store(tmp_path)
    fixture = store.read("fixtures")[0]
    fixture["kickoff_date"] = "2026-12-16"
    fixture["record_hash"] = ""
    store.write("fixtures", [fixture])

    report = ingest_highlightly(
        store,
        _artifact(tmp_path),
        output_dir=tmp_path / "data",
        control_path=_control_path(tmp_path),
    )

    assert report["statistics_rows_written"] == 4
    assert report["statistics_unmatched"] == []
    assert report["statistics_kickoff_conflicts"] == [{
        "provider_event_id": "100",
        "fixture_id": "f1",
        "provider_kickoff_utc": "2026-12-17T20:00:00Z",
        "canonical_kickoff_date": "2026-12-16",
    }]


def test_highlightly_ingestion_refuses_ambiguous_team_pair_across_dates(tmp_path):
    store = _store(tmp_path)
    original = store.read("fixtures")[0]
    original["kickoff_date"] = "2026-12-16"
    original["record_hash"] = ""
    store.write("fixtures", [original])
    duplicate = dict(original)
    duplicate["fixture_id"] = "f2"
    duplicate["kickoff_date"] = "2026-12-18"
    duplicate["record_hash"] = ""
    store.append("fixtures", [duplicate])

    report = ingest_highlightly(
        store,
        _artifact(tmp_path),
        output_dir=tmp_path / "data",
        control_path=_control_path(tmp_path),
    )

    assert report["statistics_rows_written"] == 0
    assert report["statistics_unmatched"][0]["reason"] == "ambiguous_team_pair"
