import json
from datetime import datetime, timezone

import pytest

from openfooty.adapters import fpl_availability as adapter


def sample_payload(*, unknown_status=False, future_news=False, duplicate_id=False):
    teams = [{"id": i, "name": f"Team {i}"} for i in range(1, 21)]
    elements = []
    for team_id in range(1, 21):
        player_id = team_id
        if duplicate_id and team_id == 20:
            player_id = 1
        elements.append({
            "id": player_id,
            "team": team_id,
            "element_type": 3,
            "status": "x" if unknown_status and team_id == 1 else "a",
            "chance_of_playing_this_round": 100,
            "chance_of_playing_next_round": None if team_id == 1 else 100,
            "news_added": (
                "2026-11-26T00:00:00Z"
                if future_news and team_id == 1
                else None if team_id == 2
                else "2026-11-24T12:00:00Z"
            ),
            "minutes": 900,
            "starts": 10,
            "first_name": "Private",
            "second_name": "Name",
            "web_name": "Must not be stored",
            "news": "Free-text injury note must not be stored",
            "now_cost": 100,
            "total_points": 99,
        })
    return {
        "teams": teams,
        "elements": elements,
        "events": [{
            "id": 14,
            "deadline_time": "2026-11-25T18:00:00Z",
            "finished": False,
            "is_current": True,
            "is_next": False,
            "name": "Gameweek 14",
        }],
    }


def test_build_snapshot_stores_only_minimal_player_availability_fields():
    payload = sample_payload()
    snapshot, report = adapter.build_snapshot(
        payload,
        b'{"raw":"payload"}',
        datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
    )
    assert report["team_count"] == 20
    assert report["player_record_count"] == 20
    assert report["unique_player_id_count"] == 20
    assert report["missing_news_timestamp_count"] == 1
    assert report["overall_pass"] is True

    player = snapshot["players"][0]
    assert set(player) == {
        "element_id",
        "team_id",
        "team_name",
        "element_type",
        "status",
        "chance_of_playing_this_round",
        "chance_of_playing_next_round",
        "news_added_utc",
        "minutes",
        "starts",
    }
    rendered = json.dumps(snapshot)
    assert "Must not be stored" not in rendered
    assert "Free-text injury note" not in rendered
    assert "Private" not in rendered
    assert "now_cost" not in rendered
    assert "total_points" not in rendered


def test_build_snapshot_preserves_unknown_status_but_fails_validation():
    snapshot, report = adapter.build_snapshot(
        sample_payload(unknown_status=True),
        b"{}",
        datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
    )
    assert snapshot["players"][0]["status"] == "x"
    assert report["unknown_status_counts"] == {"x": 1}
    assert report["overall_pass"] is False


def test_build_snapshot_flags_future_news_timestamp():
    _snapshot, report = adapter.build_snapshot(
        sample_payload(future_news=True),
        b"{}",
        datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
    )
    assert report["future_news_timestamp_count"] == 1
    assert report["overall_pass"] is False


def test_build_snapshot_flags_duplicate_player_ids():
    snapshot, report = adapter.build_snapshot(
        sample_payload(duplicate_id=True),
        b"{}",
        datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
    )
    assert len(snapshot["players"]) == 20
    assert report["unique_player_id_count"] == 19
    assert any("Duplicate player id" in error for error in report["errors"])
    assert report["overall_pass"] is False


def test_append_snapshot_is_append_only_and_refuses_overwrite(tmp_path):
    snapshot, _report = adapter.build_snapshot(
        sample_payload(),
        b"{}",
        datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
    )
    index = adapter.load_archive_index(tmp_path)
    path = adapter.append_snapshot(tmp_path, index, snapshot)
    assert (tmp_path / path).exists()
    assert len(index["snapshots"]) == 1
    with pytest.raises(FileExistsError, match="Refusing to overwrite"):
        adapter.append_snapshot(tmp_path, index, snapshot)


def test_collect_snapshot_uses_source_gate_and_writes_aggregate_report(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(adapter, "require_source_operation", lambda *a, **k: None)
    monkeypatch.setattr(adapter, "source_permission_snapshot", lambda *a, **k: {"source_id": "fpl"})
    payload = sample_payload()
    report = adapter.collect_snapshot(
        tmp_path / "archive",
        output_dir=tmp_path / "diagnostics",
        fetcher=lambda: (
            payload,
            b'{"raw":"payload"}',
            datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
        ),
    )
    assert report["overall_pass"] is True
    assert report["archive_snapshot_count"] == 1
    assert report["source_permissions"] == {"source_id": "fpl"}
    rendered = json.dumps(report)
    assert "Must not be stored" not in rendered
    assert "Free-text injury note" not in rendered
    assert "element_id" not in rendered


def test_fetch_payload_does_not_bypass_forbidden_access():
    import urllib.error

    calls = []

    def forbidden(*args, **kwargs):
        calls.append(1)
        raise urllib.error.HTTPError(
            "https://fantasy.premierleague.com", 403, "Forbidden", {}, None
        )

    with pytest.raises(urllib.error.HTTPError):
        adapter.fetch_payload(opener=forbidden, sleeper=lambda _seconds: None)
    assert len(calls) == 1


def test_boolean_team_and_player_ids_are_rejected_as_non_integer_ids():
    payload = sample_payload()
    payload["teams"][0]["id"] = True
    snapshot, report = adapter.build_snapshot(
        payload,
        b"{}",
        datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
    )
    assert report["overall_pass"] is False
    assert any("team row is missing an integer id" in error for error in report["errors"])

    payload = sample_payload()
    payload["elements"][0]["id"] = True
    snapshot, report = adapter.build_snapshot(
        payload,
        b"{}",
        datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
    )
    assert report["overall_pass"] is False
    assert any("has no integer id" in error for error in report["errors"])
