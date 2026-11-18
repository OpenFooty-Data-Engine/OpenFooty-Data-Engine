from openfooty.openligadb_probe import run_probe, summarize_league


def test_summarize_league_preserves_provider_evidence_without_claiming_validation():
    report = summarize_league(
        {
            "leagueId": 8,
            "leagueName": "Premier League",
            "leagueShortcut": "pl",
            "leagueSeason": "2026",
        },
        [
            {
                "matchID": 101,
                "matchIsFinished": True,
                "matchDateTimeUTC": "2026-08-15T14:00:00Z",
                "lastUpdateDateTime": "2026-08-15T17:00:00Z",
                "team1": {"teamId": 10, "teamName": "Alpha"},
                "team2": {"teamId": 20, "teamName": "Beta"},
                "matchResults": [
                    {
                        "resultTypeID": 2,
                        "resultName": "Endergebnis",
                        "resultTypeKind": "After90Minutes",
                        "pointsTeam1": 2,
                        "pointsTeam2": 1,
                    }
                ],
            },
            {
                "matchID": 102,
                "matchIsFinished": False,
                "matchDateTimeUTC": "2099-08-15T14:00:00Z",
                "matchResults": [],
            },
            {
                "matchID": 103,
                "matchIsFinished": True,
                "matchDateTimeUTC": None,
                "matchResults": [],
            },
        ],
        observed_at_utc="2026-11-17T10:00:00Z",
    )

    assert report["league_id"] == 8
    assert report["league_name"] == "Premier League"
    assert report["league_shortcut"] == "pl"
    assert report["match_rows"] == 3
    assert len(report["match_payload_sha256"]) == 64
    assert report["finished_flag_rows"] == 2
    assert report["finished_with_result_rows"] == 1
    assert report["result_type_id_counts"] == {"2": 1}
    assert report["result_type_kind_counts"] == {"After90Minutes": 1}
    assert report["finished_with_after_90_minutes"] == 1
    assert report["finished_with_after_extra_time"] == 0
    assert report["finished_with_after_penalties"] == 0
    assert report["sample_match_ids"] == [101, 102, 103]
    assert report["sample_match_evidence"][0]["team1_id"] == 10
    assert report["sample_match_evidence"][0]["team1_name"] == "Alpha"
    assert report["sample_match_evidence"][0]["team2_id"] == 20
    assert report["sample_match_evidence"][0]["team2_name"] == "Beta"
    assert report["sample_match_evidence"][0]["result_type_kinds"] == ["After90Minutes"]
    assert report["sample_match_evidence"][0]["result_scores"] == [
        {"result_type_id": 2, "result_type_kind": "After90Minutes", "result_name": "Endergebnis", "points_team1": 2, "points_team2": 1}
    ]
    assert report["latest_finished_match_utc"] == "2026-08-15T14:00:00Z"
    assert report["latest_finished_match_last_update"] == "2026-08-15T17:00:00Z"
    assert report["timezone_missing_or_unparseable_rows"] == 1
    assert report["status"] == "probe_only_not_validated"


def test_run_probe_uses_only_available_candidate_shortcuts_and_does_not_ingest():
    calls = []

    def fake_fetch(path):
        calls.append(path)
        if path == "/getresulttypes":
            return [{"resultTypeID": 2, "resultTypeKind": "After90Minutes"}]
        if path == "/getavailableleagues/2026":
            return [
                {
                    "leagueId": 8,
                    "leagueName": "Premier League",
                    "leagueShortcut": "pl",
                    "leagueSeason": "2026",
                },
                {
                    "leagueId": 87,
                    "leagueName": "LaLiga",
                    "leagueShortcut": "la1",
                    "leagueSeason": "2026",
                },
                {
                    "leagueId": 88,
                    "leagueName": "Test Cup",
                    "leagueShortcut": "testcup",
                    "leagueSeason": "2026",
                },
            ]
        if path == "/getmatchdata/pl/2026":
            return [
                {
                    "matchID": 1,
                    "matchIsFinished": False,
                    "matchResults": [],
                    "team1": {"teamId": 10, "teamName": "Alpha"},
                    "team2": {"teamId": 20, "teamName": "Beta"},
                },
                {
                    "matchID": 87394,
                    "matchDateTimeUTC": "2026-09-09T16:45:00Z",
                    "matchIsFinished": True,
                    "matchResults": [],
                    "team1": {"teamId": 356, "teamName": "Excelsior Rotterdam"},
                    "team2": {"teamId": 1770, "teamName": "Feyenoord Rotterdam"},
                },
            ]
        if path == "/getmatchdata/la1/2026":
            return []
        if path.startswith("/getmatchdata/") and path.rsplit("/", 1)[-1].isdigit():
            match_id = int(path.rsplit("/", 1)[-1])
            return {
                "matchID": match_id,
                "leagueId": 8,
                "leagueShortcut": "pl",
                "leagueSeason": 2026,
                "matchDateTimeUTC": "2026-09-09T16:45:00Z",
                "team1": {"teamId": 356, "teamName": "Excelsior Rotterdam"},
                "team2": {"teamId": 1770, "teamName": "Feyenoord Rotterdam"},
                "matchResults": [],
            }
        raise AssertionError(f"Unexpected request: {path}")

    report = run_probe(fetcher=fake_fetch)

    assert calls == [
        "/getavailableleagues/2026",
        "/getresulttypes",
        "/getmatchdata/pl/2026",
        "/getmatchdata/la1/2026",
        "/getmatchdata/87394",
        "/getmatchdata/87409",
        "/getmatchdata/87432",
        "/getmatchdata/87445",
        "/getmatchdata/87469",
        "/getmatchdata/87480",
        "/getmatchdata/87508",
        "/getmatchdata/87517",
        "/getmatchdata/88321",
        "/getmatchdata/88328",
        "/getmatchdata/87412",
        "/getmatchdata/87778",
        "/getmatchdata/88290",
    ]
    assert report["available_candidate_shortcuts"] == ["pl", "la1"]
    assert "bl1" in report["unavailable_candidate_shortcuts"]
    assert report["catalogue_shortcuts"] == ["la1", "pl", "testcup"]
    assert report["catalogue_field_coverage"]["leagueShortcut"] == 3
    assert any(
        league["league_name"] == "Test Cup"
        for league in report["catalogue_leagues"]
    )
    assert len(report["catalogue_payload_sha256"]) == 64
    assert report["decision"] == "discovered_only_requires_independent_reconciliation"
    assert report["global_result_types"] == [{"resultTypeID": 2, "resultTypeKind": "After90Minutes"}]
    assert len(report["league_reports"]) == 2
    assert len(report["identity_match_details"]) == 13
    assert report["identity_match_errors"] == []
    assert report["identity_match_details"][0]["detail_identity"]["team1_id"] == 356
    assert report["identity_match_details"][0]["raw_payload_sha256"]
    assert report["identity_match_details"][0]["detail_matches_season_identity"] is True
    assert [row["requested_match_id"] for row in report["identity_match_details"][-5:]] == [88321, 88328, 87412, 87778, 88290]


def test_run_probe_does_not_treat_wrong_field_casing_as_unavailable_competitions():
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
                }
            ]
        raise AssertionError(f"Unexpected request: {path}")

    report = run_probe(fetcher=fake_fetch)

    assert calls == ["/getavailableleagues/2026"]
    assert report["catalogue_rows"] == 1
    assert report["catalogue_shortcuts"] == []
    assert report["available_candidate_shortcuts"] == []
    assert report["unavailable_candidate_shortcuts"] == []
    assert report["league_reports"] == []
    assert report["decision"] == "probe_only_schema_mismatch"
    assert report["errors"][0]["scope"] == "catalogue"
    assert "leagueShortcut" in report["errors"][0]["error"]


def test_candidate_shortcuts_include_current_season_second_division_and_uefa_competitions():
    from openfooty.openligadb_probe import CANDIDATE_SHORTCUTS, EXCLUDED_DUPLICATE_SHORTCUTS

    assert {"bl2", "ucl", "uel2026", "uecl2026", "wm26"} <= set(CANDIDATE_SHORTCUTS)
    assert not {"ucl2026", "wm2026", "wm2026_xlife", "wc2026"} & set(CANDIDATE_SHORTCUTS)
    assert set(EXCLUDED_DUPLICATE_SHORTCUTS) == {"ucl2026", "wm2026", "wm2026_xlife", "wc2026"}


def test_summarize_league_flags_duplicate_result_kinds_and_missing_regulation_scores():
    report = summarize_league(
        {"leagueId": 999, "leagueName": "Test Cup", "leagueShortcut": "testcup"},
        [
            {
                "matchID": 9001,
                "matchIsFinished": True,
                "matchResults": [
                    {"resultTypeKind": "After90Minutes", "resultTypeID": 2, "pointsTeam1": 1, "pointsTeam2": 0},
                    {"resultTypeKind": "After90Minutes", "resultTypeID": 2, "pointsTeam1": 2, "pointsTeam2": 1},
                ],
            },
            {
                "matchID": 9002,
                "matchIsFinished": True,
                "matchResults": [
                    {"resultTypeKind": "Unknown", "resultTypeID": 3},
                ],
            },
        ],
        observed_at_utc="2026-11-17T10:00:00Z",
    )
    assert report["finished_without_after_90_minutes"] == 1
    assert report["finished_with_unknown_result_kind"] == 1
    assert report["matches_by_result_type_kind"] == {
        "After90Minutes": 1,
        "Unknown": 1,
    }
    assert report["duplicate_result_type_kind_matches"] == {
        "After90Minutes": [9001],
    }
    assert report["duplicate_result_type_kind_evidence"][0]["result_rows"] == [
        {"result_type_id": 2, "result_name": None, "points_team1": 1, "points_team2": 0},
        {"result_type_id": 2, "result_name": None, "points_team1": 2, "points_team2": 1},
    ]



def test_summarize_league_keeps_extra_time_and_penalties_separate_from_regulation():
    report = summarize_league(
        {"leagueId": 77, "leagueName": "Knockout Cup", "leagueShortcut": "cup"},
        [
            {
                "matchID": 7701,
                "matchIsFinished": True,
                "matchResults": [
                    {"resultTypeKind": "After90Minutes", "resultTypeID": 2, "pointsTeam1": 1, "pointsTeam2": 1},
                    {"resultTypeKind": "AfterExtraTime", "resultTypeID": 4, "pointsTeam1": 2, "pointsTeam2": 1},
                ],
            },
            {
                "matchID": 7702,
                "matchIsFinished": True,
                "matchResults": [
                    {"resultTypeKind": "After90Minutes", "resultTypeID": 2, "pointsTeam1": 0, "pointsTeam2": 0},
                    {"resultTypeKind": "AfterPenalties", "resultTypeID": 5, "pointsTeam1": 4, "pointsTeam2": 3},
                ],
            },
            {
                "matchID": 7703,
                "matchIsFinished": True,
                "matchResults": [
                    {"resultTypeKind": "Unknown", "resultTypeID": 99, "pointsTeam1": 3, "pointsTeam2": 2},
                ],
            },
        ],
        observed_at_utc="2026-11-18T00:00:00Z",
    )

    assert report["finished_flag_rows"] == 3
    assert report["finished_with_after_90_minutes"] == 2
    assert report["finished_with_after_extra_time"] == 1
    assert report["finished_with_after_penalties"] == 1
    assert report["finished_without_after_90_minutes"] == 1
    assert report["finished_with_unknown_result_kind"] == 1
    assert report["matches_by_result_type_kind"] == {
        "After90Minutes": 2,
        "AfterExtraTime": 1,
        "AfterPenalties": 1,
        "Unknown": 1,
    }


def test_summarize_league_exports_complete_fixture_identity_and_roster_evidence():
    report = summarize_league(
        {"leagueId": 8, "leagueName": "Premier League", "leagueShortcut": "pl"},
        [
            {
                "matchID": 1,
                "matchDateTimeUTC": "2026-08-01T12:00:00Z",
                "matchIsFinished": True,
                "lastUpdateDateTime": "2026-08-01T15:00:00Z",
                "team1": {"teamId": 10, "teamName": "Alpha"},
                "team2": {"teamId": 20, "teamName": "Beta"},
                "matchResults": [
                    {"resultTypeKind": "After90Minutes", "pointsTeam1": 2, "pointsTeam2": 0}
                ],
            },
            {
                "matchID": 2,
                "matchDateTimeUTC": "2026-08-08T12:00:00Z",
                "matchIsFinished": False,
                "lastUpdateDateTime": None,
                "team1": {"teamId": 30, "teamName": "Gamma"},
                "team2": {"teamId": 10, "teamName": "Alpha"},
                "matchResults": [],
            },
        ],
        observed_at_utc="2026-11-18T00:00:00Z",
    )

    assert report["team_roster_rows"] == 3
    assert {row["team_name"] for row in report["team_roster"]} == {"Alpha", "Beta", "Gamma"}
    assert len(report["fixture_evidence"]) == 2
    assert report["fixture_evidence"][0]["match_id"] == 1
    assert report["fixture_evidence"][0]["results"][0]["result_type_kind"] == "After90Minutes"
    assert report["fixture_evidence"][1]["team1_name"] == "Gamma"
    assert report["fixture_evidence"][1]["last_update_utc"] is None


def test_fixture_evidence_preserves_native_result_row_identifiers():
    report = summarize_league(
        {"leagueId": 8, "leagueName": "Premier League", "leagueShortcut": "pl"},
        [{
            "matchID": 101,
            "matchDateTimeUTC": "2026-08-01T12:00:00Z",
            "matchIsFinished": True,
            "team1": {"teamId": 1, "teamName": "Alpha"},
            "team2": {"teamId": 2, "teamName": "Beta"},
            "matchResults": [{
                "resultID": 5001,
                "resultOrderID": 2,
                "resultTypeID": 2,
                "resultTypeKind": "After90Minutes",
                "resultName": "Endergebnis",
                "resultDescription": "after official time",
                "pointsTeam1": 2,
                "pointsTeam2": 1,
            }],
        }],
        observed_at_utc="2026-11-18T00:00:00Z",
    )

    result = report["fixture_evidence"][0]["results"][0]
    assert result["result_id"] == 5001
    assert result["result_order_id"] == 2
    assert result["result_type_id"] == 2
    assert result["result_description"] == "after official time"



def test_main_skips_network_when_source_switch_is_off(monkeypatch, capsys):
    import openfooty.openligadb_probe as openligadb_probe

    monkeypatch.setattr(
        "openfooty.source_control.operation_is_allowed", lambda *args, **kwargs: False
    )

    def fail_if_called(*args, **kwargs):
        raise AssertionError("network probe must not run when source is OFF")

    monkeypatch.setattr(openligadb_probe, "run_probe", fail_if_called)
    assert openligadb_probe.main() == 0
    output = capsys.readouterr().out
    assert '"decision": "SKIPPED_SOURCE_SWITCH_OFF_OR_OPERATION_BLOCKED"' in output
    assert '"requests_attempted": 0' in output
