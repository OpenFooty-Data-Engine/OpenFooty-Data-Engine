from openfooty.openligadb_team_id_provenance import run_probe


def response(payload, body_hash="test-hash"):
    return {
        "payload": payload,
        "body_sha256": body_hash,
        "retrieved_at_utc": "2026-11-18T00:00:00Z",
    }


def test_probe_finds_team_id_across_competition_rosters_and_matches():
    catalogue = [
        {"leagueId": 1, "leagueName": "LaLiga", "leagueShortcut": "la1", "leagueSeason": "2026"},
        {"leagueId": 2, "leagueName": "Champions League", "leagueShortcut": "ucl", "leagueSeason": "2026"},
        {"leagueId": 3, "leagueName": "Premier League", "leagueShortcut": "pl", "leagueSeason": "2026"},
    ]
    rosters = {
        "/getavailableteams/la1/2026": [
            {"teamId": 356, "teamName": "Excelsior Rotterdam", "shortName": "Excelsior"}
        ],
        "/getavailableteams/ucl/2026": [
            {"teamId": 356, "teamName": "Excelsior Rotterdam", "shortName": "Excelsior"},
            {"teamId": 999, "teamName": "FC Barcelona", "shortName": "Barcelona"},
        ],
        "/getavailableteams/pl/2026": [
            {"teamId": 42, "teamName": "Example FC", "shortName": "Example"}
        ],
    }
    matches = {
        "/getmatchdata/la1/2026": [
            {
                "matchID": 1,
                "team1": {"teamId": 356, "teamName": "Excelsior Rotterdam"},
                "team2": {"teamId": 10, "teamName": "Ajax"},
                "matchDateTimeUTC": "2026-08-01T12:00:00Z",
                "matchResults": [],
            }
        ],
        "/getmatchdata/ucl/2026": [
            {
                "matchID": 2,
                "team1": {"teamId": 356, "teamName": "Excelsior Rotterdam"},
                "team2": {"teamId": 20, "teamName": "Barcelona"},
                "matchDateTimeUTC": "2026-09-01T19:00:00Z",
                "matchResults": [],
            }
        ],
    }

    def fetcher(path):
        if path == "/getavailableleagues/2026":
            return response(catalogue, "catalogue")
        if path in rosters:
            return response(rosters[path], path)
        if path in matches:
            return response(matches[path], path)
        raise AssertionError(f"Unexpected endpoint: {path}")

    report = run_probe(fetcher=fetcher, sleeper=lambda _: None, delay_seconds=1.0)

    assert report["catalogue_rows"] == 3
    assert report["unique_competition_seasons_checked"] == 3
    assert report["target_team_id_occurrence_count"] == 2
    assert {
        row["league_shortcut"] for row in report["target_team_id_occurrences"]
    } == {"la1", "ucl"}
    assert all(
        len(row["matches_involving_target_id"]) == 1
        for row in report["target_team_id_occurrences"]
    )
    assert any(
        row["team"]["team_id"] == 999
        for row in report["named_team_occurrences"]
    )
    assert report["safety"]["read_only"] is True
    assert report["safety"]["canonical_mapping_created"] is False


def test_probe_records_roster_retrieval_errors_without_false_clean_result():
    catalogue = [
        {"leagueId": 1, "leagueName": "LaLiga", "leagueShortcut": "la1", "leagueSeason": "2026"}
    ]

    def fetcher(path):
        if path == "/getavailableleagues/2026":
            return response(catalogue)
        raise RuntimeError("provider unavailable")

    report = run_probe(fetcher=fetcher, sleeper=lambda _: None, delay_seconds=1.0)

    assert report["unique_competition_seasons_checked"] == 0
    assert report["roster_retrieval_errors"] == 1
    assert report["target_team_id_occurrence_count"] == 0



def test_probe_percent_encodes_unicode_and_space_in_competition_shortcuts():
    catalogue = [
        {"leagueId": 9, "leagueName": "Example", "leagueShortcut": "Liga Ö", "leagueSeason": "2026"}
    ]
    calls = []

    def fetcher(path):
        calls.append(path)
        if path == "/getavailableleagues/2026":
            return response(catalogue)
        if path == "/getavailableteams/Liga%20%C3%96/2026":
            return response([{"teamId": 356, "teamName": "Excelsior Rotterdam"}])
        if path == "/getmatchdata/Liga%20%C3%96/2026":
            return response([])
        raise AssertionError(f"Unexpected endpoint: {path}")

    report = run_probe(fetcher=fetcher, sleeper=lambda _: None, delay_seconds=1.0)

    assert "/getavailableteams/Liga%20%C3%96/2026" in calls
    assert "/getmatchdata/Liga%20%C3%96/2026" in calls
    assert report["target_team_id_occurrence_count"] == 1
    assert report["retrieval_errors"] == []



def test_probe_retains_nested_match_detail_payloads_when_requested():
    catalogue = [
        {"leagueId": 1, "leagueName": "LaLiga", "leagueShortcut": "la1", "leagueSeason": "2026"}
    ]
    match = {
        "matchID": 11,
        "team1": {"teamId": 356, "teamName": "Excelsior Rotterdam"},
        "team2": {"teamId": 44, "teamName": "Opponent"},
        "matchDateTimeUTC": "2026-09-01T19:00:00Z",
        "matchResults": [],
    }
    detail = {
        **match,
        "goals": [{"goalID": 1, "goalGetterName": "Player A", "matchMinute": 12}],
    }

    def fetcher(path):
        if path == "/getavailableleagues/2026":
            return response(catalogue)
        if path == "/getavailableteams/la1/2026":
            return response([{"teamId": 356, "teamName": "Excelsior Rotterdam"}])
        if path == "/getmatchdata/la1/2026":
            return response([match])
        if path == "/getmatchdata/11":
            return response(detail, "detail-hash")
        raise AssertionError(f"Unexpected endpoint: {path}")

    report = run_probe(
        fetcher=fetcher,
        sleeper=lambda _: None,
        delay_seconds=1.0,
        include_match_details=True,
    )
    occurrence = report["target_team_id_occurrences"][0]

    assert report["match_details_requested"] is True
    assert report["match_details_retrieved"] == 1
    assert occurrence["match_details"][0]["detail_body_sha256"] == "detail-hash"
    assert occurrence["match_details"][0]["payload"]["goals"][0]["goalGetterName"] == "Player A"
