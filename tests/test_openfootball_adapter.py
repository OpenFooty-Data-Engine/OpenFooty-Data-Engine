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
    assert rows["fixtures"][1]["status"] == "result_not_reported"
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
    assert rows["fixtures"][0]["status"] == "result_not_reported"
