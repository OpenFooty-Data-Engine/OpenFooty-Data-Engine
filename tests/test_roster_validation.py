from openfooty.roster_validation import (
    BUNDESLIGA_2026_ALIASES,
    BUNDESLIGA_2026_REFERENCE_ID,
    BUNDESLIGA_2026_REFERENCE_URL,
    BUNDESLIGA_2026_TEAMS,
    LALIGA_2026_ALIASES,
    LALIGA_2026_TEAMS,
    PREMIER_LEAGUE_2026_ALIASES,
    PREMIER_LEAGUE_2026_REFERENCE_ID,
    PREMIER_LEAGUE_2026_REFERENCE_URL,
    PREMIER_LEAGUE_2026_TEAMS,
    audit_competition_roster,
    normalize_team_name,
)


MISSING_OFFICIAL = {
    "Athletic Club",
    "Atlético de Madrid",
    "CA Osasuna",
    "FC Barcelona",
}
FOREIGN = ("AFC Ajax", "AZ Alkmaar", "Excelsior Rotterdam", "SC Cambuur")


def _row(match_id, home, away):
    return {
        "source_id": "openligadb",
        "league_shortcut": "la1",
        "league_season": "2026",
        "match_id": str(match_id),
        "team1_id": f"home-{match_id}",
        "team1_name": home,
        "team2_id": f"away-{match_id}",
        "team2_name": away,
        "source_url": "https://api.openligadb.de/getmatchdata/la1/2026",
        "retrieved_at_utc": "2026-11-17T12:00:00Z",
        "source_record_id": str(match_id),
    }


def test_normalization_handles_accents_and_punctuation():
    assert normalize_team_name("Atlético de Madrid") == "atletico de madrid"
    assert normalize_team_name("R. Racing Club") == "r racing club"


def test_racing_santander_alias_is_not_foreign():
    rows = [
        _row(1, "Racing Santander", "Real Madrid"),
        _row(2, "Real Racing Club de Santander", "Real Betis"),
    ]
    summary, audits = audit_competition_roster(
        rows,
        expected_teams=LALIGA_2026_TEAMS,
    )
    assert summary["unexpected_teams"] == []
    assert "R. Racing Club" not in summary["missing_expected_teams"]
    assert [row["roster_status"] for row in audits] == [
        "ROSTER_PARTICIPANTS_MATCH",
        "ROSTER_PARTICIPANTS_MATCH",
    ]


def test_laliga_contamination_flags_exactly_140_of_380_fixtures():
    expected = set(LALIGA_2026_TEAMS)
    present_official = sorted(expected - MISSING_OFFICIAL)
    rows = []
    match_id = 1

    # Two fixtures for each of the six foreign-team pairings produce 12
    # foreign-vs-foreign fixtures; each foreign club appears six times here.
    for index, home in enumerate(FOREIGN):
        for away in FOREIGN[index + 1:]:
            for _ in range(2):
                rows.append(_row(match_id, home, away))
                match_id += 1

    # Each foreign club appears in 32 additional fixtures, reaching 38.
    for foreign in FOREIGN:
        for _ in range(32):
            rows.append(_row(match_id, foreign, present_official[0]))
            match_id += 1

    # Fill the remaining fixture catalogue with the 16 official clubs that
    # actually appeared in the contaminated provider roster.
    for index in range(240):
        home = present_official[index % len(present_official)]
        away = present_official[(index + 1) % len(present_official)]
        rows.append(_row(match_id, home, away))
        match_id += 1

    assert len(rows) == 380
    summary, audits = audit_competition_roster(rows)

    assert summary["status"] == "ROSTER_MISMATCH"
    assert summary["expected_team_count"] == 20
    assert summary["observed_team_count"] == 20
    assert set(summary["unexpected_teams"]) == set(FOREIGN)
    assert set(summary["missing_expected_teams"]) == MISSING_OFFICIAL
    assert summary["out_of_roster_fixture_count"] == 140
    assert summary["held_fixture_count"] == 0
    assert summary["identity_unverified_fixture_count"] == 140
    assert summary["roster_participants_match_count"] == 240
    assert len(audits) == 380
    assert sum(row["roster_status"] == "IDENTITY_UNVERIFIED_OUT_OF_ROSTER_TEAM" for row in audits) == 140
    assert sum(row["roster_status"] == "ROSTER_PARTICIPANTS_MATCH" for row in audits) == 240
    assert all(not row["roster_status"].startswith("HELD_") for row in audits)



def test_premier_league_2026_roster_matches_official_register_with_aliases():
    rows = [
        _row(index + 1, team, PREMIER_LEAGUE_2026_TEAMS[(index + 1) % 20])
        for index, team in enumerate(PREMIER_LEAGUE_2026_TEAMS)
    ]
    rows[0]["team1_name"] = "Bournemouth"
    rows[1]["team1_name"] = "Brighton"
    summary, audits = audit_competition_roster(
        rows,
        expected_teams=PREMIER_LEAGUE_2026_TEAMS,
        aliases=PREMIER_LEAGUE_2026_ALIASES,
        reference_id=PREMIER_LEAGUE_2026_REFERENCE_ID,
        reference_url=PREMIER_LEAGUE_2026_REFERENCE_URL,
    )
    assert summary["status"] == "PASS"
    assert summary["expected_team_count"] == 20
    assert summary["observed_team_count"] == 20
    assert summary["missing_expected_teams"] == []
    assert summary["unexpected_teams"] == []
    assert len(audits) == 20
    assert all(row["roster_status"] == "ROSTER_MATCH" for row in audits)


def test_bundesliga_2026_roster_matches_official_register_with_aliases():
    rows = [
        _row(index + 1, team, BUNDESLIGA_2026_TEAMS[(index + 1) % 18])
        for index, team in enumerate(BUNDESLIGA_2026_TEAMS)
    ]
    rows[0]["team1_name"] = "Bayern Munich"
    rows[1]["team1_name"] = "Gladbach"
    summary, audits = audit_competition_roster(
        rows,
        expected_teams=BUNDESLIGA_2026_TEAMS,
        aliases=BUNDESLIGA_2026_ALIASES,
        reference_id=BUNDESLIGA_2026_REFERENCE_ID,
        reference_url=BUNDESLIGA_2026_REFERENCE_URL,
    )
    assert summary["status"] == "PASS"
    assert summary["expected_team_count"] == 18
    assert summary["observed_team_count"] == 18
    assert summary["missing_expected_teams"] == []
    assert summary["unexpected_teams"] == []
    assert len(audits) == 18
    assert all(row["roster_status"] == "ROSTER_MATCH" for row in audits)



def test_premier_league_provider_native_names_match_2026_official_roster():
    provider_names = (
        "AFC Bournemouth", "Aston Villa", "Brentford F.C.",
        "Brighton & Hove Albion", "Chelsea FC", "Coventry City",
        "Crystal Palace FC", "Everton FC", "FC Arsenal", "FC Liverpool",
        "Fulham FC", "Hull City", "Ipswich Town", "Leeds United",
        "Manchester City", "Manchester United FC", "Newcastle United FC",
        "Nottingham Forest", "Sunderland", "Tottenham Hotspur FC",
    )
    rows = [
        _row(index + 1, team, provider_names[(index + 1) % len(provider_names)])
        for index, team in enumerate(provider_names)
    ]

    summary, audits = audit_competition_roster(
        rows,
        expected_teams=PREMIER_LEAGUE_2026_TEAMS,
        aliases=PREMIER_LEAGUE_2026_ALIASES,
        reference_id=PREMIER_LEAGUE_2026_REFERENCE_ID,
        reference_url=PREMIER_LEAGUE_2026_REFERENCE_URL,
    )

    assert summary["status"] == "PASS"
    assert summary["missing_expected_teams"] == []
    assert summary["unexpected_teams"] == []
    assert all(row["roster_status"] == "ROSTER_MATCH" for row in audits)


def test_bundesliga_provider_native_elversberg_name_matches_2026_roster():
    provider_names = tuple(
        "SV 07 Elversberg" if team == "SV Elversberg" else team
        for team in BUNDESLIGA_2026_TEAMS
    )
    rows = [
        _row(index + 1, team, provider_names[(index + 1) % len(provider_names)])
        for index, team in enumerate(provider_names)
    ]

    summary, audits = audit_competition_roster(
        rows,
        expected_teams=BUNDESLIGA_2026_TEAMS,
        aliases=BUNDESLIGA_2026_ALIASES,
        reference_id=BUNDESLIGA_2026_REFERENCE_ID,
        reference_url=BUNDESLIGA_2026_REFERENCE_URL,
    )

    assert summary["status"] == "PASS"
    assert summary["missing_expected_teams"] == []
    assert summary["unexpected_teams"] == []
    assert all(row["roster_status"] == "ROSTER_MATCH" for row in audits)

def test_all_season_roster_aliases_target_known_teams_without_collisions():
    roster_configs = (
        (LALIGA_2026_TEAMS, LALIGA_2026_ALIASES),
        (PREMIER_LEAGUE_2026_TEAMS, PREMIER_LEAGUE_2026_ALIASES),
        (BUNDESLIGA_2026_TEAMS, BUNDESLIGA_2026_ALIASES),
    )

    for expected_teams, aliases in roster_configs:
        expected_names = {normalize_team_name(team) for team in expected_teams}
        normalized_alias_targets = {}

        for alias, canonical in aliases.items():
            normalized_alias = normalize_team_name(alias)
            normalized_canonical = normalize_team_name(canonical)

            assert normalized_canonical in expected_names, (
                f"{alias!r} targets a team outside the season roster: {canonical!r}"
            )
            previous_target = normalized_alias_targets.setdefault(
                normalized_alias, normalized_canonical
            )
            assert previous_target == normalized_canonical, (
                f"Normalized alias {alias!r} maps to conflicting teams"
            )
