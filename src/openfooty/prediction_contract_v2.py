"""Semantic validation for the OpenFooty prediction response v2 contract.

Schema validation is performed by the consumer against the versioned JSON Schema.
These checks enforce cross-field invariants that JSON Schema alone cannot express.
"""
from __future__ import annotations

from typing import Any


class PredictionContractV2Error(ValueError):
    """A v2 response violates a cross-field contract invariant."""


def validate_prediction_response_v2(response: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(response, dict):
        raise PredictionContractV2Error("response must be an object")
    if response.get("contract_version") != "openfooty-prediction-data-v2":
        raise PredictionContractV2Error("unsupported prediction response contract version")
    fixture = response.get("fixture")
    selection = response.get("fixture_readiness")
    model = response.get("model_readiness")
    if not isinstance(selection, dict) or not isinstance(model, dict):
        raise PredictionContractV2Error("fixture_readiness and model_readiness must be objects")
    selection_ready = selection.get("selection_ready") is True
    action_ready = response.get("prediction_action_ready") is True
    if action_ready and not selection_ready:
        raise PredictionContractV2Error("prediction action cannot be ready when fixture selection is blocked")
    if action_ready and model.get("status") != "approved":
        raise PredictionContractV2Error("prediction action requires approved model evidence")
    if action_ready and not model.get("approved_evidence_ref"):
        raise PredictionContractV2Error("prediction action requires an approved model evidence reference")
    if selection_ready:
        if not isinstance(fixture, dict):
            raise PredictionContractV2Error("selection-ready response requires a fixture")
        identity = fixture.get("canonical_identity") or {}
        lifecycle = fixture.get("lifecycle") or {}
        kickoff = fixture.get("kickoff") or {}
        provenance = fixture.get("provenance") or {}
        freshness = fixture.get("freshness") or {}
        required = (
            identity.get("status") == "evidence_reviewed"
            and bool(identity.get("fixture_id"))
            and bool(identity.get("home_team_id"))
            and bool(identity.get("away_team_id"))
            and lifecycle.get("confirmation_status") == "confirmed"
            and lifecycle.get("confirmed_status") == "scheduled"
            and kickoff.get("evidence_status") == "exact"
            and bool(kickoff.get("kickoff_at_utc"))
            and bool(provenance.get("source_url"))
            and bool(provenance.get("retrieved_at_utc"))
            and bool(provenance.get("parser_version"))
            and freshness.get("status") == "fresh"
            and isinstance(freshness.get("limit_hours"), (int, float))
            and freshness.get("limit_hours", 0) > 0
        )
        if not required:
            raise PredictionContractV2Error("selection_ready contradicts fixture evidence fields")
    if response.get("response_status") != "DATA_AVAILABLE":
        if fixture is not None or selection_ready or action_ready:
            raise PredictionContractV2Error("non-available response cannot expose a ready fixture")
    return {"valid": True, "contract_version": "openfooty-prediction-data-v2"}
