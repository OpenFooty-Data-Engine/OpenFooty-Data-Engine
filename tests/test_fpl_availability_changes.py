import json
from datetime import datetime, timezone

import pytest

from openfooty.adapters.fpl_availability import (
    append_snapshot,
    build_snapshot,
    load_archive_index,
)
from scripts.audit_fpl_availability_changes import (
    build_change_report,
    load_latest_verified_pair,
)


def _payload(status, chance, news_added):
    return {
        "teams": [{"id": 1, "name": "Example FC"}],
        "events": [{"id": 12, "deadline_time": "2026-11-27T18:30:00Z"}],
        "elements": [
            {
                "id": 101,
                "team": 1,
                "element_type": 3,
                "status": status,
                "chance_of_playing_this_round": None,
                "chance_of_playing_next_round": chance,
                "news_added": news_added,
                "minutes": 900,
                "starts": 10,
            },
            {
                "id": 102,
                "team": 1,
                "element_type": 2,
                "status": "a",
                "chance_of_playing_this_round": 100,
                "chance_of_playing_next_round": 100,
                "news_added": None,
                "minutes": 500,
                "starts": 6,
            },
        ],
    }


def _append(archive, retrieved, payload):
    snapshot, _ = build_snapshot(
        payload,
        json.dumps(payload, sort_keys=True).encode(),
        datetime.fromisoformat(retrieved.replace("Z", "+00:00")),
    )
    index = load_archive_index(archive)
    append_snapshot(archive, index, snapshot)
    return snapshot


def test_change_report_counts_status_chance_and_news_updates_without_player_ids():
    old = {
        "source_id": "fpl",
        "season_label": "2026/27",
        "snapshot_id": "2026-11-25T23:00:00Z",
        "retrieved_at_utc": "2026-11-25T23:00:00Z",
        "payload_sha256": "old-payload",
        "snapshot_sha256": "old-snapshot",
        "team_summaries": [{"team_id": 1}],
        "players": [
            {"element_id": 101, "status": "a", "chance_of_playing_this_round": None,
             "chance_of_playing_next_round": 100, "news_added_utc": None,
             "minutes": 900, "starts": 10, "team_id": 1, "element_type": 3},
        ],
        "validation": {"missing_news_timestamp_count": 1, "errors": [],
                       "future_news_timestamp_count": 0},
    }
    new = {
        **old,
        "snapshot_id": "2026-11-26T23:00:00Z",
        "retrieved_at_utc": "2026-11-26T23:00:00Z",
        "players": [
            {"element_id": 101, "status": "d", "chance_of_playing_this_round": None,
             "chance_of_playing_next_round": 75, "news_added_utc": "2026-11-26T20:00:00Z",
             "minutes": 900, "starts": 10, "team_id": 1, "element_type": 3},
        ],
        "validation": {"missing_news_timestamp_count": 0, "errors": [],
                       "future_news_timestamp_count": 0},
    }
    report = build_change_report(old, new)
    assert report["coverage"]["matched_player_records"] == 1
    assert report["coverage"]["player_records_added"] == 0
    assert report["coverage"]["player_records_removed"] == 0
    assert report["changes"]["player_records_with_any_tracked_change"] == 1
    assert report["changes"]["field_change_counts"]["status"] == 1
    assert report["changes"]["field_change_counts"]["chance_of_playing_next_round"] == 1
    assert report["changes"]["field_change_counts"]["news_added_utc"] == 1
    assert report["changes"]["status_transition_counts"] == {"a -> d": 1}
    assert report["changes"]["chance_of_playing_next_round_transition_counts"] == {"100 -> 75": 1}
    assert report["privacy_boundary"]["player_ids_emitted"] is False
    assert "element_id" not in json.dumps(report)


def test_change_report_rejects_non_chronological_or_cross_season_snapshots():
    base = {
        "source_id": "fpl",
        "season_label": "2026/27",
        "snapshot_id": "2026-11-25T23:00:00Z",
        "retrieved_at_utc": "2026-11-25T23:00:00Z",
        "players": [],
        "team_summaries": [],
        "validation": {},
    }
    with pytest.raises(ValueError, match="strictly chronological"):
        build_change_report(base, base)
    later = {**base, "retrieved_at_utc": "2026-11-26T23:00:00Z"}
    with pytest.raises(ValueError, match="different seasons"):
        build_change_report(base, {**later, "season_label": "2025/26"})


def test_archive_loader_requires_two_verified_snapshots_and_detects_tampering(tmp_path):
    first = _append(
        tmp_path, "2026-11-25T23:00:00Z", _payload("a", 100, None)
    )
    with pytest.raises(LookupError, match="At least two"):
        load_latest_verified_pair(tmp_path)

    _append(
        tmp_path, "2026-11-26T23:00:00Z",
        _payload("d", 75, "2026-11-26T20:00:00Z"),
    )
    older, newer = load_latest_verified_pair(tmp_path)
    assert older["snapshot_sha256"] == first["snapshot_sha256"]
    assert newer["retrieved_at_utc"] == "2026-11-26T23:00:00Z"

    index = json.loads((tmp_path / "archive_index.json").read_text())
    path = tmp_path / index["snapshots"][-1]["path"]
    changed = json.loads(path.read_text())
    changed["players"][0]["status"] = "a"
    path.write_text(json.dumps(changed))
    with pytest.raises(ValueError, match="snapshot SHA-256 mismatch"):
        load_latest_verified_pair(tmp_path)
