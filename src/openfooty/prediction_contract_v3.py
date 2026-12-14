"""Semantic validation for the OpenFooty prediction response v3 contract.

Schema validation is performed by the consumer against the versioned JSON
Schema. These checks enforce the v3 cross-field invariants that JSON Schema
alone cannot express, on top of the version-agnostic v2 invariants.
"""
from __future__ import annotations

from typing import Any

from openfooty.prediction_contract_v2 import (
    PredictionContractV2Error,
    _validate_shared_invariants,
)

CONTRACT_VERSION = "openfooty-prediction-data-v3"
AVAILABILITY_STATUSES = {
    "confirmed_available",
    "confirmed_unavailable",
    "doubtful",
    "unknown",
}
TACTICS_BASES = {"measured", "provisional", "rule_scored", "unavailable"}


class PredictionContractV3Error(ValueError):
    """A v3 response violates a cross-field contract invariant."""


def _status(count: int, minimum: int, full: int) -> str:
    if count >= full:
        return "full"
    if count >= minimum:
        return "limited"
    return "insufficient"


def _check_coverage(
    block: dict[str, Any], *, count: int, label: str
) -> None:
    if not isinstance(block, dict):
        raise PredictionContractV3Error(f"{label} evidence coverage must be an object")
    if block.get("count") != count:
        raise PredictionContractV3Error(f"{label} coverage count does not match its matches")
    minimum = block.get("minimum")
    full = block.get("full")
    if (
        isinstance(minimum, bool)
        or isinstance(full, bool)
        or not isinstance(minimum, int)
        or not isinstance(full, int)
        or not 0 <= minimum <= full
    ):
        raise PredictionContractV3Error(f"{label} coverage thresholds are invalid")
    if block.get("status") != _status(count, minimum, full):
        raise PredictionContractV3Error(f"{label} coverage status contradicts its count")


def _validate_profile(side: str, profile: dict[str, Any]) -> None:
    matches = profile.get("recent_matches")
    if not isinstance(matches, list):
        raise PredictionContractV3Error(f"{side} recent_matches must be a list")
    coverage = profile.get("evidence_coverage")
    if not isinstance(coverage, dict):
        raise PredictionContractV3Error(f"{side} evidence_coverage must be an object")
    _check_coverage(coverage.get("recent_matches"), count=len(matches), label=f"{side}.recent_matches")
    venue_count = sum(1 for item in matches if item.get("venue") == side)
    _check_coverage(coverage.get("venue_matches"), count=venue_count, label=f"{side}.venue_matches")
    rated_count = sum(
        1 for item in matches if item.get("opponent_strength_status") == "rated"
    )
    _check_coverage(coverage.get("rated_opponents"), count=rated_count, label=f"{side}.rated_opponents")

    availability = profile.get("availability")
    if not isinstance(availability, dict):
        raise PredictionContractV3Error(f"{side} availability must be a typed object")
    if availability.get("status") not in AVAILABILITY_STATUSES:
        raise PredictionContractV3Error(f"{side} availability status is not recognised")
    players = availability.get("players")
    if not isinstance(players, list):
        raise PredictionContractV3Error(f"{side} availability players must be a list")
    if availability.get("status") == "unknown" and players:
        raise PredictionContractV3Error(f"{side} unknown availability cannot carry confirmed players")

    tactics = profile.get("tactics")
    if not isinstance(tactics, dict):
        raise PredictionContractV3Error(f"{side} tactics must be an object")
    basis = tactics.get("assessment_basis")
    if basis not in TACTICS_BASES:
        raise PredictionContractV3Error(f"{side} tactics assessment basis is not recognised")
    sub_scores = (
        "playing_style",
        "defensive_structure",
        "attacking_approach",
        "tactical_compatibility",
    )
    if basis == "unavailable" and any(tactics.get(name) is not None for name in sub_scores):
        raise PredictionContractV3Error(f"{side} unavailable tactics cannot carry sub-scores")
    if basis == "rule_scored":
        if tactics.get("matches_reviewed", 0) < 3:
            raise PredictionContractV3Error(
                f"{side} rule-scored tactics require at least three reviewed matches"
            )
        if not tactics.get("rules_version"):
            raise PredictionContractV3Error(
                f"{side} rule-scored tactics require a rules version"
            )
        for name in sub_scores:
            value = tactics.get(name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise PredictionContractV3Error(
                    f"{side} rule-scored tactics require numeric {name}"
                )

    for item in matches:
        status = item.get("opponent_strength_status")
        value = item.get("opponent_strength")
        rated = isinstance(value, (int, float)) and not isinstance(value, bool)
        if status == "rated" and not rated:
            raise PredictionContractV3Error(f"{side} rated opponent strength must be numeric")
        if status != "rated" and value is not None:
            raise PredictionContractV3Error(f"{side} unrated opponent strength must be null")
        if status not in {"rated", "unrated"}:
            raise PredictionContractV3Error(f"{side} opponent strength status is not recognised")
        if value is None and not item.get("opponent_strength_unavailable_reason"):
            raise PredictionContractV3Error(
                f"{side} null opponent strength requires an unavailable reason"
            )
        if status == "rated" and item.get("opponent_strength_basis") not in {"points_rate_x100", "ppg38_x100"}:
            raise PredictionContractV3Error(f"{side} rated opponent strength basis is invalid")
        if status == "unrated" and item.get("opponent_strength_basis") != "unavailable":
            raise PredictionContractV3Error(f"{side} unrated opponent strength basis is invalid")


def validate_prediction_response_v3(response: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(response, dict):
        raise PredictionContractV3Error("response must be an object")
    if response.get("contract_version") != CONTRACT_VERSION:
        raise PredictionContractV3Error("unsupported prediction response contract version")
    policy_version = response.get("policy_version")
    if not isinstance(policy_version, str) or not policy_version.strip():
        raise PredictionContractV3Error("v3 response requires a policy_version")
    try:
        _validate_shared_invariants(response)
    except PredictionContractV2Error as error:
        raise PredictionContractV3Error(str(error)) from error
    profiles = response.get("team_profiles")
    if not isinstance(profiles, dict):
        raise PredictionContractV3Error("team_profiles must be an object")
    for side in ("home", "away"):
        profile = profiles.get(side)
        if profile is not None:
            _validate_profile(side, profile)
    return {"valid": True, "contract_version": CONTRACT_VERSION}
