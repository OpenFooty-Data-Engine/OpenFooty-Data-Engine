"""Semantic validation for the OpenFooty prediction response v2 contract.

Schema validation is performed by the consumer against the versioned JSON Schema.
These checks enforce cross-field invariants that JSON Schema alone cannot express.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any


class PredictionContractV2Error(ValueError):
    """A v2 response violates a cross-field contract invariant."""


def _validate_shared_invariants(response: dict[str, Any]) -> None:
    """Version-agnostic invariants shared by every prediction response version."""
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
        schedule_evidence = fixture.get("schedule_evidence")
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
            and freshness.get("limit_hours") == 24
            and isinstance(freshness.get("age_hours"), (int, float))
            and not isinstance(freshness.get("age_hours"), bool)
            and 0 <= freshness["age_hours"] <= 24
            and isinstance(schedule_evidence, dict)
            and schedule_evidence.get("freshness_status") == "fresh"
            and bool(schedule_evidence.get("source_publisher"))
            and bool(schedule_evidence.get("source_url"))
            and bool(schedule_evidence.get("retrieved_at_utc"))
            and bool(schedule_evidence.get("payload_sha256"))
            and bool(schedule_evidence.get("retained_artifact_ref"))
            and bool(schedule_evidence.get("evidence_refs"))
            and bool(schedule_evidence.get("reviewer_id"))
            and bool(schedule_evidence.get("reviewed_at_utc"))
            and schedule_evidence.get("kickoff_evidence_status") == "exact"
            and schedule_evidence.get("kickoff_at_utc") == kickoff.get("kickoff_at_utc")
            and schedule_evidence.get("limit_hours") == 24
            and isinstance(schedule_evidence.get("age_hours"), (int, float))
            and not isinstance(schedule_evidence.get("age_hours"), bool)
            and 0 <= schedule_evidence["age_hours"] <= schedule_evidence["limit_hours"]
        )
        if not required:
            raise PredictionContractV2Error("selection_ready contradicts fixture evidence fields")
    home_away = response.get("home_away_evidence")
    if home_away is not None:
        try:
            if home_away.get("feature_version") == "home-away-performance-evidence-v2":
                from .home_away_evidence_v2 import validate_home_away_performance_evidence_v2

                validate_home_away_performance_evidence_v2(home_away)
            else:
                from .home_away_evidence import validate_home_away_performance_evidence

                validate_home_away_performance_evidence(home_away)
        except ValueError as error:
            raise PredictionContractV2Error(f"home/away evidence is invalid: {error}") from error
        if not isinstance(fixture, dict):
            raise PredictionContractV2Error("home/away evidence requires a fixture envelope")
        identity = fixture.get("canonical_identity") or {}
        target = home_away["target_fixture"]
        if (
            target["canonical_fixture_id"] != identity.get("fixture_id")
            or target["canonical_home_team_id"] != identity.get("home_team_id")
            or target["canonical_away_team_id"] != identity.get("away_team_id")
            or target["competition_id"] != fixture.get("competition_id")
            or target["season_id"] != fixture.get("season_id")
            or target["kickoff_at_utc"] != (fixture.get("kickoff") or {}).get("kickoff_at_utc")
        ):
            raise PredictionContractV2Error("home/away evidence does not match v2 fixture identity")
    profiles = response.get("team_profiles")
    if not isinstance(profiles, dict):
        raise PredictionContractV2Error("team_profiles must be an object")
    for side in ("home", "away"):
        profile = profiles.get(side)
        if profile is None:
            continue
        if not isinstance(profile, dict):
            raise PredictionContractV2Error(f"{side} team profile must be an object or null")
        matches = profile.get("recent_matches")
        count = profile.get(
            "history_match_count"
        )
        complete = profile.get("history_complete")
        if (
            profile.get("profile_version") != "openfooty-canonical-team-history-profile-v1"
            or not isinstance(matches, list)
            or len(matches) > 10
            or isinstance(count, bool)
            or not isinstance(count, int)
            or count != len(matches)
            or complete is not (count == 10)
        ):
            raise PredictionContractV2Error(f"{side} team history count/completeness metadata is inconsistent")
        fixture_ids = [item.get("source_fixture_id") for item in matches if isinstance(item, dict)]
        if len(fixture_ids) != len(matches) or len(set(fixture_ids)) != len(fixture_ids):
            raise PredictionContractV2Error(f"{side} team history contains malformed or duplicate fixture identities")
        try:
            kickoffs = [
                datetime.fromisoformat(item["kickoff_at_utc"].replace("Z", "+00:00"))
                for item in matches
            ]
        except (KeyError, TypeError, ValueError):
            raise PredictionContractV2Error(f"{side} team history contains an invalid kickoff timestamp") from None
        if any(value.tzinfo is None or value.utcoffset() is None for value in kickoffs):
            raise PredictionContractV2Error(f"{side} team history kickoffs must be timezone-aware")
        if any(left >= right for left, right in zip(kickoffs, kickoffs[1:])):
            raise PredictionContractV2Error(f"{side} team history must be strictly oldest-to-newest")

    if response.get(
        "response_status"
    ) != "DATA_AVAILABLE":
        if fixture is not None or selection_ready or action_ready:
            raise PredictionContractV2Error("non-available response cannot expose a ready fixture")


def validate_prediction_response_v2(response: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(response, dict):
        raise PredictionContractV2Error("response must be an object")
    if response.get("contract_version") != "openfooty-prediction-data-v2":
        raise PredictionContractV2Error("unsupported prediction response contract version")
    _validate_shared_invariants(response)
    return {"valid": True, "contract_version": "openfooty-prediction-data-v2"}
