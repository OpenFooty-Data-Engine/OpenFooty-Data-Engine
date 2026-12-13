from openfooty.openligadb_worldcup_ledger import build_ledger


def match(match_id=1, results=None):
    return {
        "matchID": match_id,
        "matchDateTimeUTC": "2026-07-19T19:00:00Z",
        "matchIsFinished": True,
        "team1": {"teamId": 10, "teamName": "Spain"},
        "team2": {"teamId": 20, "teamName": "Argentina"},
        "lastUpdateDateTime": "2026-07-19T22:00:00Z",
        "matchResults": results or [],
    }


def test_unknown_highest_order_is_only_a_progression_hint():
    report = build_ledger([match(results=[
        {"resultID": 11, "resultTypeID": 1, "resultOrderID": 1,
         "resultName": "Halbzeit", "resultTypeKind": "HalfTime",
         "pointsTeam1": 0, "pointsTeam2": 0},
        {"resultID": 12, "resultTypeID": 2, "resultOrderID": 5,
         "resultName": "Endergebnis", "resultTypeKind": "Unknown",
         "pointsTeam1": 1, "pointsTeam2": 0},
    ])], "2026-11-18T00:00:00Z")
    row = report["all_match_rows"][0]
    assert row["provider_result_rows"][1]["result_type_kind"] == "Unknown"
    assert row["provider_progression_hint"]["points_team1"] == 1
    assert row["provider_progression_hint"]["semantic_status"] == "provider_progression_hint_only"
    assert row["official_fifa_regulation_score"] is None
    assert report["safety"]["unknown_kind_relabelled"] is False
    assert report["safety"]["unknown_score_used_as_regulation"] is False


def test_explicit_result_kinds_are_kept_separate():
    report = build_ledger([match(results=[
        {"resultID": 1, "resultTypeKind": "After90Minutes", "resultOrderID": 2,
         "pointsTeam1": 1, "pointsTeam2": 1},
        {"resultID": 2, "resultTypeKind": "AfterExtraTime", "resultOrderID": 3,
         "pointsTeam1": 2, "pointsTeam2": 1},
        {"resultID": 3, "resultTypeKind": "AfterPenalties", "resultOrderID": 4,
         "pointsTeam1": 5, "pointsTeam2": 4},
    ])], "2026-11-18T00:00:00Z")
    kinds = [r["result_type_kind"] for r in report["all_match_rows"][0]["provider_result_rows"]]
    assert kinds == ["After90Minutes", "AfterExtraTime", "AfterPenalties"]


def test_duplicate_provider_match_ids_are_exposed():
    report = build_ledger([match(7), match(7)], "2026-11-18T00:00:00Z")
    assert report["duplicate_provider_match_ids"] == ["7"]
    assert report["match_count"] == 2
    assert report["unique_provider_match_ids"] == 1


def test_official_fields_start_empty_and_unverified():
    report = build_ledger([match()], "2026-11-18T00:00:00Z")
    row = report["all_match_rows"][0]
    assert row["official_fifa_regulation_score"] is None
    assert row["official_fifa_evidence_url"] is None
    assert row["comparison_status"] == "awaiting_official_reconciliation"
    assert row["result_verification_status"] == "unverified"
