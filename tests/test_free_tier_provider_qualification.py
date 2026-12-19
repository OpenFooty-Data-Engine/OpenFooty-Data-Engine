import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from openfooty.free_tier_provider_qualification import (
    date_window, football_data_date_windows, load_target_definitions,
    REQUEST_ALLOCATION, classify_observation_window, has_complete_score_pair,
    lifecycle_evidence_key, normalize_fixture, parse_utc, provider_date_windows,
    qualify_datasportsapi, qualify_highlightly, target_for_competition,
)

TARGETS = load_target_definitions()


@pytest.fixture(autouse=True)
def _allow_legacy_datasportsapi_qualification_tests(monkeypatch, tmp_path):
    controls = json.loads(Path("config/source_controls.json").read_text(encoding="utf-8"))
    state = controls["sources"]["datasportsapi"]
    state["enabled"] = True
    state["excluded_operations"] = []
    state["activity_permissions"]["technical_evaluation"] = True
    control_path = tmp_path / "source_controls.json"
    control_path.write_text(json.dumps(controls), encoding="utf-8")
    monkeypatch.setattr("openfooty.source_control.CONFIG_PATH", control_path)


def test_parse_utc_requires_timezone_and_normalizes():
    assert parse_utc("2026-11-27T19:30:00+01:00") == "2026-11-27T18:30:00Z"
    assert parse_utc("2026-11-27T18:30:00Z") == "2026-11-27T18:30:00Z"
    assert parse_utc("2026-11-27T18:30:00") is None
    assert parse_utc(None) is None


def test_target_mapping_requires_competition_region_for_ambiguous_names():
    assert target_for_competition("Primera División", TARGETS) is None
    assert target_for_competition("Primera División", TARGETS, country="Spain") == "La Liga"
    assert target_for_competition("Primera División", TARGETS, country="Paraguay") is None
    assert target_for_competition("Premier League", TARGETS, country="England") == "Premier League"
    assert target_for_competition("Premier League", TARGETS, country="Libya") is None
    assert target_for_competition("LaLiga 2", TARGETS, country="Spain") == "Segunda División"
    assert target_for_competition("UEFA Europa Conference League", TARGETS, country="Europe") == "UEFA Conference League"
    assert target_for_competition("UEFA Champions League", TARGETS, country="World") == "UEFA Champions League"
    assert target_for_competition("World Cup", TARGETS, country="World") == "FIFA World Cup"
    assert target_for_competition("Premier League 2", TARGETS, country="England") is None


def test_datasports_competition_mapping_uses_native_competition_id():
    assert target_for_competition("Premier League", TARGETS, provider="datasportsapi",
                                  provider_competition_id="195828") == "Premier League"
    assert target_for_competition("Premier League", TARGETS, provider="datasportsapi",
                                  provider_competition_id="195839") is None
    assert target_for_competition("Primera División", TARGETS, provider="datasportsapi",
                                  provider_competition_id="49137") is None


def test_highlightly_preserves_competition_country():
    row = normalize_fixture("highlightly", {
        "id": 456, "league": {"id": 99, "name": "Premier League"},
        "country": {"name": "England"},
        "homeTeam": {"id": 3, "name": "Home"}, "awayTeam": {"id": 4, "name": "Away"},
        "date": "2026-11-28T20:00:00.000Z", "state": {"description": "Unknown"},
    })
    assert row["competition_country"] == "England"


def test_datasports_observation_preserves_ids_and_null_scores():
    row = normalize_fixture("datasportsapi", {
        "id": 123, "league": {"id": 9, "name": "Premier League"},
        "home": {"id": 1, "name": "Home FC"}, "away": {"id": 2, "name": "Away FC"},
        "startTime": "2026-11-27T18:30:00.000Z", "status": "notstarted",
        "homeScore": None, "awayScore": None,
    })
    assert row["provider_event_id"] == "123"
    assert row["provider_competition_id"] == "9"
    assert row["home_team_id"] == "1" and row["away_team_id"] == "2"
    assert row["kickoff_utc"] == "2026-11-27T18:30:00Z"
    assert row["home_score"] is None and row["identity_valid"] and row["time_valid"]


def test_highlightly_observation_preserves_unknown_status_and_null_score():
    row = normalize_fixture("highlightly", {
        "id": 456, "league": {"id": 99, "name": "Ligue 1"}, "country": {"name": "France"},
        "homeTeam": {"id": 3, "name": "Home"}, "awayTeam": {"id": 4, "name": "Away"},
        "date": "2026-11-28T20:00:00.000Z",
        "state": {"description": "Unknown", "score": {"current": None}},
    })
    assert row["provider_event_id"] == "456"
    assert row["lifecycle_raw"]["description"] == "Unknown"
    assert row["home_score"] is None and row["away_score"] is None


def test_football_data_observation_preserves_status_and_score():
    row = normalize_fixture("football_data", {
        "id": 789, "competition": {"id": 2021, "name": "Premier League"},
        "homeTeam": {"id": 10, "name": "Home"}, "awayTeam": {"id": 11, "name": "Away"},
        "utcDate": "2026-11-25T19:45:00Z", "status": "FINISHED",
        "season": {"id": 733, "startDate": "2026-08-01"},
        "score": {"fullTime": {"home": 2, "away": 1}},
    })
    assert row["provider_event_id"] == "789"
    assert row["provider_competition_id"] == "2021"
    assert row["provider_season_id"] == "733"
    assert row["lifecycle_raw"] == "FINISHED"
    assert row["home_score"] == 2 and row["away_score"] == 1



def test_provider_date_window_prioritizes_upcoming_and_stays_within_free_history():
    today = datetime.now(timezone.utc).date()
    window = date_window()
    assert len(window) == 15
    assert window[0] == today
    assert window[7] == today + timedelta(days=7)
    assert window[8] == today - timedelta(days=7)
    assert window[-1] == today - timedelta(days=1)


def test_football_data_queries_use_separate_windows_below_ten_day_limit():
    windows = football_data_date_windows()
    assert [name for name, _, _ in windows] == ["upcoming", "recent"]
    assert all((end - start).days < 10 for _, start, end in windows)

def test_provider_windows_reserve_recent_history_after_upcoming():
    today = datetime.now(timezone.utc).date()
    windows = provider_date_windows(today)
    assert [name for name, _ in windows] == ["upcoming", "recent"]
    assert windows[0][1][0] == today
    assert windows[0][1][-1] == today + timedelta(days=7)
    assert windows[1][1][0] == today - timedelta(days=7)
    assert windows[1][1][-1] == today - timedelta(days=1)
    assert REQUEST_ALLOCATION["datasportsapi"] == {"upcoming": 30, "recent": 15}
    assert REQUEST_ALLOCATION["highlightly"] == {"upcoming": 30, "recent": 15}
    assert sum(REQUEST_ALLOCATION["datasportsapi"].values()) == 45
    assert sum(REQUEST_ALLOCATION["highlightly"].values()) == 45
    assert sum(REQUEST_ALLOCATION["football_data"].values()) == 3


class _FakeResponse:
    status = 200
    headers = {"Content-Type": "application/json"}

    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def read(self):
        return self.body


def test_datasportsapi_uses_reserved_recent_window_without_live_requests(
    monkeypatch, tmp_path
):
    calls = []
    monkeypatch.setenv("DATASPORTSAPI_API_KEY", "test-key")
    monkeypatch.setattr(
        "openfooty.free_tier_provider_qualification.DATASPORTS_GAP", 0
    )

    def fake_opener(request, timeout):
        calls.append(request.full_url)
        return _FakeResponse(json.dumps({"data": [], "meta": {"complete": True}}).encode())

    result = qualify_datasportsapi(tmp_path, TARGETS, opener=fake_opener)
    assert result["requests_by_window"] == {"upcoming": 8, "recent": 7}
    assert result["requests_attempted"] == 15
    assert len(calls) == 15
    assert any("date=" in url and "2026-" in url for url in calls)


def test_highlightly_uses_reserved_recent_window_without_live_requests(
    monkeypatch, tmp_path
):
    calls = []
    monkeypatch.setenv("HIGHLIGHTLY_API_KEY", "test-key")

    def fake_opener(request, timeout):
        calls.append(request.full_url)
        body = {"data": [], "pagination": {"totalCount": 0}, "plan": {"tier": "BASIC"}}
        return _FakeResponse(json.dumps(body).encode())

    result = qualify_highlightly(tmp_path, TARGETS, opener=fake_opener)
    assert result["requests_by_window"] == {"upcoming": 8, "recent": 7}
    assert result["requests_attempted"] == 15
    assert len(calls) == 15

def test_recent_score_pair_diagnostics_do_not_infer_finality():
    today = datetime(2026, 11, 27).date()
    completed = {
        "kickoff_utc": "2026-11-26T19:00:00Z",
        "home_score": 2,
        "away_score": 1,
        "lifecycle_raw": "FINISHED",
        "identity_valid": True,
        "time_valid": True,
    }
    scheduled_with_score = {
        "kickoff_utc": "2026-11-28T19:00:00Z",
        "home_score": 0,
        "away_score": 0,
        "lifecycle_raw": "SCHEDULED",
        "identity_valid": True,
        "time_valid": True,
    }
    missing_score = {
        "kickoff_utc": "2026-11-26T20:00:00Z",
        "home_score": None,
        "away_score": None,
        "lifecycle_raw": {"state": "unknown"},
    }

    assert classify_observation_window(completed, today) == "recent"
    assert classify_observation_window(scheduled_with_score, today) == "upcoming"
    assert classify_observation_window(missing_score, today) == "recent"
    assert has_complete_score_pair(completed) is True
    assert has_complete_score_pair(scheduled_with_score) is True
    assert has_complete_score_pair(missing_score) is False
    assert lifecycle_evidence_key(completed) == '"FINISHED"'
    assert lifecycle_evidence_key(missing_score) == '{"state": "unknown"}'


def test_datasportsapi_paginates_dates_round_robin(monkeypatch, tmp_path):
    from urllib.parse import parse_qs, urlparse

    calls = []
    monkeypatch.setenv("DATASPORTSAPI_API_KEY", "test-key")
    monkeypatch.setattr(
        "openfooty.free_tier_provider_qualification.DATASPORTS_GAP", 0
    )

    def fake_opener(request, timeout):
        calls.append(request.full_url)
        query = parse_qs(urlparse(request.full_url).query)
        has_cursor = "cursor" in query
        body = {"data": [], "meta": {
            "complete": has_cursor,
            "nextCursor": None if has_cursor else f"next-{query['date'][0]}",
        }}
        return _FakeResponse(json.dumps(body).encode())

    result = qualify_datasportsapi(tmp_path, TARGETS, opener=fake_opener)
    today = datetime.now(timezone.utc).date()
    upcoming = [
        url for url in calls
        if today <= datetime.fromisoformat(parse_qs(urlparse(url).query)["date"][0]).date()
        <= today + timedelta(days=7)
    ]
    first_round_dates = [
        parse_qs(urlparse(url).query)["date"][0] for url in upcoming[:8]
    ]
    assert first_round_dates == [
        (today + timedelta(days=offset)).isoformat() for offset in range(8)
    ]
    assert result["requests_by_window"] == {"upcoming": 16, "recent": 14}
    assert result["unqueried_dates"] == []
    assert result["date_coverage"][today.isoformat()]["requests"] == 2


def test_highlightly_paginates_dates_round_robin(monkeypatch, tmp_path):
    from urllib.parse import parse_qs, urlparse

    calls = []
    monkeypatch.setenv("HIGHLIGHTLY_API_KEY", "test-key")

    def fake_opener(request, timeout):
        calls.append(request.full_url)
        body = {
            "data": [{}],
            "pagination": {"totalCount": 2},
            "plan": {"tier": "BASIC"},
        }
        return _FakeResponse(json.dumps(body).encode())

    result = qualify_highlightly(tmp_path, TARGETS, opener=fake_opener)
    today = datetime.now(timezone.utc).date()
    upcoming = [
        url for url in calls
        if today <= datetime.fromisoformat(parse_qs(urlparse(url).query)["date"][0]).date()
        <= today + timedelta(days=7)
    ]
    first_round_dates = [
        parse_qs(urlparse(url).query)["date"][0] for url in upcoming[:8]
    ]
    assert first_round_dates == [
        (today + timedelta(days=offset)).isoformat() for offset in range(8)
    ]
    assert result["requests_by_window"] == {"upcoming": 16, "recent": 14}
    assert result["unqueried_dates"] == []
    assert result["date_coverage"][today.isoformat()]["requests"] == 2


def test_football_data_effective_request_cap_is_reported(monkeypatch, tmp_path):
    from openfooty import free_tier_provider_qualification as qualification

    calls = []
    monkeypatch.setenv("FOOTBALL_DATA_API_TOKEN", "test-token")
    monkeypatch.setattr(qualification, "FOOTBALL_DATA_GAP", 0)
    monkeypatch.setattr(qualification, "FOOTBALL_DATA_CAP", 2)
    monkeypatch.setitem(
        qualification.REQUEST_ALLOCATION,
        "football_data",
        {"catalogue": 1, "upcoming": 1},
    )
    today = datetime.now(timezone.utc).date()
    monkeypatch.setattr(
        qualification,
        "football_data_date_windows",
        lambda: [("upcoming", today, today + timedelta(days=7))],
    )

    catalogue = {
        "competitions": [{
            "id": 2021,
            "code": "PL",
            "name": "Premier League",
            "area": {"name": "England"},
            "currentSeason": {"id": 2502, "startDate": "2026-08-01"},
        }]
    }
    matches = {
        "matches": [{
            "id": 987654,
            "competition": {"id": 2021, "name": "Premier League"},
            "area": {"name": "England"},
            "homeTeam": {"id": 1, "name": "Home FC"},
            "awayTeam": {"id": 2, "name": "Away FC"},
            "utcDate": (today + timedelta(days=1)).isoformat() + "T18:00:00Z",
            "status": "TIMED",
            "season": {"id": 2502},
            "score": {"fullTime": {"home": None, "away": None}},
        }],
        "resultSet": {"count": 1},
    }
    payloads = [catalogue, matches]

    def fake_opener(request, timeout):
        calls.append(request.full_url)
        return _FakeResponse(json.dumps(payloads[len(calls) - 1]).encode())

    result = qualification.qualify_football_data(tmp_path, TARGETS, opener=fake_opener)

    assert len(calls) == 2
    assert result["requests_attempted"] == 2
    assert result["request_cap"] == 2
    assert result["request_allocation"] == {"catalogue": 1, "upcoming": 1}
    assert result["requests_by_window"] == {
        "catalogue": 1, "upcoming": 1, "recent": 0
    }
    assert "maximum 2 calls" in result["rate_limit_policy"]
