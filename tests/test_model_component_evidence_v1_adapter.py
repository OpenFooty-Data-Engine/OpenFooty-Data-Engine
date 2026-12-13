from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

from openfooty.model_component_evidence_v1 import (
    WEIGHTS,
    build_model_component_evidence_v1,
)

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads(
    (ROOT / "contracts" / "model-component-evidence.v1.schema.json").read_text()
)
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())


def feature_record():
    components = {
        name: {"status": {"complete": True, "reason": None}}
        for name in (
            "recent_form", "goals_scored", "goals_conceded",
            "home_away", "strength_of_schedule",
        )
    }
    components["player_availability"] = {
        "status": {"complete": False, "reason": "impact_not_validated"},
        "observations": {"source_id": "fpl"},
    }
    components["tactical_analysis"] = {
        name: {"status": {"complete": True, "reason": None}}
        for name in (
            "playing_style", "defensive_structure", "attacking_approach",
            "tactical_compatibility",
        )
    }
    return {
        "feature_record_sha256": "a" * 64,
        "target_fixture": {
            "fixture_id": "provider-fixture:001",
            "source_id": "provider-x",
            "home_team_id": "team:home",
            "away_team_id": "team:away",
            "competition_id": "competition:001",
            "season_id": "season:2026-27",
            "kickoff_utc": "2026-12-06T15:00:00Z",
        },
        "component_source_hashes": {
            "temporal": ["b" * 64],
            "strength_of_schedule": ["c" * 64],
            "tactical": ["d" * 64],
            "player_availability": ["e" * 64],
        },
        "components": components,
        "blockers": ["WEIGHTED_SCORING_NOT_IMPLEMENTED"],
    }


def canonical_target():
    return {
        "canonical_fixture_id": "canonical-fixture:001",
        "source_fixture_id": "provider-fixture:001",
        "source_id": "provider-x",
        "canonical_home_team_id": "team:home",
        "canonical_away_team_id": "team:away",
        "competition_id": "competition:001",
        "season_id": "season:2026-27",
        "kickoff_at_utc": "2026-12-06T15:00:00Z",
    }


def test_adapter_emits_schema_valid_blocked_contract():
    envelope = build_model_component_evidence_v1(
        feature_record(),
        canonical_target(),
        generated_at_utc="2026-12-05T12:00:00Z",
    )
    VALIDATOR.validate(envelope)
    assert envelope["scoring_enabled"] is False
    assert sum(item["weight_percent"] for item in envelope["components"].values()) == 100
    assert set(envelope["components"]) == set(WEIGHTS)
    assert all(item["score"] is None for item in envelope["components"].values())
    assert all(item["status"] != "approved" for item in envelope["components"].values())


def test_complete_feature_is_not_promoted_to_approved():
    envelope = build_model_component_evidence_v1(feature_record(), canonical_target())
    assert envelope["components"]["recent_form"]["status"] == "not_validated"
    assert envelope["components"]["playing_style"]["status"] == "not_validated"
    assert "feature_completeness_does_not_equal_production_approval" in envelope["blockers"]


def test_availability_observations_remain_observations_only():
    envelope = build_model_component_evidence_v1(feature_record(), canonical_target())
    item = envelope["components"]["player_availability"]
    assert item["status"] == "observations_only"
    assert item["score"] is None
    assert "availability_observations_do_not_validate_team_impact" in item["blockers"]


def test_missing_availability_is_not_supplied_not_zero():
    record = feature_record()
    record["components"]["player_availability"]["observations"] = None
    envelope = build_model_component_evidence_v1(record, canonical_target())
    assert envelope["components"]["player_availability"]["status"] == "not_supplied"
    assert envelope["components"]["player_availability"]["score"] is None


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("source_fixture_id", "provider-fixture:other"),
        ("source_id", "provider-y"),
        ("canonical_home_team_id", "team:other"),
        ("canonical_away_team_id", "team:other"),
        ("competition_id", "competition:other"),
        ("season_id", "season:other"),
        ("kickoff_at_utc", "2026-12-06T16:00:00Z"),
    ],
)
def test_mismatched_canonical_identity_or_kickoff_is_rejected(key, value):
    target = canonical_target()
    target[key] = value
    with pytest.raises(ValueError, match="does not match feature record"):
        build_model_component_evidence_v1(feature_record(), target)


def test_naive_kickoff_is_rejected():
    target = canonical_target()
    target["kickoff_at_utc"] = "2026-12-06T15:00:00"
    with pytest.raises(ValueError, match="timezone-aware"):
        build_model_component_evidence_v1(feature_record(), target)


def test_missing_component_is_reported_not_supplied():
    record = feature_record()
    del record["components"]["goals_scored"]
    envelope = build_model_component_evidence_v1(record, canonical_target())
    item = envelope["components"]["goals_scored"]
    assert item["status"] == "not_supplied"
    assert item["score"] is None
    assert "goals_scored_feature_not_supplied" in item["blockers"]


def test_no_source_hashes_does_not_invent_evidence_references():
    record = feature_record()
    record["feature_record_sha256"] = None
    record["component_source_hashes"] = {}
    envelope = build_model_component_evidence_v1(record, canonical_target())
    assert envelope["components"]["recent_form"]["evidence_refs"] == []
    assert "no_verified_content_hash_reference_available" in envelope["components"]["recent_form"]["blockers"]



def test_empty_availability_object_is_not_supplied():
    record = feature_record()
    record["components"]["player_availability"]["observations"] = {}
    envelope = build_model_component_evidence_v1(record, canonical_target())
    assert envelope["components"]["player_availability"]["status"] == "not_supplied"
