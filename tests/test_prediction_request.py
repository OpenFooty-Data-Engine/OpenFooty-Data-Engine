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
