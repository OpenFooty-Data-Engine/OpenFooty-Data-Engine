import json

from openfooty.adapters.openligadb import OpenLigaDBAdapter, parse_match_observations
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
                "matchIsFinished": False,
                "team1": {"teamId": 10, "teamName": "Alpha"},
                "team2": {"teamId": 20, "teamName": "Beta"},
                "matchResults": [],
            }]
        raise AssertionError(path)

    store = CsvStore(tmp_path / "csv")
    state_path = tmp_path / "cache" / "state.json"
    adapter = OpenLigaDBAdapter(fetcher=fake_fetch, sleeper=lambda _: None)
    first = adapter.collect(store, state_path=state_path)
    assert first["records_seen"] == 1
    assert first["records_written_or_updated"] == 1
    assert first["records_retained"] == 1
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
    assert observations_path.read_bytes() == observations_before
    assert second["skipped_competitions"][0]["reason"] == "unchanged_since_last_poll"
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
