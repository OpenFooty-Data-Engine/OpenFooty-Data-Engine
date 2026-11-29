from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

from openfooty.prediction_contract_v2 import (
    PredictionContractV2Error,
    validate_prediction_response_v2,
)

NOW = "2026-11-29T18:00:00Z"
FIXTURE = "20000000-0000-4000-8000-000000000001"
HOME = "10000000-0000-4000-8000-000000000001"
AWAY = "10000000-0000-4000-8000-000000000002"


def response():
    return {
        "contract_version": "openfooty-prediction-data-v2",
        "request_correlation_id": "request:openfooty:20261129:0001",
        "generated_at_utc": NOW,
        "response_status": "DATA_AVAILABLE",
        "identity_namespace": {
            "canonical_id_namespace": "openfooty-canonical-uuid-v1",
            "team_identity_registry_version": "openfooty-team-identity-registry-v1",
            "fixture_identity_registry_version": "openfooty-fixture-identity-registry-v1",
            "fixture_projection_version": "openfooty-canonical-fixture-projection-v1",
            "schedule_evidence_registry_version": "openfooty-fixture-schedule-evidence-v1",
            "readiness_assessment_version": "openfooty-fixture-readiness-assessment-v1",
        },
        "fixture": {
            "canonical_identity": {"fixture_id": FIXTURE, "home_team_id": HOME, "away_team_id": AWAY, "status": "evidence_reviewed"},
            "source_identity": {"source_id": "source-a", "source_fixture_id": "source-fixture-1", "source_record_hash": "a" * 64},
            "competition_id": "league-a", "season_id": "league-a:2026-27",
            "home_team_name": "Home FC", "away_team_name": "Away FC",
            "lifecycle": {"source_reported_status": "scheduled", "confirmed_status": "scheduled", "confirmation_status": "confirmed"},
            "kickoff": {"kickoff_at_utc": "2026-11-30T19:00:00Z", "evidence_status": "exact"},
            "provenance": {"source_url": "https://example.org/fixture", "retrieved_at_utc": NOW, "parser_version": "1.0", "snapshot_artifact_id": "artifact-1", "snapshot_run_id": "1234", "collection_commit_sha": "a" * 40, "payload_sha256": "b" * 64},
            "freshness": {"status": "fresh", "age_hours": 0.5, "limit_hours": 24},
        },
        "fixture_readiness": {"selection_ready": True, "blockers": []},
        "model_readiness": {"status": "blocked", "approved_evidence_ref": None, "blockers": ["approved_model_component_evidence_missing"]},
        "prediction_action_ready": False,
        "team_profiles": {"home": None, "away": None},
        "diagnostics": {"missing_fields": [], "invalid_observations": [], "conflicts": [], "blockers": [], "warnings": []},
        "error": None,
    }


def test_schema_and_semantic_validator_accept_valid_fixture_selection_but_block_prediction():
    root = Path(__file__).resolve().parents[1]
    schema = json.loads((root / "contracts" / "prediction-data-response.v2.schema.json").read_text())
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(response())
    assert validate_prediction_response_v2(response())["valid"] is True
    assert response()["fixture_readiness"]["selection_ready"] is True
    assert response()["prediction_action_ready"] is False


def test_source_ids_are_separate_from_canonical_ids():
    item = response()["fixture"]
    assert item["source_identity"]["source_fixture_id"] != item["canonical_identity"]["fixture_id"]
    assert item["source_identity"]["source_id"] == "source-a"


def test_unreviewed_identity_cannot_be_selection_ready():
    item = response()
    item["fixture"]["canonical_identity"]["status"] = "identity_unresolved"
    with pytest.raises(PredictionContractV2Error, match="contradicts"):
        validate_prediction_response_v2(item)


def test_unconfirmed_schedule_cannot_be_selection_ready():
    item = response()
    item["fixture"]["lifecycle"]["confirmation_status"] = "unconfirmed"
    with pytest.raises(PredictionContractV2Error, match="contradicts"):
        validate_prediction_response_v2(item)


def test_stale_snapshot_cannot_be_selection_ready():
    item = response()
    item["fixture"]["freshness"]["status"] = "stale"
    with pytest.raises(PredictionContractV2Error, match="contradicts"):
        validate_prediction_response_v2(item)


def test_prediction_action_requires_approved_model_evidence():
    item = response()
    item["prediction_action_ready"] = True
    with pytest.raises(PredictionContractV2Error, match="approved model evidence"):
        validate_prediction_response_v2(item)


def test_prediction_action_requires_selection_readiness():
    item = response()
    item["fixture_readiness"]["selection_ready"] = False
    item["prediction_action_ready"] = True
    item["model_readiness"] = {"status": "approved", "approved_evidence_ref": "evidence:model:v1", "blockers": []}
    with pytest.raises(PredictionContractV2Error, match="fixture selection is blocked"):
        validate_prediction_response_v2(item)


def test_non_available_response_cannot_expose_ready_fixture():
    item = response()
    item["response_status"] = "DATA_INCOMPLETE"
    with pytest.raises(PredictionContractV2Error, match="non-available"):
        validate_prediction_response_v2(item)


def test_v2_contract_does_not_mutate_or_replace_v1_schema():
    root = Path(__file__).resolve().parents[1]
    v1 = root / "contracts" / "prediction-data-response.v1.schema.json"
    v2 = root / "contracts" / "prediction-data-response.v2.schema.json"
    assert v1.is_file()
    assert v2.is_file()
    assert json.loads(v2.read_text())["$id"].endswith(":v2")
