from openfooty.openligadb_probe import run_probe, summarize_league


def test_summarize_league_preserves_provider_evidence_without_claiming_validation():
    report = summarize_league(
        {
            "LeagueId": 8,
            "LeagueName": "Premier League",
            "LeagueShortcut": "pl",
            "LeagueSeason": 2026,
        },
        [
            {
                "MatchID": 101,
                "MatchIsFinished": True,
                "MatchDateTimeUTC": "2026-08-15T14:00:00Z",
                "LastUpdateDateTime": "2026-08-15T17:00:00Z",
                "Team1": {"TeamId": 10, "TeamName": "Alpha"},
                "Team2": {"TeamId": 20, "TeamName": "Beta"},
                "MatchResults": [{"ResultTypeID": 2, "PointsTeam1": 2, "PointsTeam2": 1}],
            },
            {
                "MatchID": 102,
                "MatchIsFinished": False,
                "MatchDateTimeUTC": "2099-08-15T14:00:00Z",
                "MatchResults": [],
            },
            {
                "MatchID": 103,
                "MatchIsFinished": True,
                "MatchDateTimeUTC": None,
                "MatchResults": [],
            },
        ],
        observed_at_utc="2026-11-17T10:00:00Z",
    )

    assert report["league_id"] == 8
    assert report["match_rows"] == 3
    assert len(report["match_payload_sha256"]) == 64
    assert report["finished_flag_rows"] == 2
    assert report["finished_with_result_rows"] == 1
    assert report["result_type_id_counts"] == {"2": 1}
    assert report["sample_match_evidence"][0]["team1_id"] == 10
    assert report["sample_match_evidence"][0]["team2_id"] == 20
    assert report["latest_finished_match_utc"] == "2026-08-15T14:00:00Z"
    assert report["timezone_missing_or_unparseable_rows"] == 1
    assert report["status"] == "probe_only_not_validated"


def test_run_probe_uses_only_available_candidate_shortcuts_and_does_not_ingest():
    calls = []

    def fake_fetch(path):
        calls.append(path)
        if path == "/getavailableleagues/2026":
            return [
                {
                    "LeagueId": 8,
                    "LeagueName": "Premier League",
                    "LeagueShortcut": "pl",
                    "LeagueSeason": 2026,
                },
                {
                    "LeagueId": 87,
                    "LeagueName": "LaLiga",
                    "LeagueShortcut": "la1",
                    "LeagueSeason": 2026,
                },
                {
                    "LeagueId": 88,
                    "LeagueName": "Test Cup",
                    "LeagueShortcut": "testcup",
                    "LeagueSeason": 2026,
                },
            ]
        if path == "/getmatchdata/pl/2026":
            return [{"MatchID": 1, "MatchIsFinished": False, "MatchResults": []}]
        if path == "/getmatchdata/la1/2026":
            return []
        raise AssertionError(f"Unexpected request: {path}")

    report = run_probe(fetcher=fake_fetch)

    assert calls == [
        "/getavailableleagues/2026",
        "/getmatchdata/pl/2026",
        "/getmatchdata/la1/2026",
    ]
    assert report["available_candidate_shortcuts"] == ["pl", "la1"]
    assert "bl1" in report["unavailable_candidate_shortcuts"]
    assert report["catalogue_shortcuts"] == ["la1", "pl", "testcup"]
    assert any(
        league["league_name"] == "Test Cup"
        for league in report["catalogue_leagues"]
    )
    assert len(report["catalogue_payload_sha256"]) == 64
    assert report["decision"] == "discovered_only_requires_independent_reconciliation"
    assert len(report["league_reports"]) == 2
