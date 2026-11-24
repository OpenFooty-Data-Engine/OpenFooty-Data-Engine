import csv
import io
import json
import zipfile

import pytest

from openfooty.layer4_artifact_reconciliation import build_artifact_reconciliation


def _csv_bytes(rows, fields):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def _artifact(tmp_path, *, unknown_team=False, flag_result_inconsistency=False):
    teams = []
    fixtures = []
    observations = []
    openfootball_names = [
        "AFC Bournemouth", "Arsenal FC", "Aston Villa FC", "Brentford FC",
        "Brighton & Hove Albion FC", "Chelsea FC", "Coventry City FC", "Crystal Palace FC",
        "Everton FC", "Fulham FC", "Hull City AFC", "Ipswich Town FC", "Leeds United FC",
        "Liverpool FC", "Manchester City FC", "Manchester United FC", "Newcastle United FC",
        "Nottingham Forest FC", "Sunderland AFC", "Tottenham Hotspur FC",
    ]
    provider_names = [
        "AFC Bournemouth", "FC Arsenal", "Aston Villa", "Brentford F.C.",
        "Brighton & Hove Albion", "Chelsea FC", "Coventry City", "Crystal Palace FC",
        "Everton FC", "Fulham FC", "Hull City", "Ipswich Town", "Leeds United", "FC Liverpool",
        "Manchester City", "Manchester United FC", "Newcastle United FC", "Nottingham Forest",
        "Sunderland", "Tottenham Hotspur FC",
    ]
    for index, (of_name, provider_name) in enumerate(
        zip(openfootball_names, provider_names, strict=True)
    ):
        teams.append({"team_id": f"team-{index}", "name": of_name})
    for index in range(20):
        next_index = (index + 1) % 20
        away_name = "Unmapped FC" if unknown_team and index == 0 else provider_names[next_index]
        fixtures.append({
            "fixture_id": f"normalized-{index}", "competition_id": "eng-pl",
            "season_id": "eng-pl:2026-27", "home_team_id": f"team-{index}",
            "away_team_id": f"team-{next_index}", "kickoff_date": "2026-11-22",
            "kickoff_time_local": "15:00", "kickoff_timezone": "", "status": "unknown",
            "source_id": "openfootball_football_json", "source_url": "https://example.test/openfootball",
            "retrieved_at_utc": "2026-11-22T12:00:00Z", "parser_version": "1",
            "source_record_id": "", "record_hash": f"hash-{index}",
        })
        observations.append({
            "source_id": "openligadb", "league_shortcut": "pl", "league_season": "2026",
            "match_id": str(index + 1), "kickoff_utc": "2026-11-22T15:00:00Z",
            "match_finished_flag": "false",
            "match_results_json": json.dumps(
                [{"resultTypeKind": "After90Minutes", "pointsTeam1": 2, "pointsTeam2": 0}]
            ) if flag_result_inconsistency and index == 0 else "[]",
            "result_verification_status": "unverified",
            "team1_name": provider_names[index], "team2_name": away_name,
            "source_url": "https://api.openligadb.de/getmatchdata/pl/2026",
            "retrieved_at_utc": "2026-11-22T12:00:00Z", "parser_version": "2",
            "source_record_id": str(index + 1), "record_hash": f"provider-hash-{index}",
        })
    openfootball_bl = [
        "FC Bayern München", "Borussia Dortmund", "RB Leipzig", "VfB Stuttgart",
        "TSG 1899 Hoffenheim", "Bayer 04 Leverkusen", "SC Freiburg",
        "Eintracht Frankfurt", "FC Augsburg", "1. FSV Mainz 05",
        "1. FC Union Berlin", "Borussia Mönchengladbach", "Hamburger SV",
        "1. FC Köln", "SV Werder Bremen", "FC Schalke 04", "SV 07 Elversberg",
        "SC Paderborn 07",
    ]
    provider_bl = [
        "FC Bayern München", "Borussia Dortmund", "RB Leipzig", "VfB Stuttgart",
        "TSG Hoffenheim", "Bayer 04 Leverkusen", "SC Freiburg",
        "Eintracht Frankfurt", "FC Augsburg", "1. FSV Mainz 05",
        "1. FC Union Berlin", "Borussia Mönchengladbach", "Hamburger SV",
        "1. FC Köln", "SV Werder Bremen", "FC Schalke 04", "SV 07 Elversberg",
        "SC Paderborn 07",
    ]
    for index, (of_name, provider_name) in enumerate(
        zip(openfootball_bl, provider_bl, strict=True)
    ):
        teams.append({"team_id": f"bl-team-{index}", "name": of_name})
    for index in range(18):
        next_index = (index + 1) % 18
        fixtures.append({
            "fixture_id": f"bl-normalized-{index}", "competition_id": "de-bundesliga",
            "season_id": "de-bundesliga:2026-27", "home_team_id": f"bl-team-{index}",
            "away_team_id": f"bl-team-{next_index}", "kickoff_date": "2026-11-22",
            "kickoff_time_local": "", "kickoff_timezone": "", "status": "unknown",
            "source_id": "openfootball_football_json", "source_url": "https://example.test/openfootball/bl1",
            "retrieved_at_utc": "2026-11-22T12:00:00Z", "parser_version": "1",
            "source_record_id": "", "record_hash": f"bl-hash-{index}",
        })
        observations.append({
            "source_id": "openligadb", "league_shortcut": "bl1", "league_season": "2026",
            "match_id": str(1000 + index), "kickoff_utc": "2026-11-22T15:00:00Z",
            "match_finished_flag": "false", "match_results_json": "[]",
            "result_verification_status": "unverified",
            "team1_name": provider_bl[index], "team2_name": provider_bl[next_index],
            "source_url": "https://api.openligadb.de/getmatchdata/bl1/2026",
            "retrieved_at_utc": "2026-11-22T12:00:00Z", "parser_version": "2",
            "source_record_id": str(1000 + index), "record_hash": f"bl-provider-hash-{index}",
        })
    path = tmp_path / "artifact.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("teams.csv", _csv_bytes(teams, ["team_id", "name"]))
        archive.writestr("fixtures.csv", _csv_bytes(fixtures, list(fixtures[0])))
        archive.writestr("provider_match_observations.csv", _csv_bytes(observations, list(observations[0])))
    return path


def test_artifact_reconciliation_keeps_missing_timezone_unverified(tmp_path):
    report = build_artifact_reconciliation(_artifact(tmp_path))
    comparison = report["comparisons"][0]

    assert comparison["openligadb_roster_reaudit"]["status"] == "PASS"
    assert comparison["reconciliation"]["status_counts"]["KICKOFF_UNVERIFIABLE"] == 20
    assert comparison["reconciliation"]["status_counts"]["SOURCE_ONLY"] == 0
    assert comparison["reconciliation"]["status_counts"]["AMBIGUOUS_DUPLICATE_PAIRING"] == 0
    assert comparison["openfootball_timezone_coverage"]["timezone_present_count"] == 0
    sample_case = comparison["reconciliation"]["cases"][0]
    assert sample_case["openfootball"]["status"] == "unknown"
    assert sample_case["openligadb"]["status"] == "unknown"
    assert sample_case["openligadb"]["status_basis"] == "match_finished_flag_false_status_unclassified"
    assert sample_case["openligadb"]["future_kickoff_candidate"] is True
    assert sample_case["openfootball"]["source_record_id_kind"] == "normalized_fixture_id_not_provider_native_id"
    assert sample_case["openfootball"]["record_hash"] == "hash-0"
    assert report["comparisons"][1]["reconciliation"]["status_counts"]["KICKOFF_UNVERIFIABLE"] == 18
    assert report["comparisons"][1]["openfootball_timezone_coverage"]["local_time_present_count"] == 0
    assert report["comparisons"][0]["result_availability_vs_finished_flag_counts"] == {
        "result_not_reported|finished_flag=false|result_missing": 20
    }
    assert report["comparisons"][0]["openligadb_result_verification_status_counts"] == {"unverified": 20}
    assert report["comparisons"][0]["openfootball_result_availability_counts"] == {"result_not_reported": 20}
    assert report["comparisons"][0]["openligadb_result_availability_counts"] == {"result_missing": 20}
    assert report["comparisons"][0]["openligadb_finished_flag_counts"] == {"false": 20}
    assert report["comparisons"][0]["result_availability_mismatch_count"] == 0
    assert report["comparisons"][0]["unverified_openligadb_results_present_count"] == 0
    assert report["comparisons"][0]["provider_flag_result_inconsistencies"] == []
    assert report["comparisons"][0]["calendar_date_offset_counts_utc_minus_openfootball_local_date"] == {"0": 20}
    assert report["acceptance"]["fixture_status_transitions_verified"] is False
    assert report["acceptance"]["score_verification_authorized"] is False
    assert report["acceptance"]["ordered_pairing_reconciliation_passed"] is True
    assert report["acceptance"]["kickoff_instants_verified"] is False
    assert report["acceptance"]["canonical_promotion_authorized"] is False
    assert report["acceptance"]["prediction_use_authorized"] is True
    assert report["acceptance"]["training_use_authorized"] is True


def test_artifact_reconciliation_rejects_unmapped_team_names(tmp_path):
    with pytest.raises(ValueError, match="Unmapped team name"):
        build_artifact_reconciliation(_artifact(tmp_path, unknown_team=True))


def test_artifact_reconciliation_requires_all_source_snapshots(tmp_path):
    path = tmp_path / "incomplete.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("teams.csv", "team_id,name\\n")
    with pytest.raises(ValueError, match="fixtures.csv"):
        build_artifact_reconciliation(path)


def test_finished_flag_false_with_after_90_score_is_reported_as_internal_inconsistency(tmp_path):
    report = build_artifact_reconciliation(
        _artifact(tmp_path, flag_result_inconsistency=True)
    )
    inconsistencies = report["comparisons"][0]["provider_flag_result_inconsistencies"]

    assert len(inconsistencies) == 1
    assert report["comparisons"][0]["result_availability_mismatch_count"] == 1
    assert inconsistencies[0]["score_after_90"] == {"home": 2, "away": 0}
    assert inconsistencies[0]["result_verification_status"] == "unverified"
