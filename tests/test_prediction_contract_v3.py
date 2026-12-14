from __future__ import annotations

import json
from pathlib import Path

import pytest

from openfooty.prediction_contract_v3 import (
    PredictionContractV3Error,
    validate_prediction_response_v3,
)

EXAMPLE_PATH = (
    Path(__file__).resolve().parents[1]
    / "contracts"
    / "examples"
    / "prediction-data-response.v3.example.json"
)
SCHEMA_PATH = (
    Path(__file__).resolve().parents[1]
    / "contracts"
    / "prediction-data-response.v3.schema.json"
)


def _example() -> dict:
    return json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))


def test_example_validates_against_schema_and_semantics():
    from jsonschema import Draft202012Validator, FormatChecker

    response = _example()
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(response)
    assert validate_prediction_response_v3(response)["valid"] is True


def test_wrong_contract_version_is_rejected():
    response = _example()
    response["contract_version"] = "openfooty-prediction-data-v2"
    with pytest.raises(PredictionContractV3Error, match="unsupported"):
        validate_prediction_response_v3(response)


def test_missing_policy_version_is_rejected():
    response = _example()
    response.pop("policy_version")
    with pytest.raises(PredictionContractV3Error, match="policy_version"):
        validate_prediction_response_v3(response)


def test_recent_matches_coverage_count_mismatch_is_rejected():
    response = _example()
    response["team_profiles"]["home"]["evidence_coverage"]["recent_matches"]["count"] = 9
    with pytest.raises(PredictionContractV3Error, match="recent_matches coverage count"):
        validate_prediction_response_v3(response)


def test_venue_matches_coverage_count_mismatch_is_rejected():
    response = _example()
    response["team_profiles"]["away"]["evidence_coverage"]["venue_matches"]["count"] = 3
    with pytest.raises(PredictionContractV3Error, match="venue_matches coverage count"):
        validate_prediction_response_v3(response)


def test_rated_opponents_coverage_count_mismatch_is_rejected():
    response = _example()
    response["team_profiles"]["home"]["evidence_coverage"]["rated_opponents"]["count"] = 10
    with pytest.raises(PredictionContractV3Error, match="rated_opponents coverage count"):
        validate_prediction_response_v3(response)


def test_coverage_status_contradiction_is_rejected():
    response = _example()
    response["team_profiles"]["home"]["evidence_coverage"]["rated_opponents"]["status"] = "full"
    with pytest.raises(PredictionContractV3Error, match="status contradicts"):
        validate_prediction_response_v3(response)


def test_rated_status_requires_numeric_strength():
    response = _example()
    match = next(
        item for item in response["team_profiles"]["home"]["recent_matches"]
        if item["opponent_strength_status"] == "rated"
    )
    match["opponent_strength"] = None
    with pytest.raises(PredictionContractV3Error, match="rated opponent strength"):
        validate_prediction_response_v3(response)


def test_null_strength_requires_unavailable_reason():
    response = _example()
    match = next(
        item for item in response["team_profiles"]["home"]["recent_matches"]
        if item["opponent_strength_status"] == "unrated"
    )
    match["opponent_strength_unavailable_reason"] = None
    with pytest.raises(PredictionContractV3Error, match="unavailable reason"):
        validate_prediction_response_v3(response)


def test_unrated_status_requires_null_strength():
    response = _example()
    match = next(
        item for item in response["team_profiles"]["home"]["recent_matches"]
        if item["opponent_strength_status"] == "unrated"
    )
    match["opponent_strength"] = 42.0
    with pytest.raises(PredictionContractV3Error, match="unrated opponent strength"):
        validate_prediction_response_v3(response)


def test_unknown_availability_with_players_is_rejected():
    response = _example()
    response["team_profiles"]["home"]["availability"]["players"] = [{"player_id": "p1"}]
    with pytest.raises(PredictionContractV3Error, match="unknown availability"):
        validate_prediction_response_v3(response)


def test_unavailable_tactics_with_sub_scores_is_rejected():
    response = _example()
    response["team_profiles"]["home"]["tactics"]["playing_style"] = 55.0
    with pytest.raises(PredictionContractV3Error, match="unavailable tactics"):
        validate_prediction_response_v3(response)


def test_shared_v2_invariant_is_enforced_for_v3():
    response = _example()
    response["prediction_action_ready"] = True
    with pytest.raises(PredictionContractV3Error, match="prediction action"):
        validate_prediction_response_v3(response)
