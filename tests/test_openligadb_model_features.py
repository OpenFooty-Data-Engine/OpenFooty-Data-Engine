import json

from openfooty.openligadb_model_features import (
    build_openligadb_model_feature_rows,
    summarize_worldcup_model_features,
)


def _provider_row(
    event_id, shortcut, home, away, results, *, finished=True,
    kickoff_utc="2026-11-20T18:00:00Z",
):
    return {
        "source_id": "openligadb",
        "league_id": "8",
        "league_name": "test",
        "league_shortcut": shortcut,
        "league_season": "2026",
        "match_id": str(event_id),
        "kickoff_utc": kickoff_utc,
        "match_finished_flag": "true" if finished else "false",
        "team1_id": "1",
        "team1_name": home,
        "team2_id": "2",
        "team2_name": away,
        "match_results_json": json.dumps(results),
        "result_type_ids_json": "[]",
        "result_type_catalogue_json": "[]",
        "last_update_utc": "2026-11-20T20:00:00Z",
        "result_verification_status": "unverified",
        "source_url": "https://api.openligadb.de/getmatchdata/test/2026",
        "retrieved_at_utc": "2026-11-24T10:00:00Z",
        "parser_version": "2",
        "source_record_id": str(event_id),
        "record_hash": f"raw-{event_id}",
    }


def test_model_features_apply_verified_corrections_without_mutating_raw_observations():
    rows = [
        _provider_row(86558, "pl", "AFC Bournemouth", "Brentford F.C.", [
            {"resultTypeKind": "HalfTime", "resultOrderID": 1, "pointsTeam1": 1, "pointsTeam2": 0},
            {"resultTypeKind": "After90Minutes", "resultOrderID": 2, "pointsTeam1": 2, "pointsTeam2": 1},
        ]),
        _provider_row(87412, "ucl", "Viking", "FC Bayern München", [
            {"resultTypeKind": "HalfTime", "resultOrderID": 1, "pointsTeam1": 2, "pointsTeam2": 0},
            {"resultTypeKind": "HalfTime", "resultOrderID": 1, "pointsTeam1": 0, "pointsTeam2": 0},
            {"resultTypeKind": "After90Minutes", "resultOrderID": 2, "pointsTeam1": 3, "pointsTeam2": 3},
        ]),
        _provider_row(87778, "uel2026", "AZ Alkmaar", "Hapoel Beer Scheva", [
            {"resultTypeKind": "HalfTime", "resultOrderID": 1, "pointsTeam1": 0, "pointsTeam2": 0},
            {"resultTypeKind": "HalfTime", "resultOrderID": 1, "pointsTeam1": 0, "pointsTeam2": 0},
            {"resultTypeKind": "HalfTime", "resultOrderID": 1, "pointsTeam1": 0, "pointsTeam2": 0},
            {"resultTypeKind": "HalfTime", "resultOrderID": 1, "pointsTeam1": 0, "pointsTeam2": 0},
            {"resultTypeKind": "After90Minutes", "resultOrderID": 2, "pointsTeam1": 2, "pointsTeam2": 1},
            {"resultTypeKind": "After90Minutes", "resultOrderID": 2, "pointsTeam1": 0, "pointsTeam2": 0},
        ]),
        _provider_row(88290, "uecl2026", "Brighton & Hove Albion F.C.", "FK Kauno Žalgiris", [
            {"resultTypeKind": "HalfTime", "resultOrderID": 1, "pointsTeam1": 2, "pointsTeam2": 0},
            {"resultTypeKind": "HalfTime", "resultOrderID": 1, "pointsTeam1": 0, "pointsTeam2": 0},
            {"resultTypeKind": "After90Minutes", "resultOrderID": 2, "pointsTeam1": 4, "pointsTeam2": 0},
        ]),
    ]
    original = json.dumps(rows, sort_keys=True)
    result = build_openligadb_model_feature_rows(rows)
    by_id = {row["match_id"]: row for row in result}

    assert json.dumps(rows, sort_keys=True) == original
    assert len(result) == 4

    bournemouth = by_id["86558"]
    assert json.loads(bournemouth["raw_full_time_score_json"])["away"] == 1
    assert json.loads(bournemouth["model_feature_score_json"])["away"] == 2
    assert bournemouth["model_feature_status"] == "completed"
    assert json.loads(bournemouth["model_feature_correction_json"])["correction_id"] == (
        "openligadb-86558-official-result"
    )

    viking = by_id["87412"]
    assert json.loads(viking["raw_half_time_score_json"]) is None
    assert json.loads(viking["model_feature_half_time_score_json"])["home"] == 2
    assert "conflicting_duplicate_result_kind:HalfTime" in json.loads(
        viking["raw_result_quality_flags_json"]
    )
    assert "conflicting_duplicate_result_kind:HalfTime" not in json.loads(
        viking["model_feature_quality_flags_json"]
    )

    az = by_id["87778"]
    assert json.loads(az["raw_full_time_score_json"]) is None
    assert json.loads(az["model_feature_score_json"])["away"] == 1
    assert json.loads(az["model_feature_half_time_score_json"])["home"] == 0
    assert "conflicting_duplicate_result_kind:After90Minutes" not in json.loads(
        az["model_feature_quality_flags_json"]
    )

    brighton = by_id["88290"]
    assert json.loads(brighton["raw_half_time_score_json"]) is None
    assert json.loads(brighton["model_feature_half_time_score_json"])["home"] == 2


def test_model_feature_rows_keep_laliga_identity_separate_from_score_quality():
    provider = _provider_row(
        85382,
        "la1",
        "Real Sociedad",
        "AZ Alkmaar",
        [{"resultTypeKind": "After90Minutes", "resultOrderID": 2, "pointsTeam1": 0, "pointsTeam2": 3}],
    )
    identity = [{
        "league_shortcut": "la1",
        "match_id": "85382",
        "fixture_identity_status": "WRONG_LALIGA_FIXTURE_IDENTITY",
    }]
    row = build_openligadb_model_feature_rows([provider], identity)[0]
    assert row["fixture_identity_status"] == "WRONG_LALIGA_FIXTURE_IDENTITY"
    assert json.loads(row["model_feature_score_json"])["away"] == 3
    assert row["raw_full_time_score_json"] == row["model_feature_score_json"]


def test_all_twenty_five_corrections_match_provider_native_ordered_team_identity():
    fixtures = [
        (86558, "pl", "AFC Bournemouth", "Brentford F.C.", True),
        (86628, "pl", "AFC Bournemouth", "Nottingham Forest", False),
        (86629, "pl", "Aston Villa", "Sunderland", False),
        (86630, "pl", "Brentford F.C.", "Everton FC", False),
        (86631, "pl", "Chelsea FC", "Leeds United", False),
        (86632, "pl", "Coventry City", "Crystal Palace FC", False),
        (86633, "pl", "Hull City", "Brighton & Hove Albion", False),
        (86634, "pl", "FC Liverpool", "Manchester United FC", False),
        (86635, "pl", "Manchester City", "Fulham FC", False),
        (86636, "pl", "Newcastle United FC", "FC Arsenal", False),
        (86637, "pl", "Tottenham Hotspur FC", "Ipswich Town", False),
        (87412, "ucl", "Viking", "FC Bayern München", True),
        (87778, "uel2026", "AZ Alkmaar", "Hapoel Beer Scheva", True),
        (88290, "uecl2026", "Brighton & Hove Albion F.C.", "FK Kauno Žalgiris", True),
        (87865, "uel2026", "NK Celje", "Olympiakos Piräus", False),
        (88321, "uecl2026", "Lincoln Red Imps", "Hajduk Split", True),
        (88328, "uecl2026", "FC Getafe", "Brighton & Hove Albion F.C.", True),
        (87394, "ucl", "Excelsior Rotterdam", "Feyenoord Rotterdam", True),
        (87409, "ucl", "Galatasaray Istanbul", "Excelsior Rotterdam", True),
        (87432, "ucl", "Paris St. Germain", "Excelsior Rotterdam", True),
        (87445, "ucl", "FC Barcelona", "Aston Villa", True),
        (87469, "ucl", "Sabah", "Excelsior Rotterdam", False),
        (87480, "ucl", "FC Barcelona", "Manchester City", False),
        (87508, "ucl", "Sporting CP", "Excelsior Rotterdam", False),
        (87517, "ucl", "Excelsior Rotterdam", "Como 1907", False),
    ]
    rows = [
        _provider_row(event_id, league, home, away, [], finished=finished)
        for event_id, league, home, away, finished in fixtures
    ]
    features = build_openligadb_model_feature_rows(rows)
    assert len(features) == 25
    assert all(
        json.loads(row["model_feature_correction_json"]) is not None
        for row in features
    )
    corrected_status = {
        row["match_id"]: row["model_feature_status"]
        for row in features
    }
    for event_id in range(86628, 86638):
        assert corrected_status[str(event_id)] == "completed"


def test_worldcup_unknown_results_use_cc0_regulation_scores_not_final_penalty_scores():
    rows = [
        _provider_row(
            80099,
            "wm26",
            "Mexiko",
            "Südafrika",
            [
                {"resultTypeKind": "HalfTime", "resultOrderID": 1, "pointsTeam1": 1, "pointsTeam2": 0},
                {"resultTypeKind": "Unknown", "resultOrderID": 5, "pointsTeam1": 2, "pointsTeam2": 0},
            ],
            kickoff_utc="2026-06-11T19:00:00Z",
        ),
        _provider_row(
            82101,
            "wm26",
            "Deutschland",
            "Paraguay",
            [
                {"resultTypeKind": "HalfTime", "resultOrderID": 1, "pointsTeam1": 0, "pointsTeam2": 1},
                {"resultTypeKind": "After90Minutes", "resultOrderID": 2, "pointsTeam1": 1, "pointsTeam2": 1},
                {"resultTypeKind": "AfterExtraTime", "resultOrderID": 3, "pointsTeam1": 1, "pointsTeam2": 1},
                {"resultTypeKind": "AfterPenalties", "resultOrderID": 4, "pointsTeam1": 4, "pointsTeam2": 5},
                {"resultTypeKind": "Unknown", "resultOrderID": 5, "pointsTeam1": 4, "pointsTeam2": 5},
            ],
            kickoff_utc="2026-06-29T20:30:00Z",
        ),
        _provider_row(
            82107,
            "wm26",
            "Belgien",
            "Senegal",
            [
                {"resultTypeKind": "HalfTime", "resultOrderID": 1, "pointsTeam1": 0, "pointsTeam2": 1},
                {"resultTypeKind": "After90Minutes", "resultOrderID": 2, "pointsTeam1": 2, "pointsTeam2": 2},
                {"resultTypeKind": "AfterExtraTime", "resultOrderID": 3, "pointsTeam1": 3, "pointsTeam2": 2},
                {"resultTypeKind": "Unknown", "resultOrderID": 5, "pointsTeam1": 3, "pointsTeam2": 2},
            ],
            kickoff_utc="2026-07-01T20:00:00Z",
        ),
    ]
    original = json.dumps(rows, sort_keys=True)
    features = build_openligadb_model_feature_rows(rows)
    by_id = {row["match_id"]: row for row in features}

    assert json.dumps(rows, sort_keys=True) == original
    assert len(features) == 3

    regulation_only = by_id["80099"]
    assert json.loads(regulation_only["raw_full_time_score_json"]) is None
    assert json.loads(regulation_only["model_feature_score_json"])["home"] == 2
    assert json.loads(regulation_only["model_feature_score_json"])["away"] == 0
    assert json.loads(regulation_only["model_feature_correction_json"])[
        "openligadb_unknown_result_semantics"
    ] == "REGULATION_TIME"

    penalties = by_id["82101"]
    assert json.loads(penalties["model_feature_score_json"])["home"] == 1
    assert json.loads(penalties["model_feature_score_json"])["away"] == 1
    correction = json.loads(penalties["model_feature_correction_json"])
    assert correction["extra_time_score"] == [1, 1]
    assert correction["penalty_shootout_score"] == [3, 4]
    assert correction["openligadb_unknown_result_semantics"] == "AFTER_PENALTIES"

    extra_time = by_id["82107"]
    assert json.loads(extra_time["model_feature_score_json"])["home"] == 2
    assert json.loads(extra_time["model_feature_score_json"])["away"] == 2
    assert json.loads(extra_time["model_feature_correction_json"])[
        "openligadb_unknown_result_semantics"
    ] == "AFTER_EXTRA_TIME"

    summary = summarize_worldcup_model_features(features)
    assert summary["reference_rows"] == 104
    assert summary["provider_worldcup_rows"] == 3
    assert summary["reference_reconciled_rows"] == 3
    assert summary["not_reference_reconciled_rows"] == 0
    assert summary["unknown_result_semantics_counts"] == {
        "AFTER_EXTRA_TIME": 1,
        "AFTER_PENALTIES": 1,
        "REGULATION_TIME": 1,
    }
    assert summary["explicit_result_kind_row_counts"]["After90Minutes"] == 2


def test_worldcup_cc0_reference_has_104_unique_pairs_and_explicit_utc_offsets():
    from pathlib import Path
    import re

    reference_path = (
        Path(__file__).resolve().parents[1]
        / "data"
        / "reference"
        / "openfootball_worldcup_2026_cc0.json"
    )
    reference = json.loads(reference_path.read_text(encoding="utf-8"))
    matches = reference["matches"]
    pairings = {
        (item["home_team"], item["away_team"])
        for item in matches
    }

    assert reference["license"] == "CC0-1.0"
    assert len(matches) == 104
    assert len(pairings) == 104
    assert all(item["score"]["ft"] and item["score"]["ht"] for item in matches)
    assert all(
        re.fullmatch(r"\d{1,2}:\d{2} UTC[+-]\d{1,2}", item["time"])
        for item in matches
    )


def test_worldcup_row_level_audit_maps_all_104_provider_events():
    from collections import Counter
    from pathlib import Path
    import csv

    audit_path = (
        Path(__file__).resolve().parents[1]
        / "diagnostics"
        / "openligadb_worldcup_2026_match_reference_map_2026-11-24.csv"
    )
    with audit_path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="|"))

    assert len(rows) == 104
    assert len({row["openligadb_match_id"] for row in rows}) == 104
    assert len({row["openfootball_match_number"] for row in rows}) == 104
    assert Counter(row["unknown_result_semantics"] for row in rows) == {
        "REGULATION_TIME": 95,
        "AFTER_EXTRA_TIME": 5,
        "AFTER_PENALTIES": 4,
    }
    assert all(row["kickoff_utc"] for row in rows)


def test_worldcup_overlay_reconciles_all_104_reference_pairings_and_regulation_scores():
    import csv
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    reference = json.loads(
        (root / "data" / "reference" / "openfootball_worldcup_2026_cc0.json").read_text(
            encoding="utf-8"
        )
    )
    with (
        root
        / "diagnostics"
        / "openligadb_worldcup_2026_match_reference_map_2026-11-24.csv"
    ).open(encoding="utf-8", newline="") as handle:
        mapping = list(csv.DictReader(handle, delimiter="|"))

    reference_by_number = {
        int(item["source_match_number"]): item for item in reference["matches"]
    }
    provider_rows = []
    for item in mapping:
        source = reference_by_number[int(item["openfootball_match_number"])]
        score = source["score"]
        ft = score["ft"]
        ht = score["ht"]
        et = score["et"]
        penalties = score["p"]
        semantics = item["unknown_result_semantics"]
        if semantics == "REGULATION_TIME":
            unknown = ft
        elif semantics == "AFTER_EXTRA_TIME":
            unknown = et
        else:
            unknown = [et[0] + penalties[0], et[1] + penalties[1]]
        results = [
            {"resultTypeKind": "HalfTime", "resultOrderID": 1, "pointsTeam1": ht[0], "pointsTeam2": ht[1]},
            {"resultTypeKind": "Unknown", "resultOrderID": 5, "pointsTeam1": unknown[0], "pointsTeam2": unknown[1]},
        ]
        if semantics == "AFTER_EXTRA_TIME":
            results.append(
                {"resultTypeKind": "AfterExtraTime", "resultOrderID": 3, "pointsTeam1": et[0], "pointsTeam2": et[1]}
            )
        elif semantics == "AFTER_PENALTIES":
            results.append(
                {"resultTypeKind": "AfterPenalties", "resultOrderID": 4, "pointsTeam1": unknown[0], "pointsTeam2": unknown[1]}
            )
        provider_rows.append(
            _provider_row(
                int(item["openligadb_match_id"]),
                "wm26",
                item["home_team_provider"],
                item["away_team_provider"],
                results,
                kickoff_utc=item["kickoff_utc"],
            )
        )

    original = json.dumps(provider_rows, sort_keys=True)
    features = build_openligadb_model_feature_rows(provider_rows)
    summary = summarize_worldcup_model_features(features)

    assert json.dumps(provider_rows, sort_keys=True) == original
    assert len(features) == 104
    assert summary["reference_rows"] == 104
    assert summary["provider_worldcup_rows"] == 104
    assert summary["reference_reconciled_rows"] == 104
    assert summary["not_reference_reconciled_rows"] == 0
    assert summary["unknown_result_semantics_counts"] == {
        "AFTER_EXTRA_TIME": 5,
        "AFTER_PENALTIES": 4,
        "REGULATION_TIME": 95,
    }
    features_by_id = {row["match_id"]: row for row in features}
    for item in mapping:
        reference_match = reference_by_number[int(item["openfootball_match_number"])]
        expected = reference_match["score"]["ft"]
        actual = json.loads(
            features_by_id[item["openligadb_match_id"]]["model_feature_score_json"]
        )
        assert [actual["home"], actual["away"]] == expected

    assert all(
        json.loads(row["model_feature_correction_json"])["source_id"] == "openfootball"
        for row in features
    )
    assert all(
        json.loads(row["model_feature_score_json"])["result_type"] == "After90Minutes"
        for row in features
    )

def test_uefa_kickoff_score_and_team_identity_corrections_preserve_raw_observations():
    rows = [
        _provider_row(
            87865, "uel2026", "NK Celje", "Olympiakos Piräus", [],
            finished=False, kickoff_utc="2026-12-10T20:00:00Z",
        ),
        _provider_row(
            88321, "uecl2026", "Lincoln Red Imps", "Hajduk Split",
            [{"resultTypeKind": "After90Minutes", "resultOrderID": 2, "pointsTeam1": 0, "pointsTeam2": 0}],
        ),
        _provider_row(
            88328, "uecl2026", "FC Getafe", "Brighton & Hove Albion F.C.",
            [{"resultTypeKind": "After90Minutes", "resultOrderID": 2, "pointsTeam1": 0, "pointsTeam2": 0}],
        ),
        _provider_row(87394, "ucl", "Excelsior Rotterdam", "Feyenoord Rotterdam", []),
        _provider_row(87409, "ucl", "Galatasaray Istanbul", "Excelsior Rotterdam", []),
        _provider_row(87432, "ucl", "Paris St. Germain", "Excelsior Rotterdam", []),
        _provider_row(87445, "ucl", "FC Barcelona", "Aston Villa", []),
        _provider_row(87469, "ucl", "Sabah", "Excelsior Rotterdam", [], finished=False),
        _provider_row(87480, "ucl", "FC Barcelona", "Manchester City", [], finished=False),
        _provider_row(87508, "ucl", "Sporting CP", "Excelsior Rotterdam", [], finished=False),
        _provider_row(87517, "ucl", "Excelsior Rotterdam", "Como 1907", [], finished=False),
    ]
    home_356 = {"87394", "87445", "87480", "87517"}
    away_356 = {"87409", "87432", "87469", "87508"}
    for row in rows:
        if row["match_id"] in home_356:
            row["team1_id"] = "356"
        if row["match_id"] in away_356:
            row["team2_id"] = "356"

    original = json.dumps(rows, sort_keys=True)
    features = build_openligadb_model_feature_rows(rows)
    by_id = {row["match_id"]: row for row in features}

    assert json.dumps(rows, sort_keys=True) == original
    kickoff = by_id["87865"]
    assert kickoff["kickoff_utc"] == "2026-12-10T20:00:00Z"
    assert kickoff["model_feature_kickoff_utc"] == "2026-12-10T17:45:00Z"

    for event_id, expected in {"88321": (1, 0), "88328": (0, 1)}.items():
        row = by_id[event_id]
        raw = json.loads(row["raw_full_time_score_json"])
        model = json.loads(row["model_feature_score_json"])
        assert (raw["home"], raw["away"]) == (0, 0)
        assert (model["home"], model["away"]) == expected

    expected_names = {
        "87394": "Excelsior Rotterdam",
        "87409": "Excelsior Rotterdam",
        "87432": "Excelsior Rotterdam",
        "87445": "FC Barcelona",
        "87469": "Excelsior Rotterdam",
        "87480": "FC Barcelona",
        "87508": "Excelsior Rotterdam",
        "87517": "Excelsior Rotterdam",
    }
    for event_id in home_356 | away_356:
        row = by_id[event_id]
        assert row["model_feature_status"] == "identity_quarantined"
        assert expected_names[event_id] in (row["home_team"], row["away_team"])
        assert json.loads(row["model_feature_correction_json"])["correction_id"].endswith(
            "team356-identity-quarantine"
        )


def test_laliga_matchday_23_advanced_real_sociedad_real_madrid_kickoff_preserves_raw_timestamp():
    provider = _provider_row(
        85563,
        "la1",
        "Real Sociedad",
        "Real Madrid",
        [],
        finished=False,
        kickoff_utc="2027-02-07T14:30:00Z",
    )
    original = json.dumps(provider, sort_keys=True)

    feature = build_openligadb_model_feature_rows([provider])[0]

    assert json.dumps(provider, sort_keys=True) == original
    assert feature["kickoff_utc"] == "2027-02-07T14:30:00Z"
    assert feature["model_feature_kickoff_utc"] == "2026-12-02T18:00:00Z"
    correction = json.loads(feature["model_feature_correction_json"])
    assert correction["correction_id"] == (
        "openligadb-85563-laliga-md23-advanced-official-kickoff"
    )
    assert "https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-23" in (
        correction["source_urls"]
    )

def test_bundesliga_event_83298_official_kickoff_overlay_preserves_raw_timestamp():
    provider = _provider_row(
        83298,
        "bl1",
        "FC Schalke 04",
        "SV Werder Bremen",
        [],
        finished=False,
        kickoff_utc="2027-01-13T19:30:00Z",
    )
    original = json.dumps(provider, sort_keys=True)

    feature = build_openligadb_model_feature_rows([provider])[0]

    assert json.dumps(provider, sort_keys=True) == original
    assert feature["kickoff_utc"] == "2027-01-13T19:30:00Z"
    assert feature["model_feature_kickoff_utc"] == "2027-01-14T19:30:00Z"
    correction = json.loads(feature["model_feature_correction_json"])
    assert correction["correction_id"] == "openligadb-83298-bundesliga-official-kickoff"
