from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker, ValidationError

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
            "schedule_evidence_registry_version": "openfooty-fixture-schedule-evidence-v2",
            "readiness_assessment_version": "openfooty-fixture-readiness-assessment-v2",
        },
        "fixture": {
            "canonical_identity": {"fixture_id": FIXTURE, "home_team_id": HOME, "away_team_id": AWAY, "status": "evidence_reviewed"},
            "source_identity": {"source_id": "source-a", "source_fixture_id": "source-fixture-1", "source_record_hash": "a" * 64},
            "competition_id": "league-a", "season_id": "league-a:2026-27",
            "home_team_name": "Home FC", "away_team_name": "Away FC",
            "lifecycle": {"source_reported_status": "scheduled", "confirmed_status": "scheduled", "confirmation_status": "confirmed"},
            "schedule_evidence": {
                "source_publisher": "Competition organiser",
                "source_url": "https://official.example/fixture",
                "retrieved_at_utc": NOW, "payload_sha256": "c" * 64,
                "retained_artifact_ref": "artifact:official-schedule:123",
                "evidence_refs": ["official:fixture-page"],
                "kickoff_date": "2026-11-30", "kickoff_time_local": "19:00",
                "kickoff_timezone": "Europe/London", "kickoff_at_utc": "2026-11-30T19:00:00Z",
                "kickoff_evidence_status": "exact",
                "reviewer_id": "reviewer-1", "reviewed_at_utc": NOW,
                "freshness_status": "fresh", "age_hours": 0.0, "limit_hours": 24,
            },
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


def test_stale_schedule_evidence_cannot_be_selection_ready():
    item = response()
    item["fixture"]["schedule_evidence"]["freshness_status"] = "stale"
    with pytest.raises(PredictionContractV2Error, match="contradicts"):
        validate_prediction_response_v2(item)


def test_schedule_evidence_age_cannot_exceed_fresh_limit():
    item = response()
    item["fixture"]["schedule_evidence"]["age_hours"] = 25
    with pytest.raises(PredictionContractV2Error, match="contradicts"):
        validate_prediction_response_v2(item)


def test_schedule_freshness_limit_cannot_override_adp01():
    item = response()
    item["fixture"]["freshness"]["limit_hours"] = 36
    with pytest.raises(PredictionContractV2Error, match="contradicts"):
        validate_prediction_response_v2(item)


def test_fixture_kickoff_must_match_reviewed_schedule_evidence():
    item = response()
    item["fixture"]["schedule_evidence"]["kickoff_at_utc"] = "2026-11-30T20:00:00Z"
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


def history_provenance(record_id):
    return {
        "source_id": "source-a",
        "source_record_id": record_id,
        "source_url": "https://example.org/history",
        "retrieved_at_utc": NOW,
        "source_updated_at_utc": None,
        "payload_sha256": None,
        "parser_version": "parser-v1",
        "validation_status": "accepted",
        "raw_evidence_ref": None,
    }


def history_profile(matches):
    return {
        "canonical_team_id": HOME,
        "team_name": "Home FC",
        "profile_version": "openfooty-canonical-team-history-profile-v1",
        "history_match_count": len(matches),
        "history_complete": len(matches) == 10,
        "recent_matches": matches,
        "availability": None,
        "source_provenance": [
            provenance for match in matches for provenance in match["source_provenance"]
        ],
    }


def history_match(index):
    return {
        "source_fixture_id": f"history-{index}",
        "kickoff_at_utc": f"2026-11-{index + 1:02d}T15:00:00Z",
        "venue": "home" if index % 2 == 0 else "away",
        "canonical_opponent_id": AWAY,
        "opponent_name": "Away FC",
        "goals_for": 2,
        "goals_against": 1,
        "statistics": {"shots": 12.0},
        "source_provenance": [
            history_provenance(f"fixture-{index}"),
            history_provenance(f"result-{index}"),
        ],
    }


def test_strict_history_profile_schema_accepts_partial_verified_history():
    item = response()
    matches = [history_match(0), history_match(1)]
    item["team_profiles"]["home"] = history_profile(matches)
    root = Path(__file__).resolve().parents[1]
    schema = json.loads((root / "contracts" / "prediction-data-response.v2.schema.json").read_text())
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(item)
    assert validate_prediction_response_v2(item)["valid"] is True


def test_history_schema_rejects_unrecognized_match_fields():
    item = response()
    match = history_match(0)
    match["opponent_strength"] = 0.8
    item["team_profiles"]["home"] = history_profile([match])
    root = Path(__file__).resolve().parents[1]
    schema = json.loads((root / "contracts" / "prediction-data-response.v2.schema.json").read_text())
    with pytest.raises(ValidationError):
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(item)


def test_history_semantics_reject_inconsistent_completeness_count():
    item = response()
    item["team_profiles"]["home"] = history_profile([history_match(0)])
    item["team_profiles"]["home"]["history_match_count"] = 10
    with pytest.raises(PredictionContractV2Error, match="count/completeness"):
        validate_prediction_response_v2(item)


def test_history_semantics_require_strict_chronological_order():
    item = response()
    item["team_profiles"]["home"] = history_profile([history_match(1), history_match(0)])
    with pytest.raises(PredictionContractV2Error, match="oldest-to-newest"):
        validate_prediction_response_v2(item)
