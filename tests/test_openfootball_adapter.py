from openfooty.adapters.openfootball import OpenFootballAdapter


def test_parse_season_preserves_source_local_time_and_missing_result():
    adapter = OpenFootballAdapter()
    payload = {
        "name": "English Premier League 2026/27",
        "matches": [
            {
                "round": "Matchday 1",
                "date": "2026-08-21",
                "time": "20:00",
                "team1": "Arsenal FC",
                "team2": "Coventry City FC",
                "score": {"ht": [2, 0], "ft": [3, 0]},
            },
            {
                "round": "Matchday 12",
                "date": "2026-11-28",
                "time": "15:00",
                "team1": "Leeds United FC",
                "team2": "Coventry City FC",
            },
        ],
    }

    rows = adapter.parse_season(
        payload,
        competition_id="eng-pl",
        season_id="eng-pl:2026-27",
        country="England",
        source_url="https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/en.1.json",
        retrieved_at_utc="2026-11-17T07:00:00Z",
    )

    assert rows["competitions"][0]["name"] == "English Premier League 2026/27"
    assert len(rows["teams"]) == 3
    assert len(rows["fixtures"]) == 2
    assert rows["fixtures"][1]["kickoff_date"] == "2026-11-28"
    assert rows["fixtures"][1]["kickoff_time_local"] == "15:00"
    assert rows["fixtures"][1]["kickoff_timezone"] == ""
    assert rows["fixtures"][0]["status"] == "completed"
    assert rows["fixtures"][1]["status"] == "unknown"
    assert rows["results"][0]["home_score"] == "3"
    assert rows["results"][0]["half_time_away_score"] == "0"
    assert rows["fixtures"][0]["source_id"] == "openfootball_football_json"


def test_invalid_or_missing_scores_do_not_create_results():
    adapter = OpenFootballAdapter()
    payload = {
        "name": "Test League",
        "matches": [{
            "date": "2026-11-28",
            "team1": "Home FC",
            "team2": "Away FC",
            "score": {"ft": [2, "1"]},
        }],
    }
    rows = adapter.parse_season(
        payload,
        competition_id="test-league",
        season_id="test-league:2026-27",
        country="Testland",
        source_url="https://example.invalid/test.json",
        retrieved_at_utc="2026-11-17T07:00:00Z",
    )
    assert rows["results"] == []
    assert rows["fixtures"][0]["status"] == "unknown"


def test_openfootball_rows_flatten_into_shared_observations():
    from openfooty.adapters.openfootball import flatten_shared_observations

    adapter = OpenFootballAdapter()
    rows = adapter.parse_season(
        {
            "name": "Test League",
            "matches": [{
                "date": "2026-11-28",
                "time": "15:00",
                "team1": "Home FC",
                "team2": "Away FC",
                "score": {"ht": [1, 0], "ft": [2, 1]},
            }],
        },
        competition_id="test-league",
        season_id="test-league:2026-27",
        country="Testland",
        source_url="https://example.invalid/test.json",
        retrieved_at_utc="2026-11-20T10:00:00Z",
    )

    observations = flatten_shared_observations(rows)
    fixture_id = rows["fixtures"][0]["fixture_id"]
    fixture_fields = {
        item["field_name"]: item["observed_value"]
        for item in observations
        if item["dataset"] == "fixtures" and item["entity_key"] == fixture_id
    }
    result_fields = {
        item["field_name"]: item["observed_value"]
        for item in observations
        if item["dataset"] == "results"
    }

    assert fixture_fields["kickoff_date"] == "2026-11-28"
    assert fixture_fields["home_team_id"] == rows["fixtures"][0]["home_team_id"]
    assert result_fields["home_score"] == "2"
    assert result_fields["half_time_away_score"] == "0"
    assert all(item["source_id"] == "openfootball_football_json" for item in observations)
    assert all(item["observed_at_utc"] == "2026-11-20T10:00:00Z" for item in observations)
    assert len({item["observation_id"] for item in observations}) == len(observations)
    assert flatten_shared_observations(rows) == observations


def test_future_fixture_is_scheduled_and_competition_timezone_is_applied():
    from datetime import date

    adapter = OpenFootballAdapter()
    rows = adapter.parse_season(
        {
            "name": "Test League",
            "matches": [{
                "date": "2026-11-28",
                "time": "15:00",
                "team1": "Home FC",
                "team2": "Away FC",
            }],
        },
        competition_id="test-league",
        season_id="test-league:2026-27",
        country="Testland",
        source_url="https://example.invalid/test.json",
        retrieved_at_utc="2026-11-17T07:00:00Z",
        timezone_name="Europe/London",
        as_of_date=date(2026, 11, 17),
    )
    assert rows["fixtures"][0]["status"] == "scheduled"
    assert rows["fixtures"][0]["kickoff_timezone"] == "Europe/London"


def test_legacy_bare_score_list_is_a_completed_result():
    adapter = OpenFootballAdapter()
    rows = adapter.parse_season(
        {
            "name": "Test League",
            "matches": [{
                "date": "2025-08-24",
                "time": "17:30",
                "team1": "Home FC",
                "team2": "Away FC",
                "score": [0, 0],
            }],
        },
        competition_id="test-league",
        season_id="test-league:2025-26",
        country="Testland",
        source_url="https://example.invalid/test.json",
        retrieved_at_utc="2026-12-19T10:00:00Z",
    )
    assert rows["fixtures"][0]["status"] == "completed"
    assert rows["results"] == [{
        "fixture_id": rows["fixtures"][0]["fixture_id"],
        "home_score": "0",
        "away_score": "0",
        "half_time_home_score": "",
        "half_time_away_score": "",
        "result_status": "final",
        "source_id": "openfootball_football_json",
        "source_url": "https://example.invalid/test.json",
        "retrieved_at_utc": "2026-12-19T10:00:00Z",
        "parser_version": "2",
        "source_record_id": "",
        "record_hash": "",
    }]
