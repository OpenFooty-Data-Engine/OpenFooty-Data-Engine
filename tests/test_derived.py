from openfooty.derived import derive_standings_and_performance


def _fixture(fixture_id, date, home, away):
    return {
        "fixture_id": fixture_id,
        "competition_id": "league",
        "season_id": "league:2026-27",
        "home_team_id": home,
        "away_team_id": away,
        "kickoff_date": date,
        "kickoff_time_local": "15:00",
        "source_url": "https://example.org/league.json",
    }


def _result(fixture_id, home_score, away_score):
    return {
        "fixture_id": fixture_id,
        "home_score": str(home_score),
        "away_score": str(away_score),
        "result_status": "final",
    }


def _teams():
    return [
        {"team_id": "a", "name": "Alpha"},
        {"team_id": "b", "name": "Bravo"},
        {"team_id": "c", "name": "Charlie"},
    ]


def test_derives_provisional_standings_and_home_away_performance():
    fixtures = [
        _fixture("f1", "2026-08-01", "a", "b"),
        _fixture("f2", "2026-08-08", "c", "a"),
        _fixture("f3", "2026-08-15", "b", "c"),
    ]
    results = [
        _result("f1", 2, 0),
        _result("f2", 1, 1),
        _result("f3", 3, 1),
    ]

    derived = derive_standings_and_performance(
        fixtures,
        results,
        _teams(),
        calculated_at_utc="2026-11-17T08:00:00Z",
    )

    standings = derived["standings"]
    assert [row["team_id"] for row in standings] == ["a", "b", "c"]
    assert [row["points"] for row in standings] == ["4", "3", "1"]
    assert [row["position"] for row in standings] == ["1", "2", "3"]
    assert all(row["is_official"] == "false" for row in standings)
    assert all(row["ranking_method"] == "points,goal_difference,goals_for,wins,team_name" for row in standings)

    performance = {row["team_id"]: row for row in derived["team_performance"]}
    assert performance["a"]["form_last_5"] == "WD"
    assert performance["a"]["form_last_10"] == "WD"
    assert performance["a"]["home_matches_played"] == "1"
    assert performance["a"]["away_matches_played"] == "1"
    assert performance["a"]["home_goals_for"] == "2"
    assert performance["a"]["away_goals_for"] == "1"
    assert performance["a"]["goals_for"] == "3"
    assert performance["a"]["goals_against"] == "1"
    assert performance["a"]["points"] == "4"
    assert performance["a"]["source_id"] == "openfooty_derived_results"
    assert performance["a"]["retrieved_at_utc"] == "2026-11-17T08:00:00Z"


def test_teams_without_completed_results_remain_in_standings_only():
    fixtures = [_fixture("f1", "2026-08-01", "a", "b")]
    derived = derive_standings_and_performance(fixtures, [], _teams())

    assert len(derived["standings"]) == 2
    assert all(row["played"] == "0" for row in derived["standings"])
    assert derived["team_performance"] == []


def test_rejects_invalid_scores_and_orphan_results():
    fixtures = [_fixture("f1", "2026-08-01", "a", "b")]
    try:
        derive_standings_and_performance(
            fixtures, [_result("f1", "2x", 0)], _teams()
        )
    except ValueError as error:
        assert "invalid home_score" in str(error)
    else:
        raise AssertionError("Invalid score should be rejected")

    try:
        derive_standings_and_performance(
            fixtures, [_result("missing", 1, 0)], _teams()
        )
    except ValueError as error:
        assert "unknown fixture" in str(error)
    else:
        raise AssertionError("Orphan result should be rejected")
