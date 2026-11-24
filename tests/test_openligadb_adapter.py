import hashlib
import json

import pytest

import openfooty.adapters.openligadb as openligadb_module

from openfooty.adapters.openligadb import (
    OpenLigaDBAdapter,
    parse_goal_observations,
    parse_match_detail_observations,
    parse_match_observations,
    parse_shared_observations,
    parse_supplemental_observations,
    load_retained_laliga_snapshot,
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
        if any(path.startswith(prefix) for prefix in (
            "/getavailableteams/", "/getbltable/", "/getgrouptable/", "/getgoalgetters/", "/getavailablegroups/"
        )):
            return []
        raise AssertionError(path)

    store = CsvStore(tmp_path / "csv")
    state_path = tmp_path / "cache" / "state.json"
    adapter = OpenLigaDBAdapter(fetcher=fake_fetch, sleeper=lambda _: None)
    telemetry_path = tmp_path / "reports" / "openligadb_progress.json"
    first = adapter.collect(
        store, state_path=state_path, telemetry_path=telemetry_path
    )
    assert first["records_seen"] == 1
    assert first["requests_attempted"] == 10
    assert first["requests_succeeded"] == 10
    assert first["requests_failed"] == 0
    assert first["records_observed"] == 1
    progress = json.loads(telemetry_path.read_text(encoding="utf-8"))
    assert progress["endpoint_calls_attempted"] == 10
    assert progress["last_outcome"] == "SUCCEEDED"
    assert first["records_written_or_updated"] == 1
    assert first["records_retained"] == 1
    assert first["model_feature_match_observations_written_or_updated"] == 1
    assert first["model_feature_match_observations_retained"] == 1
    assert first["model_feature_rows_read_back_verified"] == 1
    assert first["model_feature_persistence_verified"] is True
    assert first["provider_correction_rows_persisted"] == 0
    assert first["laliga_scheduled_kickoff_corrections_persisted"] == 0
    assert first["bundesliga_kickoff_corrections_persisted"] == 0
    persisted_features = store.read("model_feature_match_observations")
    assert len(persisted_features) == 1
    assert persisted_features[0]["model_feature_kickoff_utc"] == "2026-11-20T18:00:00Z"
    assert first["shared_observations_seen"] == 24
    assert first["shared_observations_retained"] == 24
    assert len(store.read("source_observations")) == 24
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
    assert second["model_feature_match_observations_retained"] == 1
    assert second["model_feature_rows_read_back_verified"] == 1
    assert second["model_feature_persistence_verified"] is True
    assert second["shared_observations_seen"] == 0
    assert second["shared_observations_retained"] == 24
    assert len(restored_store.read("source_observations")) == 24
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
        if any(path.startswith(prefix) for prefix in (
            "/getavailableteams/", "/getbltable/", "/getgrouptable/", "/getgoalgetters/", "/getavailablegroups/"
        )):
            return []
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
        if any(path.startswith(prefix) for prefix in (
            "/getavailableteams/", "/getbltable/", "/getgrouptable/", "/getgoalgetters/", "/getavailablegroups/"
        )):
            return []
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


def test_parse_supplemental_season_data_and_goal_events():
    supplemental = parse_supplemental_observations(
        _league(),
        {
            "teams": [{
                "teamId": 10, "teamName": "Alpha", "shortName": "A",
                "teamIconUrl": "https://example.invalid/a.svg",
            }],
            "standings": [{
                "teamInfoId": 10, "teamName": "Alpha", "points": 12,
                "matches": 5, "won": 4, "draw": 0, "lost": 1,
                "goals": 9, "opponentGoals": 3, "goalDiff": 6,
            }],
            "group_standings": [{
                "teamInfoId": 10, "teamName": "Alpha", "points": 6, "matches": 2,
            }],
            "goalgetters": [{
                "goalGetterId": 77, "goalGetterName": "Player A", "goalCount": 5,
            }],
            "matchdays": [{
                "groupID": 900, "groupName": "Matchday 1", "groupOrderID": 1,
            }],
            "result_types": [{
                "id": 2, "name": "Final score", "kind": "After90Minutes",
            }],
        },
        retrieved_at_utc="2026-11-20T10:00:00Z",
    )
    by_dataset = {}
    for row in supplemental:
        by_dataset.setdefault(row["dataset"], []).append(row)
    assert set(by_dataset) == {
        "teams", "standings", "group_standings", "goalgetters", "matchdays", "result_types"
    }
    assert any(row["field_name"] == "teamIconUrl" for row in by_dataset["teams"])
    assert any(row["field_name"] == "goalCount" and row["observed_value"] == "5" for row in by_dataset["goalgetters"])
    assert all(row["source_id"] == "openligadb" for row in supplemental)
    assert all(row["observed_at_utc"] == "2026-11-20T10:00:00Z" for row in supplemental)

    goals = parse_goal_observations(
        _league(),
        [{
            "matchID": 123,
            "goals": [{
                "goalID": 4, "matchMinute": 27, "goalGetterName": "Player A",
                "scoreTeam1": 1, "scoreTeam2": 0, "isPenalty": False,
                "isOwnGoal": False,
            }],
        }],
        retrieved_at_utc="2026-11-20T10:00:00Z",
    )
    assert {row["field_name"] for row in goals} >= {
        "goalID", "matchMinute", "goalGetterName", "isPenalty", "isOwnGoal"
    }
    assert all(row["dataset"] == "goals" for row in goals)


def test_parse_match_detail_observations_preserves_full_payload():
    match = {
        "matchID": 123,
        "matchDateTime": "2026-08-15T16:00:00",
        "timeZoneID": "W. Europe Standard Time",
        "group": {"groupID": 900, "groupOrderID": 1},
        "location": {"locationID": 1, "locationCity": "London"},
        "numberOfViewers": 1000,
        "goals": [{"goalID": 4, "goalGetterName": "Player A"}],
        "matchResults": [{"resultTypeKind": "After90Minutes", "pointsTeam1": 1, "pointsTeam2": 0}],
    }
    rows = parse_match_detail_observations(
        _league(), [match], retrieved_at_utc="2026-11-20T10:00:00Z"
    )
    raw = next(row for row in rows if row["field_name"] == "raw_payload")
    assert json.loads(raw["observed_value"]) == match
    assert raw["dataset"] == "match_details"


def test_supplemental_schema_backfill_runs_when_matchday_marker_is_unchanged(tmp_path):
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
            return "2026-11-20T10:00:00Z"
        if path == "/getmatchdata/pl/2026":
            return [{
                "matchID": 123,
                "matchDateTimeUTC": "2026-11-20T18:00:00Z",
                "matchIsFinished": False,
                "team1": {"teamId": 10, "teamName": "Alpha"},
                "team2": {"teamId": 20, "teamName": "Beta"},
                "matchResults": [],
                "goals": [],
            }]
        if any(path.startswith(prefix) for prefix in (
            "/getavailableteams/", "/getbltable/", "/getgrouptable/",
            "/getgoalgetters/", "/getavailablegroups/",
        )):
            return []
        raise AssertionError(path)

    store = CsvStore(tmp_path / "csv")
    state_path = tmp_path / "cache" / "state.json"
    adapter = OpenLigaDBAdapter(fetcher=fake_fetch, sleeper=lambda _: None)
    first = adapter.collect(store, state_path=state_path)
    assert first["supplemental_competitions_current"] == 1
    assert state_path.exists()

    # Simulate a restored cache written by the previous adapter version:
    # it has a matchday marker but no supplemental-dataset migration marker.
    state_path.write_text(json.dumps({
        "last_changed": {
            "pl:2026": {
                "current_group_id": "1",
                "last_changed": "2026-11-20T10:00:00Z",
            }
        }
    }), encoding="utf-8")
    calls.clear()

    second = adapter.collect(CsvStore(tmp_path / "csv"), state_path=state_path)
    assert second["records_seen"] == 1
    assert second["supplemental_competitions_current"] == 1
    assert second["updated_competitions"][0]["refresh_reason"] == "supplemental_schema_backfill"
    assert "/getmatchdata/pl/2026" in calls
    assert "/getavailableteams/pl/2026" in calls
    assert "/getbltable/pl/2026" in calls
    assert "/getgrouptable/pl/2026" in calls
    assert "/getgoalgetters/pl/2026" in calls
    assert "/getavailablegroups/pl/2026" in calls


def test_shared_observations_preserve_duplicate_result_kind_and_order_rows():
    matches = [{
        "matchID": 87412,
        "matchDateTimeUTC": "2026-10-13T19:00:00Z",
        "matchIsFinished": True,
        "team1": {"teamId": 1, "teamName": "Viking"},
        "team2": {"teamId": 2, "teamName": "FC Bayern München"},
        "matchResults": [
            {
                "resultID": 129519,
                "resultTypeKind": "HalfTime",
                "resultOrderID": 1,
                "pointsTeam1": 2,
                "pointsTeam2": 0,
            },
            {
                "resultID": 129520,
                "resultTypeKind": "HalfTime",
                "resultOrderID": 1,
                "pointsTeam1": 0,
                "pointsTeam2": 0,
            },
            {
                "resultID": 129521,
                "resultTypeKind": "After90Minutes",
                "resultOrderID": 2,
                "pointsTeam1": 3,
                "pointsTeam2": 3,
            },
        ],
    }]
    provider_rows = parse_match_observations(
        _league("ucl"),
        matches,
        retrieved_at_utc="2026-11-22T15:19:25Z",
    )
    observations = parse_shared_observations(provider_rows)
    result_rows = [row for row in observations if row["dataset"] == "results"]

    assert len(result_rows) == 3
    assert len({row["field_name"] for row in result_rows}) == 3
    half_time_rows = [
        row for row in result_rows
        if row["field_name"] == "score:HalfTime:1"
        or row["field_name"].startswith("score:HalfTime:1:duplicate:")
    ]
    assert len(half_time_rows) == 2
    preserved_scores = {
        (
            json.loads(row["observed_value"])["pointsTeam1"],
            json.loads(row["observed_value"])["pointsTeam2"],
        )
        for row in half_time_rows
    }
    assert preserved_scores == {(2, 0), (0, 0)}


def test_parser_version_migration_rebuilds_shared_observations_without_refetch(tmp_path):
    matches = [{
        "matchID": 87412,
        "matchDateTimeUTC": "2026-10-13T19:00:00Z",
        "matchIsFinished": True,
        "team1": {"teamId": 1, "teamName": "Viking"},
        "team2": {"teamId": 2, "teamName": "FC Bayern München"},
        "matchResults": [
            {
                "resultID": 129519,
                "resultTypeKind": "HalfTime",
                "resultOrderID": 1,
                "pointsTeam1": 2,
                "pointsTeam2": 0,
            },
            {
                "resultID": 129520,
                "resultTypeKind": "HalfTime",
                "resultOrderID": 1,
                "pointsTeam1": 0,
                "pointsTeam2": 0,
            },
        ],
    }]
    store = CsvStore(tmp_path / "csv")
    provider_rows = parse_match_observations(
        _league("ucl"), matches, retrieved_at_utc="2026-11-22T15:19:25Z"
    )
    store.upsert(
        "provider_match_observations",
        provider_rows,
        ("source_id", "league_shortcut", "league_season", "match_id"),
    )

    # Simulate the legacy flattened ledger: the second duplicate overwrote
    # the first under the old shared-observation field key.
    legacy_rows = parse_shared_observations(provider_rows)
    legacy_half_time = next(
        row for row in legacy_rows if row["field_name"] == "score:HalfTime:1"
    )
    legacy_half_time = dict(legacy_half_time)
    legacy_half_time["observed_value"] = json.dumps(matches[0]["matchResults"][1])
    store.upsert("source_observations", [legacy_half_time], ("observation_id",))

    state_path = tmp_path / "cache" / "state.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps({
        "last_changed": {
            "ucl:2026": {
                "current_group_id": "1",
                "last_changed": "2026-11-20T10:00:00Z",
            }
        },
        "supplemental_versions": {"ucl:2026": 1},
        "parser_version": "1",
    }), encoding="utf-8")

    calls = []

    def fake_fetch(path):
        calls.append(path)
        if path == "/getavailableleagues/2026":
            return [_league("ucl")]
        if path == "/getresulttypes":
            return []
        if path == "/getcurrentgroup/ucl":
            return {"groupOrderID": 1}
        if path == "/getlastchangedate/ucl/2026/1":
            return "2026-11-20T10:00:00Z"
        raise AssertionError(f"unexpected provider fetch during local parser migration: {path}")

    report = OpenLigaDBAdapter(fetcher=fake_fetch, sleeper=lambda _: None).collect(
        store, state_path=state_path
    )

    assert "/getmatchdata/ucl/2026" not in calls
    result_rows = [
        row for row in store.read("source_observations")
        if row["dataset"] == "results"
        and row["entity_key"] == "openligadb:ucl:2026:87412"
    ]
    assert len(result_rows) == 2
    assert {json.loads(row["observed_value"])["pointsTeam1"] for row in result_rows} == {0, 2}
    assert report["records_seen"] == 0
    assert json.loads(state_path.read_text(encoding="utf-8"))["parser_version"] == "2"

def test_load_retained_laliga_snapshot_verifies_hash_and_filters_la1(tmp_path, monkeypatch):
    payload = (
        "source_id,league_shortcut,league_season,match_id,record_hash\\n"
        "openligadb,la1,2026,85335,la-hash\\n"
        "openligadb,bl1,2026,90001,bl-hash\\n"
    ).encode("utf-8")
    snapshot = tmp_path / "provider_match_observations.csv"
    snapshot.write_bytes(payload)
    monkeypatch.setattr(
        openligadb_module,
        "RETAINED_LALIGA_SNAPSHOT_CSV_SHA256",
        hashlib.sha256(payload).hexdigest(),
    )
    monkeypatch.setattr(openligadb_module, "RETAINED_LALIGA_SNAPSHOT_TOTAL_ROWS", 2)
    monkeypatch.setattr(openligadb_module, "RETAINED_LALIGA_SNAPSHOT_LALIGA_ROWS", 1)

    rows, digest = load_retained_laliga_snapshot(snapshot, required=True)

    assert len(rows) == 1
    assert rows[0]["match_id"] == "85335"
    assert rows[0]["league_shortcut"] == "la1"
    assert digest == hashlib.sha256(payload).hexdigest()


def test_load_retained_laliga_snapshot_fails_closed_on_hash_mismatch(tmp_path, monkeypatch):
    snapshot = tmp_path / "provider_match_observations.csv"
    snapshot.write_text(
        "source_id,league_shortcut,league_season,match_id,record_hash\\n"
        "openligadb,la1,2026,85335,la-hash\\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(openligadb_module, "RETAINED_LALIGA_SNAPSHOT_CSV_SHA256", "0" * 64)

    with pytest.raises(RuntimeError, match="SHA-256 mismatch"):
        load_retained_laliga_snapshot(snapshot, required=True)


def test_load_retained_laliga_snapshot_requires_file_when_requested(tmp_path):
    with pytest.raises(RuntimeError, match="is missing"):
        load_retained_laliga_snapshot(tmp_path / "missing.csv", required=True)

