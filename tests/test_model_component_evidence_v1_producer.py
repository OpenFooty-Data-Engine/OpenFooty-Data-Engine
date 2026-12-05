from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

from openfooty.model_component_evidence_producer_v1 import build_from_files
from tests.test_prediction_response_v2 import build as build_v2_response

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads(
    (ROOT / "contracts" / "model-component-evidence.v1.schema.json").read_text()
)
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())


def _write_response(tmp_path, monkeypatch):
    value = build_v2_response(tmp_path, monkeypatch)
    path = tmp_path / "response.json"
    path.write_text(json.dumps(value), encoding="utf-8")
    return value, path


def _feature_record(response):
    fixture = response["fixture"]
    return {
        "target_fixture": {
            "fixture_id": fixture["source_identity"]["source_fixture_id"],
            "source_id": fixture["source_identity"]["source_id"],
            "home_team_id": fixture["canonical_identity"]["home_team_id"],
            "away_team_id": fixture["canonical_identity"]["away_team_id"],
            "competition_id": fixture["competition_id"],
            "season_id": fixture["season_id"],
            "kickoff_utc": fixture["kickoff"]["kickoff_at_utc"],
        },
        "components": {},
        "blockers": [],
    }


def test_producer_emits_schema_valid_not_supplied_artifact(tmp_path, monkeypatch):
    _, response_path = _write_response(tmp_path, monkeypatch)
    output_path = tmp_path / "component-evidence.json"

    envelope = build_from_files(response_path, output_path)

    VALIDATOR.validate(envelope)
    assert output_path.is_file()
    assert envelope["scoring_enabled"] is False
    assert all(
        item["status"] == "not_supplied" and item["score"] is None
        for item in envelope["components"].values()
    )


def test_producer_binds_source_native_feature_to_canonical_response(tmp_path, monkeypatch):
    response, response_path = _write_response(tmp_path, monkeypatch)
    feature_path = tmp_path / "feature.json"
    output_path = tmp_path / "component-evidence.json"
    feature_path.write_text(json.dumps(_feature_record(response)), encoding="utf-8")

    envelope = build_from_files(response_path, output_path, feature_path)

    VALIDATOR.validate(envelope)
    assert envelope["target_fixture"]["canonical_fixture_id"] == response["fixture"]["canonical_identity"]["fixture_id"]
    assert envelope["components"]["recent_form"]["status"] == "not_supplied"


def test_producer_rejects_source_fixture_mismatch(tmp_path, monkeypatch):
    response, response_path = _write_response(tmp_path, monkeypatch)
    feature_path = tmp_path / "feature.json"
    output_path = tmp_path / "component-evidence.json"
    feature = _feature_record(response)
    feature["target_fixture"]["fixture_id"] = "different-provider-fixture"
    feature_path.write_text(json.dumps(feature), encoding="utf-8")

    with pytest.raises(ValueError, match="source_fixture_id does not match"):
        build_from_files(response_path, output_path, feature_path)


def test_producer_rejects_unavailable_v2_response(tmp_path, monkeypatch):
    response, response_path = _write_response(tmp_path, monkeypatch)
    output_path = tmp_path / "component-evidence.json"
    response["response_status"] = "BLOCKED"
    response_path.write_text(json.dumps(response), encoding="utf-8")
    with pytest.raises(ValueError, match="DATA_AVAILABLE"):
        build_from_files(response_path, output_path)
