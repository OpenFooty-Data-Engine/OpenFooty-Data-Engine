from scripts.audit_openligadb_laliga_openfootball import parse_openfootball_text, reconcile, team_key


def test_team_aliases_normalize_cross_source_names():
    assert team_key("FC Getafe") == team_key("Getafe CF")
    assert team_key("FC Villareal") == team_key("Villarreal CF")
    assert team_key("Real Racing Club de Santander") == team_key("Racing Santander")


def test_parse_openfootball_fixture_rows_and_year_rollover(tmp_path):
    reference = tmp_path / "reference.txt"
    reference.write_text(
        "= Spain Primera División 2026/27\n"
        "▪ Matchday 17\n"
        "  Sun Dec 20 2026\n"
        "    20:00  Real Betis Balompié v Real Sociedad de Fútbol 1-0 (0-0)\n"
        "▪ Matchday 18\n"
        "  Sun Jan 3 2027\n"
        "    13:00  Real Madrid CF v Getafe CF\n",
        encoding="utf-8",
    )
    rows = parse_openfootball_text(reference)
    assert len(rows) == 2
    assert rows[0]["date"] == "2026-12-20"
    assert rows[0]["kickoff_local"] == "20:00"
    assert rows[0]["pair_key"] == ["betis", "real sociedad"]
    assert rows[1]["date"] == "2027-01-03"
    assert rows[1]["kickoff_local"] == "13:00"


def test_reconcile_distinguishes_exact_time_pairing_mismatch_and_provider_only():
    provider = [
        {"match_id": 1, "team1_name": "Real Betis", "team2_name": "Real Sociedad",
         "kickoff_utc": "2026-12-20T19:00:00Z"},
        {"match_id": 2, "team1_name": "FC Getafe", "team2_name": "FC Sevilla",
         "kickoff_utc": "2026-11-01T16:00:00Z"},
        {"match_id": 3, "team1_name": "AFC Ajax", "team2_name": "AZ Alkmaar",
         "kickoff_utc": "2026-09-05T14:15:00Z"},
    ]
    reference = [
        {"date": "2026-12-20", "kickoff_local": "20:00", "home_team": "Real Betis Balompié",
         "away_team": "Real Sociedad de Fútbol", "pair_key": ["betis", "real sociedad"], "line": 10},
        {"date": "2026-11-01", "kickoff_local": None, "home_team": "Getafe CF",
         "away_team": "Sevilla FC", "pair_key": ["getafe", "sevilla"], "line": 20},
        {"date": "2026-11-08", "kickoff_local": "17:00", "home_team": "Elche CF",
         "away_team": "Real Betis Balompié", "pair_key": ["elche", "betis"], "line": 30},
    ]
    result = reconcile(provider, reference)
    assert result["pairing_and_date_match_rows"] == 2
    assert result["explicit_kickoff_match_rows"] == 1
    assert result["reference_date_only_match_rows"] == 1
    assert result["provider_only_pairing_rows"] == 1
    assert result["reference_only_pairings"] == 1
