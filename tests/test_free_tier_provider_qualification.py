from datetime import datetime, timedelta, timezone

from openfooty.free_tier_provider_qualification import (
    date_window, football_data_date_windows, load_target_definitions, load_targets,
    normalize_fixture, parse_utc, target_for_competition,
)

TARGETS = load_target_definitions()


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
