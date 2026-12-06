from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker, ValidationError

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "contracts" / "model-component-evidence.v1.schema.json").read_text())
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())
WEIGHTS = {
    "recent_form": 20, "goals_scored": 10, "goals_conceded": 10,
    "home_away": 10, "strength_of_schedule": 15, "player_availability": 5,
    "playing_style": 6, "defensive_structure": 7,
    "attacking_approach": 7, "tactical_compatibility": 10,
}


def envelope():
    return {
        "contract_version": "openfooty-model-component-evidence-v1",
        "weight_config_id": "openfooty-original-model-weights-v1",
        "generated_at_utc": "2026-12-05T12:00:00Z",
        "scoring_enabled": False,
        "target_fixture": {
            "canonical_fixture_id": "fixture:canonical:001",
            "canonical_home_team_id": "team:home:001",
            "canonical_away_team_id": "team:away:001",
            "competition_id": "competition:001",
            "season_id": "season:2026-27",
            "kickoff_at_utc": "2026-12-06T15:00:00Z",
        },
        "components": {
            name: {
                "weight_percent": weight, "status": "not_supplied",
                "score": None, "score_unit": None, "algorithm_version": None,
                "evidence_refs": [], "blockers": ["approved_component_evidence_not_supplied"],
            }
            for name, weight in WEIGHTS.items()
        },
        "blockers": ["weighted_scoring_not_implemented"],
    }


def test_blocked_evidence_envelope_preserves_original_weights_and_unknown_scores():
    item = envelope()
    VALIDATOR.validate(item)
    assert sum(c["weight_percent"] for c in item["components"].values()) == 100
    assert all(c["score"] is None for c in item["components"].values())
    assert item["scoring_enabled"] is False


def test_unapproved_component_cannot_carry_a_score():
    item = envelope()
    item["components"]["player_availability"]["score"] = 0
    with pytest.raises(ValidationError):
        VALIDATOR.validate(item)


def test_approved_component_requires_algorithm_unit_and_evidence_reference():
    item = envelope()
    component = item["components"]["recent_form"]
    component.update({
        "status": "approved", "score": 0.7, "score_unit": "normalized_0_1",
        "algorithm_version": "recent-form-v1",
        "evidence_refs": ["evidence:history:001"], "blockers": [],
    })
    VALIDATOR.validate(item)


def test_scoring_cannot_be_enabled_until_every_component_is_approved():
    item = envelope()
    item["scoring_enabled"] = True
    with pytest.raises(ValidationError):
        VALIDATOR.validate(item)


def test_weight_drift_is_rejected():
    item = envelope()
    item["components"]["tactical_compatibility"]["weight_percent"] = 9
    with pytest.raises(ValidationError):
        VALIDATOR.validate(item)


def test_fixture_identity_and_kickoff_are_mandatory():
    item = envelope()
    del item["target_fixture"]["canonical_fixture_id"]
    with pytest.raises(ValidationError):
        VALIDATOR.validate(item)
