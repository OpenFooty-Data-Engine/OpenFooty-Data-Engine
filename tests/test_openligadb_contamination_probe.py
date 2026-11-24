from __future__ import annotations

import csv
import hashlib
import json

import pytest

from openfooty.openligadb_contamination_probe import (
    differing_fields,
    project_baseline_row,
    payload_hash,
    project_provider_match,
    run_probe,
    verify_baseline_checksum,
)


def provider_match(team1_name: str = "AFC Ajax") -> dict:
    return {
        "matchID": 1,
        "leagueId": 4936,
        "leagueName": "LaLiga EA Sports 2026/2027",
        "leagueShortcut": "la1",
        "leagueSeason": 2026,
        "matchDateTimeUTC": "2026-08-19T19:00:00Z",
        "matchIsFinished": True,
        "team1": {"teamId": 1135, "teamName": team1_name},
        "team2": {"teamId": 1133, "teamName": "Real Madrid"},
        "matchResults": [
            {
                "pointsTeam1": 1,
                "pointsTeam2": 0,
                "resultTypeID": 2,
                "resultTypeKind": "After90Minutes",
            }
        ],
        "lastUpdateDateTime": "2026-08-21T08:05:38.633",
    }


def write_baseline(path, row: dict) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)


def fake_fetch_for(match_payload: dict, single_payload: dict):
    def fetch(path: str):
        if path == "/getavailableleagues/2026":
            return [
                {
                    "leagueId": 4936,
                    "leagueName": "LaLiga EA Sports 2026/2027",
                    "leagueShortcut": "la1",
                    "leagueSeason": 2026,
                }
            ]
        if path == "/getmatchdata/la1/2026":
            return [match_payload]
        if path == "/getmatchdata/1":
            return single_payload
        raise AssertionError(path)

    return fetch


def test_projection_preserves_identity_and_result_kind():
    projected = project_provider_match(provider_match())
    assert (
        projected["league_id"],
        projected["league_shortcut"],
        projected["team1_name"],
    ) == ("4936", "la1", "AFC Ajax")
    results = json.loads(projected["match_results_json"])
    assert results[0]["resultTypeKind"] == "After90Minutes"


def test_baseline_result_json_is_normalized():
    row = project_provider_match(provider_match())
    row["match_results_json"] = json.dumps(
        json.loads(row["match_results_json"]),
        indent=2,
    )
    assert project_baseline_row(row)["match_results_json"] == (
        project_provider_match(provider_match())["match_results_json"]
    )


def test_differing_fields_reports_team_identity_difference():
    left = project_provider_match(provider_match())
    right = project_provider_match(provider_match("FC Barcelona"))
    assert differing_fields(left, right) == ["team1_name"]


def test_probe_detects_matching_provider_endpoints(tmp_path):
    original = provider_match()
    row = project_provider_match(original)
    row["record_hash"] = payload_hash(original)
    baseline_path = tmp_path / "baseline.csv"
    write_baseline(baseline_path, row)

    report = run_probe(
        baseline_path,
        expected_baseline_sha256=hashlib.sha256(baseline_path.read_bytes()).hexdigest(),
        fetcher=fake_fetch_for(original, original),
        sleeper=lambda _: None,
        delay_seconds=0,
    )
    assert report["status_counts"] == {
        "RAW_AND_PROJECTION_MATCH": 1
    }
    assert report["all_single_and_season_endpoints_agree_on_compared_fields"] is True
    assert report["safety"]["training_use_authorized"] is True
    assert report["safety"]["prediction_use_authorized"] is True


def test_probe_detects_season_single_disagreement(tmp_path):
    original = provider_match()
    changed = provider_match("FC Barcelona")
    row = project_provider_match(original)
    row["record_hash"] = payload_hash(original)
    baseline_path = tmp_path / "baseline.csv"
    write_baseline(baseline_path, row)

    report = run_probe(
        baseline_path,
        expected_baseline_sha256=hashlib.sha256(baseline_path.read_bytes()).hexdigest(),
        fetcher=fake_fetch_for(original, changed),
        sleeper=lambda _: None,
        delay_seconds=0,
    )
    assert report["status_counts"] == {
        "SEASON_SINGLE_PROJECTION_DISAGREEMENT": 1
    }
    assert report["all_single_and_season_endpoints_agree_on_compared_fields"] is False


def test_probe_reports_raw_hash_difference_when_core_fields_match(tmp_path):
    original = provider_match()
    row = project_provider_match(original)
    row["record_hash"] = "different-raw-payload-hash"
    baseline_path = tmp_path / "baseline.csv"
    write_baseline(baseline_path, row)

    report = run_probe(
        baseline_path,
        expected_baseline_sha256=hashlib.sha256(baseline_path.read_bytes()).hexdigest(),
        fetcher=fake_fetch_for(original, original),
        sleeper=lambda _: None,
        delay_seconds=0,
    )
    assert report["status_counts"] == {
        "PROJECTION_MATCH_RAW_HASH_DIFFERENCE": 1
    }
    assert report["raw_hash_agreement"]["baseline_matches_fresh_season"] == 0
    assert report["raw_hash_agreement"]["fresh_season_matches_single_match"] == 1



def test_payload_difference_paths_identifies_goal_event_changes():
    from openfooty.openligadb_contamination_probe import differing_payload_paths

    season_payload = {
        "matchID": 85382,
        "goals": [{"goalID": 1, "goalGetterName": "Player A"}],
    }
    single_payload = {
        "matchID": 85382,
        "goals": [{"goalID": 2, "goalGetterName": "Player B"}],
    }
    assert differing_payload_paths(season_payload, single_payload) == [
        "goals[0].goalGetterName",
        "goals[0].goalID",
    ]



def test_baseline_checksum_verification_accepts_correct_csv_and_rejects_mismatch(tmp_path):
    baseline_path = tmp_path / "baseline.csv"
    baseline_path.write_text(
        """match_id,team1_name
1,AFC Ajax
""",
        encoding="utf-8",
    )
    expected = hashlib.sha256(baseline_path.read_bytes()).hexdigest()

    assert verify_baseline_checksum(baseline_path, expected) == expected
    with pytest.raises(ValueError, match="Baseline CSV SHA-256 mismatch"):
        verify_baseline_checksum(baseline_path, "0" * 64)


def test_probe_rejects_bad_baseline_before_any_provider_request(tmp_path):
    original = provider_match()
    row = project_provider_match(original)
    row["record_hash"] = payload_hash(original)
    baseline_path = tmp_path / "baseline.csv"
    write_baseline(baseline_path, row)

    def forbidden_fetch(path: str):
        raise AssertionError(f"Provider request must not run before checksum validation: {path}")

    with pytest.raises(ValueError, match="Baseline CSV SHA-256 mismatch"):
        run_probe(
            baseline_path,
            fetcher=forbidden_fetch,
            sleeper=lambda _: None,
            delay_seconds=0,
            expected_baseline_sha256="0" * 64,
        )
