import json
from datetime import datetime, timezone

import pytest

from openfooty.prediction_request import PredictionRequestError, build_preflight_response, validate_request


def valid_request():
    return {
        "request_id": "prediction-req-0001",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team": "Arsenal",
        "away_team": "Chelsea",
        "kickoff_date": "2026-12-01",
    }


def _integration(path, *, sources, authorized=True, enabled=True, collection=False, handler=False):
    path.write_text(json.dumps({
        "schema_version": 1,
        "integration_enabled": enabled,
        "on_demand_collection_enabled": collection,
        "collection_handler_implemented": handler,
        "prediction_use_authorized": authorized,
        "eligible_sources": sources,
        "reason": "test integration scope",
    }), encoding="utf-8")


def _controls(path, *, status="DOWNSTREAM_USE_APPROVED", enabled=True, training=True, prediction=True):
    path.write_text(json.dumps({
        "schema_version": 1,
        "global": {"enabled": True},
        "sources": {
            "example": {
                "enabled": enabled,
                "rights_status": "TEST_SCOPE",
                "status": status,
                "approved_use_scope": "Test source scope.",
                "model_readiness": {"training": training, "prediction": prediction},
                "canonical_ingestion_authorized": False,
                "redistribution_authorized": False,
            }
        },
    }), encoding="utf-8")


def test_valid_current_season_request_is_blocked_without_approved_fixture_source():
    request = validate_request(valid_request())
    response = build_preflight_response(request, now=datetime(2026, 11, 24, tzinfo=timezone.utc))
    assert response["request_status"] == "BLOCKED_NOT_PREDICTION_READY"
    assert response["collection_started"] is False
    assert response["data_returned"] is False
    assert response["prediction_ready"] is False
    assert response["provider_requests_attempted"] == 0
    assert response["integration_gates"]["eligible_sources"] == []


@pytest.mark.parametrize("changes", [
    {"competition_id": "unknown-league"},
    {"season_id": "eng-pl:2025-26"},
    {"kickoff_date": "01-12-2026"},
    {"home_team": "Chelsea"},
    {"request_id": "bad"},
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
    integration = tmp_path / "integration.json"
    _integration(integration, sources=["example"], authorized=False, enabled=True, collection=True, handler=True)
    controls = tmp_path / "source_controls.json"
    _controls(controls, status="COLLECTION_APPROVED", training=False, prediction=False)
    response = build_preflight_response(request, integration_path=integration, source_controls_path=controls)
    assert response["request_status"] == "BLOCKED_NOT_PREDICTION_READY"
    assert response["provider_requests_attempted"] == 0


def test_preflight_allows_only_downstream_approved_source_with_prediction_readiness(tmp_path):
    request = validate_request(valid_request())
    integration = tmp_path / "integration.json"
    _integration(integration, sources=["example"], authorized=True, enabled=True, collection=False, handler=False)
    controls = tmp_path / "source_controls.json"
    _controls(controls, status="DOWNSTREAM_USE_APPROVED", enabled=False, prediction=True)
    response = build_preflight_response(request, integration_path=integration, source_controls_path=controls)
    assert response["request_status"] == "READY_FOR_STORED_DATA_PREDICTION"
    assert response["integration_gates"]["eligible_sources"] == ["example"]
    assert response["integration_gates"]["source_gate_results"]["example"] == {
        "status": "DOWNSTREAM_USE_APPROVED",
        "collection_allowed": False,
        "prediction_allowed": True,
        "eligible": True,
    }
    assert response["collection_started"] is False
    assert response["prediction_ready"] is False
    assert response["provider_requests_attempted"] == 0


def test_quarantine_source_is_blocked_even_if_readiness_flags_are_true(tmp_path):
    request = validate_request(valid_request())
    integration = tmp_path / "integration.json"
    _integration(integration, sources=["example"])
    controls = tmp_path / "source_controls.json"
    _controls(controls, status="QUARANTINE_ONLY", training=True, prediction=True)
    response = build_preflight_response(request, integration_path=integration, source_controls_path=controls)
    assert response["request_status"] == "BLOCKED_NOT_PREDICTION_READY"
    gate = response["integration_gates"]["source_gate_results"]["example"]
    assert gate["prediction_allowed"] is False
    assert gate["eligible"] is False


def test_downstream_source_is_blocked_when_prediction_readiness_is_false(tmp_path):
    request = validate_request(valid_request())
    integration = tmp_path / "integration.json"
    _integration(integration, sources=["example"])
    controls = tmp_path / "source_controls.json"
    _controls(controls, status="DOWNSTREAM_USE_APPROVED", training=True, prediction=False)
    response = build_preflight_response(request, integration_path=integration, source_controls_path=controls)
    assert response["request_status"] == "BLOCKED_NOT_PREDICTION_READY"
    assert response["integration_gates"]["eligible_sources"] == []


def test_technical_test_source_is_not_prediction_eligible(tmp_path):
    request = validate_request(valid_request())
    integration = tmp_path / "integration.json"
    _integration(integration, sources=["example"])
    controls = tmp_path / "source_controls.json"
    _controls(controls, status="TECHNICAL_TEST_ONLY", training=True, prediction=True)
    response = build_preflight_response(request, integration_path=integration, source_controls_path=controls)
    assert response["request_status"] == "BLOCKED_NOT_PREDICTION_READY"
    assert response["integration_gates"]["eligible_sources"] == []


def test_stored_data_prediction_does_not_require_on_demand_collection(tmp_path):
    request = validate_request(valid_request())
    integration = tmp_path / "integration.json"
    _integration(integration, sources=["example"], authorized=True, enabled=True, collection=False, handler=False)
    controls = tmp_path / "source_controls.json"
    _controls(controls, status="DOWNSTREAM_USE_APPROVED", enabled=False, prediction=True)
    response = build_preflight_response(request, integration_path=integration, source_controls_path=controls)
    assert response["request_status"] == "READY_FOR_STORED_DATA_PREDICTION"
    assert response["integration_gates"]["source_gate_results"]["example"]["collection_allowed"] is False
    assert response["integration_gates"]["source_gate_results"]["example"]["prediction_allowed"] is True
    assert response["provider_requests_attempted"] == 0
    assert response["collection_started"] is False
