import json
from datetime import datetime, timezone

import pytest

from openfooty.prediction_request import (
    PredictionRequestError,
    build_preflight_response,
    main,
    validate_request,
)


PERMISSION_KEYS = (
    "discovery", "technical_evaluation", "quarantine_retention",
    "collection_retention", "canonical_ingestion", "analytics",
    "training", "evaluation", "prediction", "redistribution",
    "commercial_use",
)


def permissions(**overrides):
    result = {key: False for key in PERMISSION_KEYS}
    result.update(overrides)
    return result


def valid_request():
    return {
        "request_id": "prediction-req-0001",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team": "Arsenal",
        "away_team": "Chelsea",
        "kickoff_date": "2026-12-01",
    }


def write_controls(tmp_path, source, *, enabled=True):
    path = tmp_path / "source_controls.json"
    path.write_text(json.dumps({
        "schema_version": 2,
        "global": {"enabled": enabled},
        "sources": {"example": source},
    }), encoding="utf-8")
    return path


def source(*, status="DOWNSTREAM_USE_APPROVED", enabled=True,
           activity_permissions=None, readiness=None, public_access_evidence=None):
    return {
        "enabled": enabled,
        "rights_status": "SOURCE_TERMS_RECORDED_AS_CONTEXT",
        "status": status,
        "approved_use_scope": "Public accessibility grants blanket private internal use.",
        "activity_permissions": activity_permissions or permissions(
            discovery=True, collection_retention=True, canonical_ingestion=True,
            analytics=True, training=True, evaluation=True, prediction=True
        ),
        "model_readiness": readiness or {"training": True, "prediction": True},
        "source_register": {"public_access_evidence": public_access_evidence or []},
    }


def integration_file(tmp_path, *, enabled=True, collection=True, handler=True,
                     authorized=True, sources=None):
    path = tmp_path / "integration.json"
    path.write_text(json.dumps({
        "schema_version": 1,
        "integration_enabled": enabled,
        "on_demand_collection_enabled": collection,
        "collection_handler_implemented": handler,
        "prediction_use_authorized": authorized,
        "eligible_sources": sources or ["example"],
        "reason": "test",
    }), encoding="utf-8")
    return path


def test_valid_current_season_request_is_blocked_while_integration_is_unimplemented():
    request = validate_request(valid_request())
    response = build_preflight_response(
        request, now=datetime(2026, 11, 23, tzinfo=timezone.utc)
    )
    assert response["request_status"] == "BLOCKED_NOT_PREDICTION_READY"
    assert response["collection_started"] is False
    assert response["data_returned"] is False
    assert response["prediction_ready"] is False
    assert response["provider_requests_attempted"] == 0
    assert response["integration_gates"]["eligible_sources"] == ["openligadb", "openfootball"]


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
    integration = integration_file(
        tmp_path, enabled=True, collection=True, handler=True, authorized=False
    )
    response = build_preflight_response(request, integration_path=integration)
    assert response["request_status"] == "BLOCKED_NOT_PREDICTION_READY"
    assert response["provider_requests_attempted"] == 0


def test_preflight_allows_only_explicitly_approved_private_prediction_source(tmp_path):
    request = validate_request(valid_request())
    integration = integration_file(tmp_path, sources=["example"])
    controls = write_controls(tmp_path, source())
    response = build_preflight_response(
        request, integration_path=integration, source_controls_path=controls
    )
    assert response["request_status"] == "READY_FOR_STORED_DATA_PREDICTION"
    assert response["integration_gates"]["eligible_sources"] == ["example"]
    assert response["integration_gates"]["source_gate_results"]["example"] == {
        "status": "DOWNSTREAM_USE_APPROVED",
        "collection_allowed": True,
        "prediction_allowed": True,
        "eligible": True,
    }
    assert response["provider_requests_attempted"] == 0
    assert response["prediction_ready"] is False


def test_public_accessibility_grants_private_prediction_even_when_flags_are_false(tmp_path):
    request = validate_request(valid_request())
    integration = integration_file(tmp_path, sources=["example"])
    controls = write_controls(
        tmp_path,
        source(
            activity_permissions=permissions(discovery=True, technical_evaluation=True),
            readiness={"training": False, "prediction": False},
            public_access_evidence=["https://public.example/fixtures"],
        ),
    )
    response = build_preflight_response(
        request, integration_path=integration, source_controls_path=controls
    )
    assert response["request_status"] == "READY_FOR_STORED_DATA_PREDICTION"
    assert response["integration_gates"]["eligible_sources"] == ["example"]
    gate = response["integration_gates"]["source_gate_results"]["example"]
    assert gate["prediction_allowed"] is True
    assert gate["eligible"] is True
    assert response["provider_requests_attempted"] == 0


def test_public_access_overrides_held_status_and_network_switch_for_stored_prediction(tmp_path):
    request = validate_request(valid_request())
    integration = integration_file(tmp_path, sources=["example"])
    controls = write_controls(
        tmp_path,
        source(
            status="HELD",
            enabled=False,
            activity_permissions=permissions(),
            readiness={"training": False, "prediction": False},
            public_access_evidence=["https://public.example/retained-data"],
        ),
        enabled=False,
    )
    response = build_preflight_response(
        request, integration_path=integration, source_controls_path=controls
    )
    assert response["request_status"] == "READY_FOR_STORED_DATA_PREDICTION"
    gate = response["integration_gates"]["source_gate_results"]["example"]
    assert gate["status"] == "HELD"
    assert gate["collection_allowed"] is False
    assert gate["prediction_allowed"] is True
    assert response["provider_requests_attempted"] == 0
    assert response["collection_started"] is False


def test_model_readiness_is_informational_when_private_prediction_permission_exists(tmp_path):
    request = validate_request(valid_request())
    integration = integration_file(tmp_path, sources=["example"])
    controls = write_controls(
        tmp_path,
        source(readiness={"training": True, "prediction": False}),
    )
    response = build_preflight_response(
        request, integration_path=integration, source_controls_path=controls
    )
    assert response["request_status"] == "READY_FOR_STORED_DATA_PREDICTION"
    assert response["integration_gates"]["eligible_sources"] == ["example"]
    assert response["integration_gates"]["source_gate_results"]["example"]["prediction_allowed"] is True


def test_held_source_cannot_become_eligible_even_if_permission_flags_are_true(tmp_path):
    request = validate_request(valid_request())
    integration = integration_file(tmp_path, sources=["example"])
    controls = write_controls(
        tmp_path,
        source(status="HELD", readiness={"training": True, "prediction": True}),
    )
    response = build_preflight_response(
        request, integration_path=integration, source_controls_path=controls
    )
    assert response["request_status"] == "BLOCKED_NOT_PREDICTION_READY"
    assert response["integration_gates"]["eligible_sources"] == []


def test_stored_data_prediction_does_not_require_on_demand_collection_or_network_switch(tmp_path):
    request = validate_request(valid_request())
    integration = integration_file(
        tmp_path, enabled=True, collection=False, handler=False,
        authorized=True, sources=["example"]
    )
    controls = write_controls(tmp_path, source(enabled=False), enabled=False)
    response = build_preflight_response(
        request, integration_path=integration, source_controls_path=controls
    )
    assert response["request_status"] == "READY_FOR_STORED_DATA_PREDICTION"
    assert response["integration_gates"]["source_gate_results"]["example"] == {
        "status": "DOWNSTREAM_USE_APPROVED",
        "collection_allowed": False,
        "prediction_allowed": True,
        "eligible": True,
    }
    assert response["provider_requests_attempted"] == 0
    assert response["collection_started"] is False



def test_cli_exports_validated_request_for_downstream_stored_lookup(tmp_path, monkeypatch):
    import sys

    request_path = tmp_path / "request.json"
    response_path = tmp_path / "preflight.json"
    monkeypatch.setenv("OPENFOOTY_REQUEST_JSON", json.dumps(valid_request()))
    monkeypatch.delenv("GITHUB_EVENT_PATH", raising=False)
    monkeypatch.setattr(
        sys, "argv",
        ["prediction_request", "--output", str(response_path),
         "--request-output", str(request_path)],
    )
    assert main() == 0
    assert json.loads(request_path.read_text(encoding="utf-8")) == valid_request()
    assert json.loads(response_path.read_text(encoding="utf-8"))["request_status"] == "BLOCKED_NOT_PREDICTION_READY"
