import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
MATRIX_PATH = ROOT / "docs" / "source_capability_matrix.v1.json"
CONTROLS_PATH = ROOT / "config" / "source_controls.json"
MATRIX_SCHEMA_PATH = ROOT / "schemas" / "source_capability_matrix.v1.schema.json"
CONTROLS_SCHEMA_PATH = ROOT / "schemas" / "source_controls.v1.schema.json"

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


def _reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key!r}")
        result[key] = value
    return result


def load_strict_json(path):
    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=_reject_duplicate_keys,
    )


def test_json_loader_rejects_duplicate_keys_at_any_object_depth():
    duplicate_key_document = '{"outer": {"enabled": true, "enabled": false}}'

    with pytest.raises(ValueError, match="Duplicate JSON key: 'enabled'"):
        json.loads(duplicate_key_document, object_pairs_hook=_reject_duplicate_keys)


def test_source_control_and_capability_documents_contain_no_duplicate_keys():
    load_strict_json(MATRIX_PATH)
    load_strict_json(CONTROLS_PATH)


def test_capability_matrix_and_source_controls_match_formal_json_schemas():
    matrix_schema = load_strict_json(MATRIX_SCHEMA_PATH)
    controls_schema = load_strict_json(CONTROLS_SCHEMA_PATH)
    matrix = load_strict_json(MATRIX_PATH)
    controls = load_strict_json(CONTROLS_PATH)

    Draft202012Validator.check_schema(matrix_schema)
    Draft202012Validator.check_schema(controls_schema)
    Draft202012Validator(matrix_schema).validate(matrix)
    Draft202012Validator(controls_schema).validate(controls)


def test_capability_matrix_covers_exactly_configured_sources():
    matrix = load_strict_json(MATRIX_PATH)
    controls = load_strict_json(CONTROLS_PATH)

    matrix_sources = matrix["sources"]
    matrix_ids = [source["source_id"] for source in matrix_sources]
    configured_ids = list(controls["sources"])

    assert len(matrix_ids) == len(set(matrix_ids))
    assert set(matrix_ids) == set(configured_ids)


def test_each_source_has_separate_evidence_and_governance_fields():
    matrix = load_strict_json(MATRIX_PATH)

    for source in matrix["sources"]:
        assert REQUIRED_SOURCE_FIELDS <= source.keys()
        assert isinstance(source["advertised_capabilities"], list)
        assert isinstance(source["observed_evidence"], dict)
        assert isinstance(source["access_restrictions"], list)
        assert isinstance(source["next_evidence"], list)
        assert isinstance(source["evidence_refs"], list)
        assert set(source["model_use"]) >= {"training", "evaluation", "prediction"}


def test_matrix_control_states_match_runtime_source_controls():
    matrix = load_strict_json(MATRIX_PATH)
    controls = load_strict_json(CONTROLS_PATH)

    for source in matrix["sources"]:
        configured = controls["sources"][source["source_id"]]
        assert source["control"]["enabled"] == configured["enabled"]
        assert source["control"]["allowed_operations"] == configured["allowed_operations"]
        assert source["control"]["rights_status"] == configured["rights_status"]


def test_sportsapipro_matrix_reflects_user_requested_no_contact_hold():
    matrix = load_strict_json(MATRIX_PATH)
    source = next(item for item in matrix["sources"] if item["source_id"] == "sportsapipro")

    assert source["control"]["enabled"] is False
    assert source["control"]["allowed_operations"] == []
    assert source["control"]["rights_status"] == "USER_REQUESTED_NO_CONTACT"
    assert source["implementation"]["status"] == "user_requested_no_contact_hold"
    assert source["freshness"]["status"] == "PAUSED_USER_REQUESTED_NO_CONTACT"
    assert "zero source families are technically verified independent" in source["model_use"]["reason"]
    assert "must not be contacted" in source["model_use"]["reason"]
    assert "Do not contact SportsAPI Pro" in source["next_evidence"][0]


def test_matrix_is_descriptive_only_and_does_not_authorize_activation():
    matrix = load_strict_json(MATRIX_PATH)

    assert matrix["p1_acceptance"]["live_provider_requests"] is False
    assert matrix["p1_acceptance"]["production_ingestion_or_model_use"] is False
    assert any(
        "does not authorize an operation" in rule
        for rule in matrix["global_safety_rules"]
    )


def test_matrix_schema_metadata_and_nested_field_types():
    matrix = load_strict_json(MATRIX_PATH)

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


def test_open_matchday_is_enabled_for_quarantine_collection_under_public_access_rule():
    from openfooty.source_control import operation_is_allowed

    controls = load_strict_json(CONTROLS_PATH)
    matrix = load_strict_json(MATRIX_PATH)
    configured = controls["sources"]["open-matchday"]
    observed = next(item for item in matrix["sources"] if item["source_id"] == "open-matchday")

    assert configured["enabled"] is True
    assert configured["status"] == "QUARANTINE_ONLY"
    assert configured["allowed_operations"] == ["qualification", "quarantine_collection"]
    assert operation_is_allowed("open-matchday", "quarantine_collection", path=CONTROLS_PATH)
    assert not operation_is_allowed("open-matchday", "collection", path=CONTROLS_PATH)
    assert configured["rights_status"] == "PUBLIC_ACCESSIBILITY_BLANKET_PERMISSION_PER_PROJECT_OWNER; MODEL_READINESS_PENDING"
    assert len(configured["source_register"]["competitions_covered"]) == 17
    assert len(observed["observed_evidence"]["quarantine_allowlist"]["allowlisted_fixture_paths"]) == 17
    assert "2026/27 Saudi Pro League" not in configured["source_register"]["competitions_covered"]
    assert observed["observed_evidence"]["quarantine_allowlist"]["configured_target_competition_count"] == 17
    assert observed["implementation"]["canonical_ingestion"] is False
    assert observed["model_use"]["training"] == "PERMITTED_BY_PROJECT_POLICY_PENDING_DATA_READINESS_AND_OPERATION_ENABLEMENT"
    assert observed["model_use"]["prediction"] == "PERMITTED_BY_PROJECT_POLICY_PENDING_DATA_READINESS_AND_OPERATION_ENABLEMENT"


def test_saudi_and_afcon_sources_keep_their_current_operation_gates():
    controls = load_strict_json(CONTROLS_PATH)
    matrix = load_strict_json(MATRIX_PATH)
    saudi = controls["sources"]["saudi_pro_league"]
    caf = controls["sources"]["caf_afcon_2027"]
    saudi_matrix = next(item for item in matrix["sources"] if item["source_id"] == "saudi_pro_league")
    caf_matrix = next(item for item in matrix["sources"] if item["source_id"] == "caf_afcon_2027")

    assert saudi["enabled"] is False
    assert saudi["status"] == "HELD"
    assert saudi["allowed_operations"] == []
    assert saudi_matrix["implementation"]["canonical_ingestion"] is False
    assert saudi_matrix["model_use"]["prediction"] == "PERMITTED_BY_PROJECT_POLICY_PENDING_DATA_READINESS_AND_OPERATION_ENABLEMENT"
    assert caf["enabled"] is True
    assert caf["status"] == "DISCOVERED"
    assert caf["allowed_operations"] == ["discovery"]
    assert caf_matrix["implementation"]["canonical_ingestion"] is False
    assert caf_matrix["model_use"]["prediction"] == "PERMITTED_BY_PROJECT_POLICY_PENDING_DATA_READINESS_AND_OPERATION_ENABLEMENT"
