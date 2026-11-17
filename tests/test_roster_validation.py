from openfooty.roster_validation import (
    LALIGA_2026_TEAMS,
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
        "HELD_COMPETITION_ROSTER_MISMATCH",
        "HELD_COMPETITION_ROSTER_MISMATCH",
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

    assert summary["status"] == "HELD"
    assert summary["expected_team_count"] == 20
    assert summary["observed_team_count"] == 20
    assert set(summary["unexpected_teams"]) == set(FOREIGN)
    assert set(summary["missing_expected_teams"]) == MISSING_OFFICIAL
    assert summary["out_of_roster_fixture_count"] == 140
    assert summary["held_fixture_count"] == 380
    assert len(audits) == 380
    assert sum(row["roster_status"] == "HELD_OUT_OF_ROSTER_TEAM" for row in audits) == 140
    assert sum(row["roster_status"] == "HELD_COMPETITION_ROSTER_MISMATCH" for row in audits) == 240
    assert all(row["roster_status"].startswith("HELD_") for row in audits)
