import json
from datetime import datetime

import pytest

from openfooty.adapters.fpl_availability import append_snapshot, build_snapshot, load_archive_index
from openfooty.fpl_pre_match_availability import (
    build_pre_match_availability_observations,
    load_latest_pre_match_snapshot,
)


def _payload(*, news_added="2026-11-24T08:00:00Z"):
    return {
        "teams": [
            {"id": 1, "name": "Home Club"},
            {"id": 2, "name": "Away Club"},
        ],
        "events": [
            {
                "id": 12,
                "name": "Gameweek 12",
                "deadline_time": "2026-11-27T18:30:00Z",
                "finished": False,
                "is_current": False,
                "is_next": True,
            }
        ],
        "elements": [
            {
                "id": 101,
                "team": 1,
                "element_type": 1,
                "status": "i",
                "chance_of_playing_this_round": 0,
                "chance_of_playing_next_round": 25,
                "news_added": news_added,
                "minutes": 900,
                "starts": 10,
            },
            {
                "id": 102,
                "team": 1,
                "element_type": 3,
                "status": "d",
                "chance_of_playing_this_round": 50,
                "chance_of_playing_next_round": None,
                "news_added": None,
                "minutes": 700,
                "starts": 8,
            },
            {
                "id": 201,
                "team": 2,
                "element_type": 2,
                "status": "a",
                "chance_of_playing_this_round": 100,
                "chance_of_playing_next_round": 100,
                "news_added": "2026-11-24T09:00:00Z",
                "minutes": 810,
                "starts": 9,
            },
        ],
    }


def _append(archive, retrieved_at, *, payload=None):
    payload = payload or _payload()
    raw = json.dumps(payload, sort_keys=True).encode()
    snapshot, _ = build_snapshot(
        payload,
        raw,
        datetime.fromisoformat(retrieved_at.replace("Z", "+00:00")),
    )
    index = load_archive_index(archive)
    append_snapshot(archive, index, snapshot)
    return snapshot


def _target(*, competition="eng.1", kickoff="2026-11-28T12:00:00Z"):
    return {
        "fixture_id": "eng.1:target-1",
        "competition_id": competition,
        "home_team_id": "canonical-home",
        "away_team_id": "canonical-away",
        "kickoff_utc": kickoff,
        "retrieved_at_utc": "2026-11-25T11:00:00Z",
    }


def _mapping():
    return {"canonical-home": 1, "canonical-away": 2}


def test_latest_verified_snapshot_strictly_before_kickoff_is_selected(tmp_path):
    _append(tmp_path, "2026-11-24T10:00:00Z")
    _append(tmp_path, "2026-11-29T10:00:00Z")
    snapshot, provenance = load_latest_pre_match_snapshot(
        tmp_path, "2026-11-28T12:00:00Z"
    )
    assert snapshot["retrieved_at_utc"] == "2026-11-24T10:00:00Z"
    assert provenance["age_seconds_at_kickoff"] > 0


def test_snapshot_at_target_kickoff_is_not_eligible(tmp_path):
    _append(tmp_path, "2026-11-28T12:00:00Z")
    with pytest.raises(LookupError, match="No verified FPL snapshot"):
        load_latest_pre_match_snapshot(tmp_path, "2026-11-28T12:00:00Z")


def test_aggregate_observations_preserve_status_position_and_missingness(tmp_path):
    _append(tmp_path, "2026-11-25T10:00:00Z")
    report = build_pre_match_availability_observations(
        tmp_path, _target(), canonical_team_to_fpl_id=_mapping()
    )
    assert report["home_team"]["status_counts"] == {"d": 1, "i": 1}
    assert report["home_team"]["position_status_counts"] == {
        "1": {"i": 1},
        "3": {"d": 1},
    }
    assert report["home_team"]["missing_chance_count"] == 1
    assert report["home_team"]["missing_news_timestamp_count"] == 1
    assert report["home_team"]["season_minutes_by_chance_next_round"] == {
        "25": 900,
        "null": 700,
    }
    assert report["home_team"]["season_starts_by_chance_next_round"] == {
        "25": 10,
        "null": 8,
    }
    assert report["home_team"]["season_minutes_by_position_and_chance_next_round"] == {
        "1": {"25": 900},
        "3": {"null": 700},
    }
    assert report["home_team"]["season_starts_by_position_and_chance_next_round"] == {
        "1": {"25": 10},
        "3": {"null": 8},
    }
    assert report["home_team"]["missing_season_minutes_count"] == 0
    assert report["home_team"]["missing_season_starts_count"] == 0
    assert report["away_team"]["status_counts"] == {"a": 1}
    assert report["away_team"]["season_minutes_by_chance_next_round"] == {"100": 810}
    assert report["team_impact_score"] is None
    assert report["prediction_use"] is False
    assert report["model_weight_activation"] is False


def test_fpl_observation_is_not_applied_outside_premier_league(tmp_path):
    report = build_pre_match_availability_observations(
        tmp_path,
        _target(competition="fra.1"),
        canonical_team_to_fpl_id=_mapping(),
    )
    assert report["supported"] is False
    assert report["fixture_id"] == "eng.1:target-1"
    assert report["competition_id"] == "fra.1"
    assert report["home_team_id"] == "canonical-home"
    assert report["away_team_id"] == "canonical-away"
    assert report["team_impact_score"] is None


def test_snapshot_tampering_is_detected(tmp_path):
    _append(tmp_path, "2026-11-25T10:00:00Z")
    index = json.loads((tmp_path / "archive_index.json").read_text())
    path = tmp_path / index["snapshots"][0]["path"]
    payload = json.loads(path.read_text())
    payload["players"][0]["status"] = "a"
    path.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="snapshot SHA-256 mismatch"):
        load_latest_pre_match_snapshot(tmp_path, "2026-11-28T12:00:00Z")


def test_caller_supplied_freshness_threshold_is_reported(tmp_path):
    _append(tmp_path, "2026-11-25T10:00:00Z")
    report = build_pre_match_availability_observations(
        tmp_path,
        _target(),
        canonical_team_to_fpl_id=_mapping(),
        max_age_seconds=3600,
    )
    assert report["freshness"]["is_stale"] is True
    assert report["coverage_status"] == "stale_snapshot"


def test_future_news_timestamp_is_rejected_by_snapshot_verification(tmp_path):
    _append(
        tmp_path,
        "2026-11-25T10:00:00Z",
        payload=_payload(news_added="2026-11-26T08:00:00Z"),
    )
    with pytest.raises(ValueError, match="future-dated news_added"):
        load_latest_pre_match_snapshot(tmp_path, "2026-11-28T12:00:00Z")


def test_missing_season_minutes_and_starts_are_counted_without_imputation(tmp_path):
    payload = _payload()
    payload["elements"][1]["minutes"] = None
    payload["elements"][1]["starts"] = None
    _append(tmp_path, "2026-11-25T10:00:00Z", payload=payload)
    report = build_pre_match_availability_observations(
        tmp_path, _target(), canonical_team_to_fpl_id=_mapping()
    )
    home = report["home_team"]
    assert home["missing_season_minutes_count"] == 1
    assert home["missing_season_starts_count"] == 1
    assert home["season_minutes_by_chance_next_round"] == {"25": 900}
    assert home["season_starts_by_chance_next_round"] == {"25": 10}
    assert report["team_impact_score"] is None


@pytest.mark.parametrize("invalid_age", [True, False, 1.5, "3600", -1])
def test_invalid_freshness_age_type_or_value_is_rejected(tmp_path, invalid_age):
    _append(tmp_path, "2026-11-25T10:00:00Z")
    with pytest.raises(ValueError, match="non-negative integer or None"):
        build_pre_match_availability_observations(
            tmp_path,
            _target(),
            canonical_team_to_fpl_id=_mapping(),
            max_age_seconds=invalid_age,
        )


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        ("player_id", "invalid or duplicate player IDs"),
        ("team_id", "invalid or duplicate team IDs"),
        ("player_team_id", "unmapped team ID"),
        ("chance", "invalid chance_of_playing_this_round"),
    ],
)
def test_snapshot_verification_rejects_boolean_ids_and_chance_values(
    tmp_path, mutation, message
):
    from openfooty.fpl_pre_match_availability import _snapshot_digest

    _append(tmp_path, "2026-11-25T10:00:00Z")
    index_path = tmp_path / "archive_index.json"
    index = json.loads(index_path.read_text())
    snapshot_path = tmp_path / index["snapshots"][0]["path"]
    snapshot = json.loads(snapshot_path.read_text())

    if mutation == "player_id":
        snapshot["players"][0]["element_id"] = True
    elif mutation == "team_id":
        snapshot["team_summaries"][0]["team_id"] = True
    elif mutation == "player_team_id":
        snapshot["players"][0]["team_id"] = True
    else:
        snapshot["players"][0]["chance_of_playing_this_round"] = False

    snapshot["snapshot_sha256"] = _snapshot_digest(snapshot)
    snapshot_path.write_text(json.dumps(snapshot), encoding="utf-8")
    index["snapshots"][0]["snapshot_sha256"] = snapshot["snapshot_sha256"]
    index_path.write_text(json.dumps(index), encoding="utf-8")

    with pytest.raises(ValueError, match=message):
        load_latest_pre_match_snapshot(tmp_path, "2026-11-28T12:00:00Z")
