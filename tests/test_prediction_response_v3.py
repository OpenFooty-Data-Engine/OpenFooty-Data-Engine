from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from openfooty.prediction_contract_v3 import (
    PredictionContractV3Error,
    validate_prediction_response_v3,
)
from openfooty.prediction_response_v2 import build_prediction_response_v2
from openfooty.prediction_response_v3 import build_prediction_response_v3
from tests.test_prediction_response_v2 import NOW, request, setup_inputs

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "contracts" / "prediction-data-response.v3.schema.json"
V2_SCHEMA_PATH = Path(__file__).resolve().parents[1] / "contracts" / "prediction-data-response.v2.schema.json"
TARGET_FIXTURE_ID = "legacy-fixture-1"


def _trim_history(data_dir: Path, keep: int) -> None:
    keep_ids = {f"past-{index:02d}" for index in range(1, keep + 1)}
    for name, predicate in (
        ("fixtures.csv", lambda row: row["fixture_id"] == TARGET_FIXTURE_ID or row["fixture_id"] in keep_ids),
        ("results.csv", lambda row: row["fixture_id"] in keep_ids),
        ("match_statistics.csv", lambda row: row["fixture_id"] in keep_ids),
    ):
        path = data_dir / name
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            fields = reader.fieldnames
            rows = [row for row in reader if predicate(row)]
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)


def _build(tmp_path, monkeypatch, *, keep: int = 10, tactical_assessment: dict | None = None) -> dict:
    data_dir, paths = setup_inputs(tmp_path, monkeypatch, include_history=True)
    _trim_history(data_dir, keep)
    return build_prediction_response_v3(
        request(),
        data_dir=data_dir,
        team_registry_path=paths["team"],
        fixture_registry_path=paths["fixture"],
        schedule_evidence_path=paths["schedule"],
        freshness_limit_hours=24,
        now=datetime.fromisoformat(NOW.replace("Z", "+00:00")),
        snapshot_metadata={"run_id": "v3-run", "artifact_id": "v3-artifact", "head_sha": "a" * 40},
        tactical_assessment=tactical_assessment,
    )


def _schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def test_ten_match_history_is_full_and_removes_history_blocker(tmp_path, monkeypatch):
    response = _build(tmp_path, monkeypatch, keep=10)
    Draft202012Validator(_schema(), format_checker=FormatChecker()).validate(response)
    assert validate_prediction_response_v3(response)["valid"] is True
    for side in ("home", "away"):
        profile = response["team_profiles"][side]
        assert profile["evidence_coverage"]["recent_matches"] == {
            "count": 10, "minimum": 6, "full": 10, "status": "full",
        }
        assert profile["evidence_coverage"]["venue_matches"]["count"] == 10
        assert "team_profiles_{}_history_incomplete".format(side) not in response["diagnostics"]["blockers"]
        assert f"team_profiles.{side}.history_limited" in response["diagnostics"]["warnings"]
    assert response["contract_version"] == "openfooty-prediction-data-v3"
    assert response["policy_version"] == "pdf-minimum-v1"


def test_six_match_history_is_limited_and_unblocks(tmp_path, monkeypatch):
    response = _build(tmp_path, monkeypatch, keep=6)
    for side in ("home", "away"):
        profile = response["team_profiles"][side]
        assert profile["evidence_coverage"]["recent_matches"]["count"] == 6
        assert profile["evidence_coverage"]["recent_matches"]["status"] == "limited"
        assert "team_profiles_{}_history_incomplete".format(side) not in response["diagnostics"]["blockers"]
    assert validate_prediction_response_v3(response)["valid"] is True


def test_five_match_history_is_insufficient_and_keeps_blocker(tmp_path, monkeypatch):
    response = _build(tmp_path, monkeypatch, keep=5)
    for side in ("home", "away"):
        profile = response["team_profiles"][side]
        assert profile["evidence_coverage"]["recent_matches"]["status"] == "insufficient"
        assert "team_profiles_{}_history_incomplete".format(side) in response["diagnostics"]["blockers"]
    assert validate_prediction_response_v3(response)["valid"] is True


def test_availability_is_unknown_and_tactics_are_unavailable(tmp_path, monkeypatch):
    response = _build(tmp_path, monkeypatch, keep=10)
    for side in ("home", "away"):
        profile = response["team_profiles"][side]
        assert profile["availability"] == {
            "status": "unknown", "players": [], "as_of_utc": None, "source_provenance": [],
        }
        tactics = profile["tactics"]
        assert tactics["assessment_basis"] == "unavailable"
        assert tactics["matches_reviewed"] == 0
        assert all(tactics[name] is None for name in (
            "playing_style", "defensive_structure", "attacking_approach", "tactical_compatibility",
        ))


def test_rule_scored_tactics_are_emitted_when_supplied(tmp_path, monkeypatch):
    sub_scores = {
        "playing_style": 65.0,
        "defensive_structure": 70.0,
        "attacking_approach": 75.0,
        "tactical_compatibility": 68.4,
    }
    assessment = {
        "available": True,
        "matches_reviewed": 10,
        "rules_version": "tactical-rank-rules-v1",
        "cross_division": False,
        "home": {"sub_scores": sub_scores},
        "away": {"sub_scores": sub_scores},
    }
    response = _build(tmp_path, monkeypatch, keep=10, tactical_assessment=assessment)
    Draft202012Validator(_schema(), format_checker=FormatChecker()).validate(response)
    assert validate_prediction_response_v3(response)["valid"] is True
    for side in ("home", "away"):
        tactics = response["team_profiles"][side]["tactics"]
        assert tactics["assessment_basis"] == "rule_scored"
        assert tactics["matches_reviewed"] == 10
        assert tactics["rules_version"] == "tactical-rank-rules-v1"
        assert tactics["cross_division"] is False
        assert tactics["tactical_compatibility"] == 68.4


def test_opponent_strength_is_null_with_reason_never_invented(tmp_path, monkeypatch):
    response = _build(tmp_path, monkeypatch, keep=10)
    for side in ("home", "away"):
        for match in response["team_profiles"][side]["recent_matches"]:
            assert match["opponent_strength_status"] == "unrated"
            assert match["opponent_strength"] is None
            assert match["opponent_strength_unavailable_reason"]
            assert match["opponent_strength_basis"] == "unavailable"


def test_v2_builder_output_is_unchanged_and_has_no_v3_keys(tmp_path, monkeypatch):
    data_dir, paths = setup_inputs(tmp_path, monkeypatch, include_history=True)
    response = build_prediction_response_v2(
        request(),
        data_dir=data_dir,
        team_registry_path=paths["team"],
        fixture_registry_path=paths["fixture"],
        schedule_evidence_path=paths["schedule"],
        freshness_limit_hours=24,
        now=datetime.fromisoformat(NOW.replace("Z", "+00:00")),
    )
    schema = json.loads(V2_SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(response)
    assert response["contract_version"] == "openfooty-prediction-data-v2"
    for side in ("home", "away"):
        profile = response["team_profiles"][side]
        assert "evidence_coverage" not in profile
        assert "tactics" not in profile
        assert profile["availability"] is None
        assert all("opponent_strength" not in match for match in profile["recent_matches"])


def test_v3_contract_rejects_coverage_count_mismatch(tmp_path, monkeypatch):
    response = _build(tmp_path, monkeypatch, keep=10)
    response["team_profiles"]["home"]["evidence_coverage"]["recent_matches"]["count"] = 9
    try:
        validate_prediction_response_v3(response)
    except PredictionContractV3Error as error:
        assert "coverage count" in str(error)
    else:
        raise AssertionError("expected a coverage count violation")


def test_v3_contract_rejects_rated_null_strength(tmp_path, monkeypatch):
    response = _build(tmp_path, monkeypatch, keep=10)
    match = response["team_profiles"]["home"]["recent_matches"][0]
    match["opponent_strength_status"] = "rated"
    response["team_profiles"]["home"]["evidence_coverage"]["rated_opponents"]["count"] = 1
    try:
        validate_prediction_response_v3(response)
    except PredictionContractV3Error as error:
        assert "rated opponent strength" in str(error)
    else:
        raise AssertionError("expected a rated-null violation")


def test_v3_contract_rejects_unknown_availability_with_players(tmp_path, monkeypatch):
    response = _build(tmp_path, monkeypatch, keep=10)
    availability = response["team_profiles"]["home"]["availability"]
    availability["players"] = [{"player_id": "p1"}]
    try:
        validate_prediction_response_v3(response)
    except PredictionContractV3Error as error:
        assert "unknown availability" in str(error)
    else:
        raise AssertionError("expected an unknown-availability violation")
