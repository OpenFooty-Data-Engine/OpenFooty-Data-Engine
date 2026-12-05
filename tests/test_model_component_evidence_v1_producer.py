from __future__ import annotations

import json

import pytest
from jsonschema import Draft202012Validator, FormatChecker

from openfooty.model_component_evidence_producer_v1 import build_from_files

ROOT = __import__("pathlib").Path(__file__).resolve().parents[1]
SCHEMA = json.loads(
    (ROOT / "contracts" / "model-component-evidence.v1.schema.json").read_text()
)
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())


def response():
    return {
        "response_status": "DATA_AVAILABLE",
        "fixture": {
            "canonical_identity": {
                "fixture_id": "canonical-fixture-001",
                "home_team_id": "canonical-home",
                "away_team_id": "canonical-away",
            },
            "source_identity": {
                "source_fixture_id": "provider-fixture-001",
                "source_id": "provider-x",
            },
            "competition_id": "competition-001",
            "season_id": "season-2026-27",
            "kickoff": {"kickoff_at_utc": "2026-12-06T15:00:00Z"},
        },
    }


def test_producer_emits_schema_valid_not_supplied_artifact(tmp_path):
    response_path = tmp_path / "response.json"
    output_path = tmp_path / "component-evidence.json"
    response_path.write_text(json.dumps(response()), encoding="utf-8")

    envelope = build_from_files(response_path, output_path)

    VALIDATOR.validate(envelope)
    assert output_path.is_file()
    assert envelope["scoring_enabled"] is False
    assert all(
        item["status"] == "not_supplied" and item["score"] is None
        for item in envelope["components"].values()
    )


def test_producer_binds_source_native_feature_to_canonical_response(tmp_path):
    response_path = tmp_path / "response.json"
    feature_path = tmp_path / "feature.json"
    output_path = tmp_path / "component-evidence.json"
    response_path.write_text(json.dumps(response()), encoding="utf-8")
    feature_path.write_text(json.dumps({
        "target_fixture": {
            "fixture_id": "provider-fixture-001",
            "source_id": "provider-x",
            "home_team_id": "canonical-home",
            "away_team_id": "canonical-away",
            "competition_id": "competition-001",
            "season_id": "season-2026-27",
            "kickoff_utc": "2026-12-06T15:00:00Z",
        },
        "components": {},
        "blockers": [],
    }), encoding="utf-8")

    envelope = build_from_files(response_path, output_path, feature_path)

    VALIDATOR.validate(envelope)
    assert envelope["target_fixture"]["canonical_fixture_id"] == "canonical-fixture-001"
    assert envelope["components"]["recent_form"]["status"] == "not_supplied"


def test_producer_rejects_source_fixture_mismatch(tmp_path):
    response_path = tmp_path / "response.json"
    feature_path = tmp_path / "feature.json"
    output_path = tmp_path / "component-evidence.json"
    response_path.write_text(json.dumps(response()), encoding="utf-8")
    feature_path.write_text(json.dumps({
        "target_fixture": {
            "fixture_id": "different-provider-fixture",
            "source_id": "provider-x",
            "home_team_id": "canonical-home",
            "away_team_id": "canonical-away",
            "competition_id": "competition-001",
            "season_id": "season-2026-27",
            "kickoff_utc": "2026-12-06T15:00:00Z",
        },
        "components": {},
        "blockers": [],
    }), encoding="utf-8")

    with pytest.raises(ValueError, match="source_fixture_id does not match"):
        build_from_files(response_path, output_path, feature_path)


def test_producer_rejects_unavailable_v2_response(tmp_path):
    response_path = tmp_path / "response.json"
    output_path = tmp_path / "component-evidence.json"
    invalid = response()
    invalid["response_status"] = "BLOCKED"
    response_path.write_text(json.dumps(invalid), encoding="utf-8")
    with pytest.raises(ValueError, match="DATA_AVAILABLE"):
        build_from_files(response_path, output_path)
