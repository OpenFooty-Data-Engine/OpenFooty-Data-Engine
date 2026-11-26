from openfooty.free_tier_provider_qualification import normalize_fixture, parse_utc, target_for_competition

TARGETS = ["Premier League", "LaLiga", "Segunda División", "Bundesliga", "2. Bundesliga",
           "Serie A", "Serie B", "Ligue 1", "Ligue 2", "UEFA Champions League",
           "UEFA Europa League", "UEFA Conference League", "Eredivisie", "Primeira Liga",
           "Premiership", "Süper Lig"]


def test_parse_utc_requires_timezone_and_normalizes():
    assert parse_utc("2026-11-27T19:30:00+01:00") == "2026-11-27T18:30:00Z"
    assert parse_utc("2026-11-27T18:30:00Z") == "2026-11-27T18:30:00Z"
    assert parse_utc("2026-11-27T18:30:00") is None
    assert parse_utc(None) is None


def test_target_mapping_is_exact_after_normalization():
    assert target_for_competition("Primera División", TARGETS) == "LaLiga"
    assert target_for_competition("UEFA Europa Conference League", TARGETS) == "UEFA Conference League"
    assert target_for_competition("Premier League 2", TARGETS) is None


def test_datasports_observation_preserves_ids_and_null_scores():
    row = normalize_fixture("datasportsapi", {
        "id": 123, "league": {"id": 9, "name": "Premier League"},
        "home": {"id": 1, "name": "Home FC"}, "away": {"id": 2, "name": "Away FC"},
        "startTime": "2026-11-27T18:30:00.000Z", "status": "notstarted",
        "homeScore": None, "awayScore": None,
    })
    assert row["provider_event_id"] == "123"
    assert row["home_team_id"] == "1" and row["away_team_id"] == "2"
    assert row["kickoff_utc"] == "2026-11-27T18:30:00Z"
    assert row["home_score"] is None and row["identity_valid"] and row["time_valid"]


def test_highlightly_observation_preserves_unknown_status_and_null_score():
    row = normalize_fixture("highlightly", {
        "id": 456, "league": {"id": 99, "name": "Ligue 1"},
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
        "score": {"fullTime": {"home": 2, "away": 1}},
    })
    assert row["provider_event_id"] == "789"
    assert row["lifecycle_raw"] == "FINISHED"
    assert row["home_score"] == 2 and row["away_score"] == 1
