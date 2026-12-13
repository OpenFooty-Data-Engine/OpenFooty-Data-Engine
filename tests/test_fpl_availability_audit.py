from datetime import datetime, timezone

from scripts.audit_fpl_availability import build_report, optional_chance, parse_utc


def test_parse_utc_rejects_naive_timestamps():
    try:
        parse_utc("2026-11-25T10:00:00", "news_added")
    except ValueError as exc:
        assert "Timezone-naive" in str(exc)
    else:
        raise AssertionError("naive timestamp must be rejected")


def test_optional_chance_preserves_null_and_rejects_unknown_values():
    errors = []
    assert optional_chance(None, "chance", errors) is None
    assert optional_chance(75, "chance", errors) == 75
    assert optional_chance(80, "chance", errors) is None
    assert errors == ["chance: unexpected chance value 80"]


def test_build_report_emits_only_aggregate_team_availability():
    payload = {
        "teams": [{"id": 1, "name": "Example FC"}],
        "events": [{
            "id": 12,
            "name": "Gameweek 12",
            "deadline_time": "2026-11-27T18:30:00Z",
        }],
        "elements": [
            {
                "id": 101,
                "team": 1,
                "element_type": 1,
                "status": "i",
                "chance_of_playing_this_round": 0,
                "chance_of_playing_next_round": 25,
                "news_added": "2026-11-24T10:00:00Z",
                "web_name": "Must not appear",
                "news": "Private free text must not appear",
            },
            {
                "id": 102,
                "team": 1,
                "element_type": 3,
                "status": "a",
                "chance_of_playing_this_round": None,
                "chance_of_playing_next_round": None,
                "news_added": None,
                "web_name": "Another name must not appear",
            },
        ],
    }
    raw = b'{"fixture":"synthetic"}'
    retrieved = datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc)
    report = build_report(payload, raw, retrieved)

    assert report["player_record_count"] == 2
    assert report["unique_player_id_count"] == 2
    assert report["teams"][0]["status_counts"] == {"i": 1, "a": 1}
    assert report["teams"][0]["position_status_counts"] == {
        "1": {"i": 1},
        "3": {"a": 1},
    }
    assert report["teams"][0]["position_chance_next_round_counts"] == {
        "1": {"25": 1},
        "3": {"null": 1},
    }
    assert report["teams"][0]["chance_next_round_counts"] == {"25": 1, "null": 1}
    assert report["teams"][0]["latest_news_added_utc"] == "2026-11-24T10:00:00Z"
    rendered = str(report)
    assert "Must not appear" not in rendered
    assert "Private free text" not in rendered
    assert "Another name" not in rendered


def test_build_report_flags_unknown_status_and_duplicate_player_ids():
    payload = {
        "teams": [{"id": 1, "name": "Example FC"}],
        "events": [{
            "id": 12,
            "name": "Gameweek 12",
            "deadline_time": "2026-11-27T18:30:00Z",
        }],
        "elements": [
            {"id": 1, "team": 1, "status": "x"},
            {"id": 1, "team": 1, "status": "a"},
        ],
    }
    report = build_report(
        payload,
        b"{}",
        datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
    )
    assert report["overall_pass"] is False
    assert report["unknown_status_counts"] == {"x": 1}
    assert any("Duplicate player id" in error for error in report["errors"])


def test_build_report_passes_complete_twenty_team_snapshot():
    teams = [{"id": team_id, "name": f"Club {team_id}"} for team_id in range(1, 21)]
    elements = [
        {
            "id": team_id,
            "team": team_id,
            "element_type": 1,
            "status": "a",
            "chance_of_playing_this_round": None,
            "chance_of_playing_next_round": None,
            "news_added": None,
        }
        for team_id in range(1, 21)
    ]
    payload = {
        "teams": teams,
        "elements": elements,
        "events": [{"id": 12, "name": "Gameweek 12", "deadline_time": "2026-11-27T18:30:00Z"}],
    }
    report = build_report(
        payload,
        b'{"snapshot":"complete"}',
        datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
    )
    assert report["overall_pass"] is True
    assert report["team_count"] == 20
    assert report["player_record_count"] == 20
    assert report["missing_news_timestamp_count"] == 20



def test_build_report_fails_when_position_type_is_missing():
    payload = {
        "teams": [{"id": 1, "name": "Example FC"}],
        "events": [{"id": 12, "name": "Gameweek 12", "deadline_time": "2026-11-27T18:30:00Z"}],
        "elements": [{"id": 101, "team": 1, "status": "a"}],
    }
    report = build_report(
        payload,
        b"{}",
        datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
    )
    assert report["overall_pass"] is False
    assert report["teams"][0]["missing_position_count"] == 1
