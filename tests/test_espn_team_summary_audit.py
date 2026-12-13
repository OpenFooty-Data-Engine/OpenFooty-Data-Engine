from scripts.audit_espn_team_summaries import (
    CORE_METRICS,
    SAMPLES,
    extract_summary_teams,
    find_scoreboard_event,
)


def scoreboard_fixture():
    return {
        "events": [
            {
                "id": "event-1",
                "date": "2026-11-21T12:30Z",
                "season": {"year": 2026, "slug": "2026-27-example"},
                "competitions": [
                    {
                        "status": {
                            "type": {
                                "completed": True,
                                "state": "post",
                                "name": "STATUS_FULL_TIME",
                            }
                        },
                        "competitors": [
                            {
                                "id": "home-1",
                                "homeAway": "home",
                                "team": {"displayName": "Home Club"},
                            },
                            {
                                "id": "away-1",
                                "homeAway": "away",
                                "team": {"displayName": "Away Club"},
                            },
                        ],
                    }
                ],
            }
        ]
    }


def sample():
    return {
        "slug": "eng.1",
        "event_id": "event-1",
        "date": "20261121",
        "season_year": 2026,
        "home_id": "home-1",
        "away_id": "away-1",
    }


def team_row(team_id, name, side):
    values = {
        "possessionPct": "55.2",
        "totalShots": "12",
        "shotsOnTarget": "4",
        "totalPasses": "400",
        "accuratePasses": "350",
        "effectiveTackles": "8",
        "totalTackles": "15",
        "wonCorners": "0",
    }
    return {
        "team": {"id": team_id, "displayName": name},
        "homeAway": side,
        "statistics": [
            {"name": metric, "displayValue": value}
            for metric, value in values.items()
        ],
    }


def test_find_scoreboard_event_checks_season_kickoff_status_and_ordered_teams():
    fixture = find_scoreboard_event(scoreboard_fixture(), sample())
    assert fixture["home_team_id"] == "home-1"
    assert fixture["away_team_id"] == "away-1"
    assert fixture["home_team_name"] == "Home Club"
    assert fixture["kickoff_utc"] == "2026-11-21T12:30:00Z"
    assert fixture["season_year"] == 2026


def test_find_scoreboard_event_rejects_wrong_season():
    payload = scoreboard_fixture()
    payload["events"][0]["season"]["year"] = 2025
    try:
        find_scoreboard_event(payload, sample())
    except ValueError as exc:
        assert "season year" in str(exc)
    else:
        raise AssertionError("wrong season must be rejected")


def test_extract_summary_teams_preserves_zero_and_missing_metrics():
    fixture = {
        "event_id": "event-1",
        "home_team_id": "home-1",
        "away_team_id": "away-1",
    }
    summary = {
        "boxscore": {
            "teams": [
                team_row("home-1", "Home Club", "home"),
                team_row("away-1", "Away Club", "away"),
            ]
        },
        "leaders": [{"athlete": {"fullName": "Must not be emitted"}}],
    }
    teams, errors = extract_summary_teams(summary, fixture)
    assert errors == []
    assert len(teams) == 2
    assert teams[0]["metrics"]["wonCorners"] == 0.0
    assert all(metric in teams[0]["metrics"] for metric in CORE_METRICS)
    assert "interceptions" not in teams[0]["metrics"]
    assert "leaders" not in str(teams)
    assert "Must not be emitted" not in str(teams)


def test_extract_summary_teams_rejects_wrong_team_order_identity():
    fixture = {
        "event_id": "event-1",
        "home_team_id": "home-1",
        "away_team_id": "away-1",
    }
    summary = {
        "boxscore": {
            "teams": [
                team_row("away-1", "Away Club", "home"),
                team_row("home-1", "Home Club", "away"),
            ]
        }
    }
    teams, errors = extract_summary_teams(summary, fixture)
    assert len(teams) == 2
    assert any("summary home team" in error for error in errors)
    assert any("summary away team" in error for error in errors)


def test_optional_non_numeric_metric_is_preserved_as_missing():
    fixture = {
        "event_id": "event-1",
        "home_team_id": "home-1",
        "away_team_id": "away-1",
    }
    home = team_row("home-1", "Home Club", "home")
    away = team_row("away-1", "Away Club", "away")
    home["statistics"].append({"name": "optionalMetric", "displayValue": "N/A"})
    teams, errors = extract_summary_teams(
        {"boxscore": {"teams": [home, away]}},
        fixture,
    )
    assert errors == []
    assert "optionalMetric" not in teams[0]["metrics"]
    assert teams[0]["non_numeric_optional_metrics"] == ["optionalMetric"]



def test_previous_season_samples_cover_all_seven_qualified_competitions():
    current = [sample for sample in SAMPLES if sample["season_year"] == 2026]
    previous = [sample for sample in SAMPLES if sample["season_year"] == 2025]
    expected = {
        "eng.1",
        "fra.1",
        "por.1",
        "esp.2",
        "ita.2",
        "ger.1",
        "uefa.champions",
    }
    assert len(current) == 7
    assert len(previous) == 7
    assert {sample["slug"] for sample in previous} == expected
    assert len({sample["event_id"] for sample in SAMPLES}) == len(SAMPLES)
