"""Serialize existing unified feature evidence into the v1 app contract.

This adapter reports evidence completeness only. It never calculates scores or
promotes a complete feature to production approval.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Mapping

CONTRACT_VERSION = "openfooty-model-component-evidence-v1"
WEIGHT_CONFIG_ID = "openfooty-original-model-weights-v1"

WEIGHTS = {
    "recent_form": 20,
    "goals_scored": 10,
    "goals_conceded": 10,
    "home_away": 10,
    "strength_of_schedule": 15,
    "player_availability": 5,
    "playing_style": 6,
    "defensive_structure": 7,
    "attacking_approach": 7,
    "tactical_compatibility": 10,
}

SOURCE_GROUPS = {
    "recent_form": "temporal",
    "goals_scored": "temporal",
    "goals_conceded": "temporal",
    "home_away": "temporal",
    "strength_of_schedule": "strength_of_schedule",
    "player_availability": "player_availability",
    "playing_style": "tactical",
    "defensive_structure": "tactical",
    "attacking_approach": "tactical",
    "tactical_compatibility": "tactical",
}


def _utc_z(value: str, field: str) -> str:
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _component_status(feature_component: Mapping[str, Any]) -> str:
    status = feature_component.get("status") or {}
    if status.get("complete") is True:
        # Completeness is not equivalent to production validation or approval.
        return "not_validated"
    return "incomplete"


def _evidence_refs(
    feature_record: Mapping[str, Any], component_name: str
) -> list[str]:
    refs: set[str] = set()
    record_hash = feature_record.get("feature_record_sha256")
    if isinstance(record_hash, str) and re.fullmatch(r"[0-9a-f]{64}", record_hash):
        refs.add(f"sha256:{record_hash}")
    source_group = SOURCE_GROUPS[component_name]
    source_hashes = (feature_record.get("component_source_hashes") or {}).get(source_group) or []
    for digest in source_hashes:
        if isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest):
            refs.add(f"sha256:{digest}")
    return sorted(refs)


def _status_and_blockers(
    feature_record: Mapping[str, Any],
    component_name: str,
    feature_component: Mapping[str, Any],
) -> tuple[str, list[str]]:
    if component_name == "player_availability":
        observations = feature_component.get("observations")
        if observations is None:
            return "not_supplied", ["availability_observations_not_supplied"]
        if feature_component.get("status", {}).get("complete") is not True:
            return "observations_only", [
                "availability_observations_do_not_validate_team_impact"
            ]
    status = _component_status(feature_component)
    blockers: list[str] = []
    if status == "incomplete":
        reason = (feature_component.get("status") or {}).get("reason")
        blockers.append(str(reason or f"{component_name}_evidence_incomplete"))
    else:
        blockers.append("feature_completeness_is_not_production_approval")
    if not _evidence_refs(feature_record, component_name):
        blockers.append("no_verified_content_hash_reference_available")
    return status, blockers


def build_model_component_evidence_v1(
    feature_record: Mapping[str, Any],
    canonical_target: Mapping[str, Any],
    *,
    generated_at_utc: str | None = None,
) -> dict[str, Any]:
    """Build a fail-closed envelope from an existing feature record.

    canonical_target must be an independently reviewed identity mapping. Every
    identity and kickoff field must exactly match the source feature record;
    this function does not resolve or infer canonical identities.
    """
    source_target = feature_record.get("target_fixture")
    if not isinstance(source_target, Mapping):
        raise ValueError("feature record is missing target_fixture")
    required = (
        "canonical_fixture_id",
        "canonical_home_team_id",
        "canonical_away_team_id",
        "competition_id",
        "season_id",
        "kickoff_at_utc",
    )
    if any(not str(canonical_target.get(key) or "").strip() for key in required):
        raise ValueError("canonical_target is missing a required identity field")

    expected = {
        "canonical_fixture_id": source_target.get("fixture_id"),
        "canonical_home_team_id": source_target.get("home_team_id"),
        "canonical_away_team_id": source_target.get("away_team_id"),
        "competition_id": source_target.get("competition_id"),
        "season_id": source_target.get("season_id"),
        "kickoff_at_utc": source_target.get("kickoff_utc"),
    }
    for key in required:
        actual_value = canonical_target.get(key)
        expected_value = expected[key]
        if key == "kickoff_at_utc":
            if _utc_z(str(actual_value), key) != _utc_z(str(expected_value), "feature kickoff"):
                raise ValueError("canonical target kickoff does not match feature record")
        elif str(actual_value) != str(expected_value):
            raise ValueError(f"canonical target {key} does not match feature record")

    feature_components = feature_record.get("components")
    if not isinstance(feature_components, Mapping):
        raise ValueError("feature record is missing components")

    tactical = feature_components.get("tactical_analysis")
    tactical = tactical if isinstance(tactical, Mapping) else {}
    mapped_features = {
        "recent_form": feature_components.get("recent_form"),
        "goals_scored": feature_components.get("goals_scored"),
        "goals_conceded": feature_components.get("goals_conceded"),
        "home_away": feature_components.get("home_away"),
        "strength_of_schedule": feature_components.get("strength_of_schedule"),
        "player_availability": feature_components.get("player_availability"),
        "playing_style": tactical.get("playing_style"),
        "defensive_structure": tactical.get("defensive_structure"),
        "attacking_approach": tactical.get("attacking_approach"),
        "tactical_compatibility": tactical.get("tactical_compatibility"),
    }

    components: dict[str, Any] = {}
    for name, weight in WEIGHTS.items():
        feature_component = mapped_features[name]
        if not isinstance(feature_component, Mapping):
            status = "not_supplied"
            blockers = [f"{name}_feature_not_supplied"]
        else:
            status, blockers = _status_and_blockers(
                feature_record, name, feature_component
            )
        components[name] = {
            "weight_percent": weight,
            "status": status,
            "score": None,
            "score_unit": None,
            "algorithm_version": None,
            "evidence_refs": _evidence_refs(feature_record, name),
            "blockers": blockers,
        }

    blockers = sorted({
        "weighted_scoring_not_implemented",
        "prediction_and_training_use_disabled",
        "feature_completeness_does_not_equal_production_approval",
        *[str(item) for item in (feature_record.get("blockers") or [])],
    })
    generated = _utc_z(
        generated_at_utc or datetime.now(timezone.utc).isoformat(),
        "generated_at_utc",
    )
    return {
        "contract_version": CONTRACT_VERSION,
        "weight_config_id": WEIGHT_CONFIG_ID,
        "generated_at_utc": generated,
        "scoring_enabled": False,
        "target_fixture": {key: canonical_target[key] for key in required},
        "components": components,
        "blockers": blockers,
    }
