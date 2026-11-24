from openfooty.roster_validation import audit_competition_roster


PROVIDER_TEAMS = (
    "Deportivo Alaves",
    "FC Getafe",
    "FC Sevilla",
    "Rayo Vallecano",
    "Racing Santander",
    "FC Villareal",
    "Espanyol Barcelona",
    "Levante UD",
    "Deportivo A Coruña",
    "Elche CF",
    "FC Malaga",
    "Real Betis",
    "Real Sociedad",
    "FC Valencia",
    "Celta Vigo",
    "Real Madrid",
    "AFC Ajax",
    "AZ Alkmaar",
    "Excelsior Rotterdam",
    "SC Cambuur",
)


def _round_robin_observations():
    """Mirror the 20-club, double-round-robin shape in the captured payload."""
    rows = []
    match_id = 1
    for home_index, home in enumerate(PROVIDER_TEAMS):
        for away in PROVIDER_TEAMS[home_index + 1:]:
            for team1, team2 in ((home, away), (away, home)):
                rows.append({
                    "source_id": "openligadb",
                    "league_shortcut": "la1",
                    "league_season": "2026",
                    "match_id": str(match_id),
                    "team1_id": str(match_id * 2),
                    "team1_name": team1,
                    "team2_id": str(match_id * 2 + 1),
                    "team2_name": team2,
                    "source_record_id": str(match_id),
                    "source_url": "https://api.openligadb.de/getmatchdata/la1/2026",
                    "retrieved_at_utc": "2026-11-17T00:00:00Z",
                })
                match_id += 1
    return rows


def test_real_openligadb_laliga_name_variants_reconcile_to_four_foreign_clubs():
    summary, audit_rows = audit_competition_roster(_round_robin_observations())

    assert summary["fixture_count"] == 380
    assert summary["expected_team_count"] == 20
    assert summary["observed_team_count"] == 20
    assert set(summary["missing_expected_teams"]) == {
        "Athletic Club",
        "Atlético de Madrid",
        "CA Osasuna",
        "FC Barcelona",
    }
    assert set(summary["unexpected_teams"]) == {
        "AFC Ajax",
        "AZ Alkmaar",
        "Excelsior Rotterdam",
        "SC Cambuur",
    }
    assert summary["out_of_roster_fixture_count"] == 140
    assert summary["held_fixture_count"] == 0
    assert summary["identity_unverified_fixture_count"] == 140
    assert summary["roster_participants_match_count"] == 240
    assert len(audit_rows) == 380
    assert sum(row["roster_status"] == "IDENTITY_UNVERIFIED_OUT_OF_ROSTER_TEAM" for row in audit_rows) == 140
    assert sum(row["roster_status"] == "ROSTER_PARTICIPANTS_MATCH" for row in audit_rows) == 240
