from openfooty.openligadb_fifa_penalty_detail_audit import run_audit


def test_fifa_penalty_detail_audit_retains_result_types_and_four_matches():
    match_ids = (82101, 82102, 82112, 82134)
    result_types = [
        {"id": 1, "name": "Halbzeit", "kind": "HalfTime"},
        {"id": 2, "name": "Endergebnis", "kind": "Unknown"},
        {"id": 3, "name": "nach 90 Minuten", "kind": "After90Minutes"},
        {"id": 4, "name": "nach Verlängerung", "kind": "AfterExtraTime"},
        {"id": 5, "name": "nach Elfmeterschießen", "kind": "AfterPenalties"},
    ]

    def response(payload):
        return {
            "transport": {
                "http_status": 200,
                "content_type": "application/json",
                "retrieved_at_utc": "2026-11-18T00:00:00Z",
                "body_sha256": "test-hash",
            },
            "payload": payload,
        }

    def fetcher(path):
        if path == "/getresulttypes":
            return response(result_types)
        if path == "/getavailableleagues/2026":
            return response([
                {"leagueId": 77, "leagueShortcut": "wm26", "leagueName": "World Cup"}
            ])
        if path == "/getresultinfos/77":
            return response({"leagueId": 77, "resultInfos": result_types})
        if path.startswith("/getmatchdata/"):
            match_id = int(path.rsplit("/", 1)[1])
            if match_id in match_ids:
                return response({
                    "matchID": match_id,
                    "matchResults": [
                        {"resultTypeKind": "After90Minutes", "pointsTeam1": 1, "pointsTeam2": 1},
                        {"resultTypeKind": "AfterExtraTime", "pointsTeam1": 1, "pointsTeam2": 1},
                        {"resultTypeKind": "AfterPenalties", "pointsTeam1": 4, "pointsTeam2": 5},
                    ],
                    "goals": [],
                })
        raise AssertionError(f"Unexpected endpoint: {path}")

    report = run_audit(fetcher=fetcher, sleeper=lambda _: None, delay_seconds=0)

    assert report["summary"]["all_four_details_retrieved"] is True
    assert report["summary"]["penalty_match_details_retrieved"] == 4
    assert report["summary"]["retrieval_errors"] == 0
    assert report["world_cup_league"]["leagueId"] == 77
    assert any(item["kind"] == "Unknown" for item in report["global_result_types"])
    assert {item["provider_match_id"] for item in report["match_details"]} == set(match_ids)
