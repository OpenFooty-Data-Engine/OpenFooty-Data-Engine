import json

from openfooty.adapters.openligadb import (
    OpenLigaDBAdapter,
    parse_match_observations,
    parse_shared_observations,
)
from openfooty.csv_store import CsvStore


def _league(shortcut="pl"):
    return {
        "leagueId": 8,
        "leagueName": "Premier League",
        "leagueShortcut": shortcut,
        "leagueSeason": 2026,
    }


def test_parse_preserves_result_type_kind_and_keeps_scores_unverified():
    rows = parse_match_observations(
        _league(),
        [{
            "matchID": 123,
            "matchDateTimeUTC": "2026-08-15T14:00:00Z",
            "matchIsFinished": True,
            "team1": {"teamId": 10, "teamName": "Alpha"},
            "team2": {"teamId": 20, "teamName": "Beta"},
            "matchResults": [
                {
                    "resultTypeID": 3,
                    "resultTypeKind": "After90Minutes",
                    "resultOrderID": 2,
                    "pointsTeam1": 2,
                    "pointsTeam2": 1,
                },
                {
                    "resultTypeID": 5,
                    "resultTypeKind": "AfterPenalties",
                    "resultOrderID": 4,
                    "pointsTeam1": 4,
                    "pointsTeam2": 3,
                },
            ],
        }],
        retrieved_at_utc="2026-11-17T10:00:00Z",
        # The provider documents that per-match kind is authoritative even
        # where the legacy numeric catalogue does not express that meaning.
        result_type_catalogue=[
            {"id": 3, "name": "nach Nachspielzeit", "kind": "Unknown"},
            {"id": 5, "name": "nach Elfmeterschießen", "kind": "AfterPenalties"},
        ],
    )
    assert len(rows) == 1
    row = rows[0]
    assert row["match_id"] == "123"
    assert row["team1_id"] == "10"
    assert row["team2_name"] == "Beta"
    match_results = json.loads(row["match_results_json"])
    assert match_results[0]["resultTypeID"] == 3
    assert match_results[0]["resultTypeKind"] == "After90Minutes"
    assert match_results[0]["pointsTeam1"] == 2
    assert match_results[1]["resultTypeKind"] == "AfterPenalties"
    assert json.loads(row["result_type_catalogue_json"])[0]["kind"] == "Unknown"
    assert row["result_verification_status"] == "unverified"
    assert row["source_record_id"] == "123"


def test_shared_observations_flatten_fixtures_and_every_result_type():
    matches = [{
        "matchID": 123,
        "matchDateTimeUTC": "2026-08-15T14:00:00Z",
        "matchIsFinished": True,
        "team1": {"teamId": 10, "teamName": "Alpha"},
        "team2": {"teamId": 20, "teamName": "Beta"},
        "matchResults": [
            {
                "resultTypeID": 3,
                "resultTypeKind": "After90Minutes",
                "resultOrderID": 2,
                "pointsTeam1": 2,
                "pointsTeam2": 1,
            },
            {
                "resultTypeID": 5,
                "resultTypeKind": "AfterPenalties",
                "resultOrderID": 4,
                "pointsTeam1": 4,
                "pointsTeam2": 3,
            },
        ],
    }]
    provider_rows = parse_match_observations(
        _league(), matches, retrieved_at_utc="2026-11-20T10:00:00Z"
    )
    observations = parse_shared_observations(provider_rows)

    fixture_rows = [row for row in observations if row["dataset"] == "fixtures"]
    result_rows = [row for row in observations if row["dataset"] == "results"]
    assert len(fixture_rows) == 11
    assert {row["field_name"] for row in result_rows} == {
        "score:After90Minutes:2",
        "score:AfterPenalties:4",
    }
    home = next(row for row in fixture_rows if row["field_name"] == "home_team_name")
    assert home["observed_value"] == "Alpha"
    assert home["entity_key"] == "openligadb:pl:2026:123"
    assert all(row["source_id"] == "openligadb" for row in observations)
    assert all(row["record_hash"] for row in observations)


def test_collection_polls_change_markers_and_skips_unchanged(tmp_path):
    calls = []

    def fake_fetch(path):
        calls.append(path)
        if path == "/getavailableleagues/2026":
            return [_league()]
        if path == "/getresulttypes":
            return [{"id": 2, "kind": "After90Minutes"}]
        if path == "/getcurrentgroup/pl":
            return {"groupOrderID": 1, "groupName": "Matchday 1"}
        if path == "/getlastchangedate/pl/2026/1":
            return "2026-11-17T09:00:00Z"
        if path == "/getmatchdata/pl/2026":
            return [{
                "matchID": 123,
                "matchDateTimeUTC": "2026-11-20T18:00:00Z",
                "matchIsFinished": True,
                "team1": {"teamId": 10, "teamName": "Alpha"},
                "team2": {"teamId": 20, "teamName": "Beta"},
                "matchResults": [{
                    "resultTypeKind": "After90Minutes",
                    "resultOrderID": 1,
                    "pointsTeam1": 2,
                    "pointsTeam2": 0,
                }],
            }]
        raise AssertionError(path)

    store = CsvStore(tmp_path / "csv")
    state_path = tmp_path / "cache" / "state.json"
    adapter = OpenLigaDBAdapter(fetcher=fake_fetch, sleeper=lambda _: None)
    first = adapter.collect(store, state_path=state_path)
    assert first["records_seen"] == 1
    assert first["records_written_or_updated"] == 1
    assert first["records_retained"] == 1
    assert first["shared_observations_seen"] == 12
    assert first["shared_observations_retained"] == 12
    assert len(store.read("source_observations")) == 12
    assert any(row["dataset"] == "results" for row in store.read("source_observations"))
    assert first["prediction_ready"] is False
    observations_path = store.path_for("provider_match_observations")
    observations_before = observations_path.read_bytes()

    calls.clear()
    # Re-create the store to simulate a new workflow process restoring its CSV.
    restored_store = CsvStore(tmp_path / "csv")
    second = adapter.collect(restored_store, state_path=state_path)
    assert second["records_seen"] == 0
    assert second["records_written_or_updated"] == 0
    assert second["records_retained"] == 1
    assert second["shared_observations_seen"] == 0
    assert second["shared_observations_retained"] == 12
    assert len(restored_store.read("source_observations")) == 12
    assert observations_path.read_bytes() == observations_before
    unchanged = [item for item in second["skipped_competitions"] if item["shortcut"] == "pl"]
    assert unchanged[0]["reason"] == "unchanged_since_last_poll"
    assert "/getmatchdata/pl/2026" not in calls


def test_collection_refreshes_when_group_marker_changes(tmp_path):
    marker = {"value": "2026-11-17T09:00:00Z"}

    def fake_fetch(path):
        if path == "/getavailableleagues/2026":
            return [_league()]
        if path == "/getresulttypes":
            return []
        if path == "/getcurrentgroup/pl":
            return {"groupOrderID": 1, "groupName": "Matchday 1"}
        if path == "/getlastchangedate/pl/2026/1":
            return marker["value"]
        if path == "/getmatchdata/pl/2026":
            return [{
                "matchID": 123,
                "matchDateTimeUTC": "2026-11-20T18:00:00Z",
                "matchIsFinished": False,
                "team1": {"teamId": 10, "teamName": "Alpha"},
                "team2": {"teamId": 20, "teamName": "Beta"},
                "matchResults": [],
            }]
        raise AssertionError(path)

    store = CsvStore(tmp_path / "csv")
    state_path = tmp_path / "cache" / "state.json"
    adapter = OpenLigaDBAdapter(fetcher=fake_fetch, sleeper=lambda _: None)
    adapter.collect(store, state_path=state_path)
    marker["value"] = "2026-11-17T10:00:00Z"
    adapter.collect(store, state_path=state_path)
    assert len(store.read("provider_match_observations")) == 1
    assert json.loads(store.read("provider_match_observations")[0]["match_results_json"]) == []



def test_collection_covers_all_eight_observed_target_competitions(tmp_path):
    from openfooty.adapters.openligadb import CANDIDATE_SHORTCUTS

    available = ("pl", "la1", "bl1", "bl2", "ucl", "uel2026", "uecl2026", "wm26")
    calls = []

    def fake_fetch(path):
        calls.append(path)
        if path == "/getavailableleagues/2026":
            return [
                {
                    "leagueId": index + 1,
                    "leagueName": f"Competition {shortcut}",
                    "leagueShortcut": shortcut,
                    "leagueSeason": 2026,
                }
                for index, shortcut in enumerate(available)
            ]
        if path == "/getresulttypes":
            return []
        for index, shortcut in enumerate(available):
            if path == f"/getcurrentgroup/{shortcut}":
                return {"groupOrderID": 1}
            if path == f"/getlastchangedate/{shortcut}/2026/1":
                return "2026-11-20T10:00:00Z"
            if path == f"/getmatchdata/{shortcut}/2026":
                return [{
                    "matchID": 90000 + index,
                    "matchDateTimeUTC": "2026-11-20T18:00:00Z",
                    "matchIsFinished": False,
                    "team1": {"teamId": 100 + index, "teamName": "Home"},
                    "team2": {"teamId": 200 + index, "teamName": "Away"},
                    "matchResults": [],
                }]
        raise AssertionError(path)

    store = CsvStore(tmp_path / "csv")
    report = OpenLigaDBAdapter(fetcher=fake_fetch, sleeper=lambda _: None).collect(
        store, state_path=tmp_path / "cache" / "state.json"
    )

    assert set(available).issubset(set(CANDIDATE_SHORTCUTS))
    assert {item["shortcut"] for item in report["updated_competitions"]} == set(available)
    assert report["records_seen"] == len(available)
    assert report["prediction_ready"] is False
    assert len(store.read("provider_match_observations")) == len(available)
    assert set(report["target_shortcuts_in_catalogue"]) == set(available)
    assert set(report["target_shortcuts_missing_from_catalogue"]) == (
        set(CANDIDATE_SHORTCUTS) - set(available)
    )
