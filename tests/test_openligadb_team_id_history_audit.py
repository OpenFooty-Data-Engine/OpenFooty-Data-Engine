from openfooty.openligadb_team_id_history_audit import run_history_audit


def test_historical_roster_audit_finds_target_id_across_competitions():
    def response(payload):
        return {"payload": payload, "body_sha256": "test-hash"}

    def fetcher(path):
        if path == "/getavailableleagues/2025":
            return response([
                {"leagueId": 1, "leagueName": "LaLiga", "leagueShortcut": "la1", "leagueSeason": "2025"},
                {"leagueId": 2, "leagueName": "UEFA Champions League", "leagueShortcut": "ucl", "leagueSeason": "2025"},
                {"leagueId": 3, "leagueName": "Eredivisie", "leagueShortcut": "ERE", "leagueSeason": "2025"},
            ])
        if path == "/getavailableteams/la1/2025":
            return response([{"teamId": 356, "teamName": "FC Barcelona"}])
        if path == "/getavailableteams/ucl/2025":
            return response([{"teamId": 356, "teamName": "Excelsior Rotterdam"}])
        if path == "/getavailableteams/ERE/2025":
            return response([{"teamId": 356, "teamName": "Excelsior Rotterdam"}])
        raise AssertionError(f"Unexpected endpoint: {path}")

    report = run_history_audit(
        years=(2025,),
        fetcher=fetcher,
        sleeper=lambda _: None,
        delay_seconds=0,
    )

    assert report["competitions_checked"] == 3
    assert report["roster_retrieval_errors"] == 0
    assert report["target_team_id_occurrences"] == 3
    assert {
        item["league_shortcut"] for item in report["target_team_id_history"]
    } == {"la1", "ucl", "ERE"}


def test_historical_roster_audit_records_roster_failures_without_silencing_them():
    def response(payload):
        return {"payload": payload, "body_sha256": "test-hash"}

    def fetcher(path):
        if path == "/getavailableleagues/2024":
            return response([
                {"leagueId": 1, "leagueName": "LaLiga", "leagueShortcut": "la1", "leagueSeason": "2024"}
            ])
        if path == "/getavailableteams/la1/2024":
            raise RuntimeError("provider unavailable")
        raise AssertionError(f"Unexpected endpoint: {path}")

    report = run_history_audit(
        years=(2024,),
        fetcher=fetcher,
        sleeper=lambda _: None,
        delay_seconds=0,
    )

    assert report["competitions_checked"] == 0
    assert report["roster_retrieval_errors"] == 1
    assert report["retrieval_errors"][0]["league_shortcut"] == "la1"
