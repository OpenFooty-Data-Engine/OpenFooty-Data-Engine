import json
from datetime import datetime, timezone
import pytest
from openfooty.prediction_request import PredictionRequestError, build_preflight_response, validate_request


def valid_request():
    return {"request_id": "prediction-req-0001", "competition_id": "eng-pl",
            "season_id": "eng-pl:2026-27", "home_team": "Arsenal",
            "away_team": "Chelsea", "kickoff_date": "2026-12-01"}


def test_valid_current_season_request_is_blocked_without_collection():
    request = validate_request(valid_request())
    response = build_preflight_response(request, now=datetime(2026, 11, 23, tzinfo=timezone.utc))
    assert response["request_status"] == "BLOCKED_NOT_PREDICTION_READY"
    assert response["collection_started"] is False
    assert response["data_returned"] is False
    assert response["prediction_ready"] is False
    assert response["provider_requests_attempted"] == 0
    assert response["integration_gates"]["eligible_sources"] == []


@pytest.mark.parametrize("changes", [
    {"competition_id": "unknown-league"}, {"season_id": "eng-pl:2025-26"},
    {"kickoff_date": "01-12-2026"}, {"home_team": "Chelsea"}, {"request_id": "bad"},
])
def test_invalid_or_out_of_scope_request_is_rejected(changes):
    request = valid_request()
    request.update(changes)
    with pytest.raises(PredictionRequestError):
        validate_request(request)


def test_extra_fields_are_rejected():
    request = valid_request()
    request["source_id"] = "openligadb"
    with pytest.raises(PredictionRequestError):
        validate_request(request)


def test_integration_gate_remains_closed_even_if_collection_flag_is_set(tmp_path):
    request = validate_request(valid_request())
    config = tmp_path / "integration.json"
    config.write_text(json.dumps({"schema_version": 1, "integration_enabled": True,
        "on_demand_collection_enabled": True, "prediction_use_authorized": False,
        "eligible_sources": ["openfootball_football_json"], "reason": "rights pending"}))
    response = build_preflight_response(request, integration_path=config)
    assert response["request_status"] == "BLOCKED_NOT_PREDICTION_READY"
    assert response["provider_requests_attempted"] == 0


def test_preflight_blocks_collection_approved_source_from_prediction(tmp_path):
    request = validate_request(valid_request())
    integration = tmp_path / "integration.json"
    integration.write_text(json.dumps({
        "schema_version": 1,
        "integration_enabled": True,
        "on_demand_collection_enabled": True,
        "collection_handler_implemented": True,
        "prediction_use_authorized": True,
        "eligible_sources": ["openfootball"],
        "reason": "test",
    }))
    response = build_preflight_response(request, integration_path=integration)
    assert response["request_status"] == "BLOCKED_NOT_PREDICTION_READY"
    assert response["integration_gates"]["eligible_sources"] == []
    assert response["integration_gates"]["source_gate_results"]["openfootball"] == {
        "status": "COLLECTION_APPROVED",
        "collection_allowed": True,
        "prediction_allowed": False,
        "eligible": False,
    }
    assert response["provider_requests_attempted"] == 0


def test_preflight_requires_both_collection_and_prediction_allowlist_entries(tmp_path):
    request = validate_request(valid_request())
    integration = tmp_path / "integration.json"
    integration.write_text(json.dumps({
        "schema_version": 1,
        "integration_enabled": True,
        "on_demand_collection_enabled": True,
        "collection_handler_implemented": True,
        "prediction_use_authorized": True,
        "eligible_sources": ["example"],
        "reason": "test",
    }))
    controls = tmp_path / "source_controls.json"
    controls.write_text(json.dumps({
        "schema_version": 1,
        "global": {"enabled": True},
        "sources": {
            "example": {
                "enabled": True,
                "allowed_operations": ["prediction"],
                "rights_status": "TEST",
                "status": "DOWNSTREAM_USE_APPROVED",
                "approved_use_scope": "prediction only",
                "model_readiness": {"training": False, "prediction": True},
            }
        },
    }))
    response = build_preflight_response(
        request, integration_path=integration, source_controls_path=controls
    )
    assert response["request_status"] == "BLOCKED_NOT_PREDICTION_READY"
    gate = response["integration_gates"]["source_gate_results"]["example"]
    assert gate["prediction_allowed"] is True
    assert gate["collection_allowed"] is False
    assert gate["eligible"] is False
    assert response["provider_requests_attempted"] == 0


def test_preflight_accepts_only_explicitly_collection_and_prediction_approved_source(tmp_path):
    request = validate_request(valid_request())
    integration = tmp_path / "integration.json"
    integration.write_text(json.dumps({
        "schema_version": 1,
        "integration_enabled": True,
        "on_demand_collection_enabled": True,
        "collection_handler_implemented": True,
        "prediction_use_authorized": True,
        "eligible_sources": ["example"],
        "reason": "test",
    }))
    controls = tmp_path / "source_controls.json"
    controls.write_text(json.dumps({
        "schema_version": 1,
        "global": {"enabled": True},
        "sources": {
            "example": {
                "enabled": True,
                "allowed_operations": ["collection", "prediction"],
                "rights_status": "TEST",
                "status": "DOWNSTREAM_USE_APPROVED",
                "approved_use_scope": "explicit collection and prediction test scope",
                "model_readiness": {"training": False, "prediction": True},
            }
        },
    }))
    response = build_preflight_response(
        request, integration_path=integration, source_controls_path=controls
    )
    assert response["request_status"] == "READY_FOR_QUALIFIED_COLLECTION"
    assert response["integration_gates"]["eligible_sources"] == ["example"]
    assert response["integration_gates"]["source_gate_results"]["example"]["eligible"] is True
    assert response["collection_started"] is False
    assert response["prediction_ready"] is False
    assert response["provider_requests_attempted"] == 0
