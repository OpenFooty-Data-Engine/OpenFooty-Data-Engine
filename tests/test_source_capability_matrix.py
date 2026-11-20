import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[1]
MATRIX_PATH = ROOT / "docs" / "source_capability_matrix.v1.json"
CONTROLS_PATH = ROOT / "config" / "source_controls.json"
SCHEMA_PATH = ROOT / "docs" / "source_capability_matrix.v1.schema.json"

def _reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _load_json_strict(path: Path):
    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=_reject_duplicate_keys,
    )


REQUIRED_SOURCE_FIELDS = {
    "source_id",
    "source_type",
    "control",
    "advertised_capabilities",
    "observed_evidence",
    "implementation",
    "access_restrictions",
    "freshness",
    "provenance",
    "model_use",
    "next_evidence",
    "evidence_refs",
}


def test_capability_matrix_covers_exactly_configured_sources():
    matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))
    controls = json.loads(CONTROLS_PATH.read_text(encoding="utf-8"))

    matrix_sources = matrix["sources"]
    matrix_ids = [source["source_id"] for source in matrix_sources]
    configured_ids = list(controls["sources"])

    assert len(matrix_ids) == len(set(matrix_ids))
    assert set(matrix_ids) == set(configured_ids)


def test_each_source_has_separate_evidence_and_governance_fields():
    matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))

    for source in matrix["sources"]:
        assert REQUIRED_SOURCE_FIELDS <= source.keys()
        assert isinstance(source["advertised_capabilities"], list)
        assert isinstance(source["observed_evidence"], dict)
        assert isinstance(source["access_restrictions"], list)
        assert isinstance(source["next_evidence"], list)
        assert isinstance(source["evidence_refs"], list)
        assert set(source["model_use"]) >= {"training", "evaluation", "prediction"}


def test_matrix_control_states_match_runtime_source_controls():
    matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))
    controls = json.loads(CONTROLS_PATH.read_text(encoding="utf-8"))

    for source in matrix["sources"]:
        configured = controls["sources"][source["source_id"]]
        assert source["control"]["enabled"] == configured["enabled"]
        assert source["control"]["allowed_operations"] == configured["allowed_operations"]
        assert source["control"]["rights_status"] == configured["rights_status"]


def test_matrix_is_descriptive_only_and_does_not_authorize_activation():
    matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))

    assert matrix["p1_acceptance"]["live_provider_requests"] is False
    assert matrix["p1_acceptance"]["production_ingestion_or_model_use"] is False
    assert any(
        "does not authorize an operation" in rule
        for rule in matrix["global_safety_rules"]
    )

def test_matrix_schema_metadata_and_nested_field_types():
    matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))

    assert matrix["schema_version"] == 1
    assert matrix["milestone"] == "P1"
    assert matrix["baseline_ref"] == "main"
    assert isinstance(matrix["baseline_commit"], str)
    assert len(matrix["baseline_commit"]) == 40
    assert isinstance(matrix["generated_at_utc"], str)
    assert isinstance(matrix["global_safety_rules"], list)
    assert matrix["global_safety_rules"]
    assert isinstance(matrix["p1_acceptance"], dict)

    for source in matrix["sources"]:
        control = source["control"]
        assert isinstance(control["enabled"], bool)
        assert isinstance(control["allowed_operations"], list)
        assert all(isinstance(operation, str) for operation in control["allowed_operations"])
        assert isinstance(control["rights_status"], str)
        assert isinstance(source["implementation"], dict)
        assert isinstance(source["freshness"], dict)
        assert isinstance(source["provenance"], dict)
        assert all(isinstance(value, str) for value in source["model_use"].values())



def test_capability_matrix_and_schema_reject_duplicate_json_keys(tmp_path):
    _load_json_strict(MATRIX_PATH)
    _load_json_strict(SCHEMA_PATH)

    duplicate_file = tmp_path / "duplicate.json"
    duplicate_file.write_text(
        '{"source_id": "openfootapi", "source_id": "statsbomb"}',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Duplicate JSON key"):
        _load_json_strict(duplicate_file)


def test_capability_matrix_passes_formal_json_schema():
    matrix = _load_json_strict(MATRIX_PATH)
    schema = _load_json_strict(SCHEMA_PATH)

    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = sorted(
        validator.iter_errors(matrix),
        key=lambda error: (list(error.absolute_path), error.message),
    )
    assert not errors, "\n".join(
        f"{list(error.absolute_path)}: {error.message}" for error in errors
    )
