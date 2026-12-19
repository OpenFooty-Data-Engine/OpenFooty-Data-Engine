import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
MATRIX_PATH = ROOT / "docs" / "source_capability_matrix.v2.json"
CONTROLS_PATH = ROOT / "config" / "source_controls.json"
MATRIX_SCHEMA_PATH = ROOT / "schemas" / "source_capability_matrix.v2.schema.json"
CONTROLS_SCHEMA_PATH = ROOT / "schemas" / "source_controls.v2.schema.json"

REQUIRED_SOURCE_FIELDS = {
    "source_id", "source_type", "control", "advertised_capabilities",
    "observed_evidence", "implementation", "access_restrictions",
    "freshness", "provenance", "model_use", "next_evidence", "evidence_refs",
}
REQUIRED_PERMISSION_KEYS = {
    "discovery", "technical_evaluation", "quarantine_retention",
    "collection_retention", "canonical_ingestion", "analytics", "training",
    "evaluation", "prediction", "redistribution", "commercial_use",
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


def test_capability_matrix_and_source_controls_validate_against_v2_schemas():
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
    matrix_ids = [source["source_id"] for source in matrix["sources"]]
    configured_ids = list(controls["sources"])
    assert len(matrix_ids) == len(set(matrix_ids))
    assert set(matrix_ids) == set(configured_ids)


def test_each_source_has_explicit_activity_permissions_and_separate_evidence():
    matrix = load_strict_json(MATRIX_PATH)
    controls = load_strict_json(CONTROLS_PATH)
    for source in matrix["sources"]:
        assert REQUIRED_SOURCE_FIELDS <= source.keys()
        assert isinstance(source["advertised_capabilities"], list)
        assert isinstance(source["observed_evidence"], dict)
        assert isinstance(source["access_restrictions"], list)
        assert isinstance(source["next_evidence"], list)
        assert isinstance(source["evidence_refs"], list)
        assert set(source["model_use"]) >= {"training", "evaluation", "prediction"}
        control = source["control"]
        configured = controls["sources"][source["source_id"]]
        assert set(control["activity_permissions"]) == REQUIRED_PERMISSION_KEYS
        assert control["activity_permissions"] == configured["activity_permissions"]
        assert control["status"] == configured["status"]
        assert control["rights_status"] == configured["rights_status"]
        assert control["approved_use_scope"] == configured["approved_use_scope"]


def test_matrix_control_states_match_runtime_source_controls():
    matrix = load_strict_json(MATRIX_PATH)
    controls = load_strict_json(CONTROLS_PATH)
    for source in matrix["sources"]:
        configured = controls["sources"][source["source_id"]]
        assert source["control"]["enabled"] == configured["enabled"]
        assert source["control"]["status"] == configured["status"]
        assert source["control"]["rights_status"] == configured["rights_status"]
        assert source["control"]["activity_permissions"] == configured["activity_permissions"]


def test_public_and_owner_authorized_sources_have_private_internal_use_scope_and_only_one_is_unauthorized():
    controls = load_strict_json(CONTROLS_PATH)
    without_project_authorization = {
        source_id for source_id, source in controls["sources"].items()
        if not source["source_register"]["public_access_evidence"] and not source.get("owner_authorized_use", False)
    }
    assert without_project_authorization == {"openfootapi"}
    for source_id, source in controls["sources"].items():
        if source_id == "openfootapi":
            continue
        scope = source["approved_use_scope"].lower()
        if source_id == "sportsapipro":
            assert scope.startswith("project-owner authorization")
            assert "secondary" in scope
            assert "zero-cost" in scope
            assert "canonical ingestion" in scope
            assert "no paid" in scope
            continue
        assert scope.startswith("project owner authorizes")
        assert "no private use" not in scope
        assert "no model use" not in scope
        assert "redistribution" in scope
        assert "commercial use" in scope


def test_model_use_is_derived_from_activity_permission_and_readiness():
    matrix = load_strict_json(MATRIX_PATH)
    controls = load_strict_json(CONTROLS_PATH)
    for source in matrix["sources"]:
        configured = controls["sources"][source["source_id"]]
        public_evidence = configured["source_register"]["public_access_evidence"]
        publicly_accessible = any(
            isinstance(item, str) and item.strip() for item in public_evidence
        )
        owner_authorized = configured.get("owner_authorized_use", False)
        excluded = set(configured.get("excluded_operations", []))
        if publicly_accessible:
            permitted = "PERMITTED_UNDER_PUBLIC_VISIBILITY_OWNER_RULE"
        elif owner_authorized:
            permitted = "PERMITTED_UNDER_OWNER_AUTHORIZED_USE_BUT_NOT_TECHNICALLY_READY"
        else:
            permitted = "NOT_ESTABLISHED_PUBLIC_ACCESS"
        expected_training = "NOT_READY_SCOPE_EXCLUDED" if "training" in excluded else permitted
        expected_prediction = "NOT_READY_SCOPE_EXCLUDED" if "prediction" in excluded else permitted
        if "evaluation" in excluded:
            expected_evaluation = "NOT_READY_SCOPE_EXCLUDED"
        elif source["source_id"] == "sportsapipro":
            expected_evaluation = "QUARANTINE_ONLY"
        else:
            expected_evaluation = permitted
        assert source["model_use"]["training"] == expected_training
        assert source["model_use"]["prediction"] == expected_prediction
        assert source["model_use"]["evaluation"] == expected_evaluation


def test_public_accessibility_and_owner_direction_cover_all_project_uses():
    matrix = load_strict_json(MATRIX_PATH)
    controls = load_strict_json(CONTROLS_PATH)
    assert controls["project_owner_public_use_authorization"]["authorized"] is True
    assert "redistribution and commercial use" in controls["description"].lower()
    assert "public accessibility" in controls["description"].lower()
    assert matrix["project_owner_public_use_authorization"]["authorized"] is True
    assert "redistribution and commercial use" in matrix["interpretation"]["model_use"].lower()
    assert "Public accessibility is not permission" not in json.dumps(matrix)


def test_matrix_schema_metadata_and_nested_field_types():
    matrix = load_strict_json(MATRIX_PATH)
    assert matrix["schema_version"] == 2
    assert matrix["milestone"] == "P1"
    assert matrix["baseline_ref"] == "main"
    assert len(matrix["baseline_commit"]) == 40
    assert isinstance(matrix["generated_at_utc"], str)
    assert matrix["global_safety_rules"]
    assert isinstance(matrix["p1_acceptance"], dict)


def test_open_matchday_is_held_switch_off_but_retained_public_data_remains_available_offline():
    from openfooty.source_control import operation_is_allowed

    controls = load_strict_json(CONTROLS_PATH)
    source = controls["sources"]["open-matchday"]
    assert source["enabled"] is False
    assert source["status"] == "HELD"
    assert source["activity_permissions"]["technical_evaluation"] is True
    assert source["activity_permissions"]["quarantine_retention"] is True
    assert source["activity_permissions"]["collection_retention"] is True
    assert source["activity_permissions"]["canonical_ingestion"] is True
    assert source["activity_permissions"]["training"] is True
    assert source["activity_permissions"]["prediction"] is True
    assert operation_is_allowed("open-matchday", "quarantine_retention", path=CONTROLS_PATH)
    assert operation_is_allowed("open-matchday", "canonical_ingestion", path=CONTROLS_PATH)
    assert operation_is_allowed("open-matchday", "training", path=CONTROLS_PATH)
    assert operation_is_allowed("open-matchday", "prediction", path=CONTROLS_PATH)
    assert not operation_is_allowed("open-matchday", "collection", path=CONTROLS_PATH)
    assert not operation_is_allowed("open-matchday", "quarantine_collection", path=CONTROLS_PATH)
    assert operation_is_allowed("open-matchday", "redistribution", path=CONTROLS_PATH)
    assert operation_is_allowed("open-matchday", "public_release", path=CONTROLS_PATH)
    assert operation_is_allowed("open-matchday", "commercial_use", path=CONTROLS_PATH)


def test_held_and_discovered_labels_do_not_veto_public_source_use():
    from openfooty.source_control import operation_is_allowed

    controls = load_strict_json(CONTROLS_PATH)
    for source_id in ("saudi_pro_league", "caf_afcon_2027", "sportstatsapi-saudi"):
        source = controls["sources"][source_id]
        assert source["status"] in {"HELD", "DISCOVERED"}
        assert source["source_register"]["public_access_evidence"]
        assert operation_is_allowed(source_id, "training", path=CONTROLS_PATH)
        assert operation_is_allowed(source_id, "prediction", path=CONTROLS_PATH)


def test_all_public_sources_have_all_private_activity_permissions():
    from openfooty.source_control import operation_is_allowed

    controls = load_strict_json(CONTROLS_PATH)
    publicly_accessible = {
        source_id for source_id, source in controls["sources"].items()
        if source["source_register"]["public_access_evidence"]
    }
    assert publicly_accessible
    for source_id in publicly_accessible:
        source = controls["sources"][source_id]
        excluded = set(source.get("excluded_operations", []))
        private_keys = set(REQUIRED_PERMISSION_KEYS) - {"redistribution", "commercial_use"}
        for key in private_keys:
            if key in excluded:
                continue
            assert source["activity_permissions"][key] is True
        for operation in ("training", "prediction"):
            if operation not in excluded:
                assert operation_is_allowed(source_id, operation, path=CONTROLS_PATH)
        if "redistribution" not in excluded:
            assert operation_is_allowed(source_id, "redistribution", path=CONTROLS_PATH)
        if "commercial_use" not in excluded:
            assert operation_is_allowed(source_id, "commercial_use", path=CONTROLS_PATH)


def test_sportsapipro_status_does_not_block_public_source_use():
    from openfooty.source_control import operation_is_allowed

    controls = load_strict_json(CONTROLS_PATH)
    source = controls["sources"]["sportsapipro"]
    assert source["status"] == "DOWNSTREAM_USE_APPROVED"
    assert source["enabled"] is True
    assert source["activity_permissions"]["quarantine_retention"] is True
    assert source["source_register"]["public_access_evidence"]
    assert source["activity_permissions"]["redistribution"] is False
    assert source["activity_permissions"]["commercial_use"] is False
    assert operation_is_allowed("sportsapipro", "quarantine_collection", path=CONTROLS_PATH)
    assert operation_is_allowed("sportsapipro", "quarantine_retention", path=CONTROLS_PATH)
    assert operation_is_allowed("sportsapipro", "canonical_ingestion", path=CONTROLS_PATH)
    assert not operation_is_allowed("sportsapipro", "training", path=CONTROLS_PATH)
    assert not operation_is_allowed("sportsapipro", "prediction", path=CONTROLS_PATH)
    assert not operation_is_allowed("sportsapipro", "redistribution", path=CONTROLS_PATH)
    assert not operation_is_allowed("sportsapipro", "commercial_use", path=CONTROLS_PATH)


def test_openfootball_football_txt_is_separate_quarantine_only_matrix_entry():
    controls = load_strict_json(CONTROLS_PATH)
    matrix = load_strict_json(MATRIX_PATH)
    source = controls["sources"]["openfootball_football_txt"]
    row = next(item for item in matrix["sources"] if item["source_id"] == "openfootball_football_txt")
    assert source["status"] == "QUARANTINE_ONLY"
    assert source["activity_permissions"]["quarantine_retention"] is True
    assert source["activity_permissions"]["canonical_ingestion"] is True
    assert source["model_readiness"] == {"training": False, "prediction": False}
    assert source["source_register"]["public_access_evidence"] == [
        "https://github.com/openfootball/europe",
        "https://api.github.com/repos/openfootball/europe",
    ]
    assert row["control"]["rights_status"] == "CC0_1_0_REPOSITORY_LICENSE_VERIFIED_PER_ENTRY"
    assert row["model_use"]["training"] == "PERMITTED_UNDER_PUBLIC_VISIBILITY_OWNER_RULE"
    assert row["model_use"]["evaluation"] == "PERMITTED_UNDER_PUBLIC_VISIBILITY_OWNER_RULE"
    assert row["model_use"]["prediction"] == "PERMITTED_UNDER_PUBLIC_VISIBILITY_OWNER_RULE"
    json_source = controls["sources"]["openfootball"]
    assert "football.json" in json_source["source_register"]["source_family"]
    assert "Football.TXT" not in json_source["source_register"]["source_family"]


def test_official_validation_and_upstream_lineage_evidence_are_reflected_in_matrix():
    matrix = load_strict_json(MATRIX_PATH)
    evidence = matrix["reconciliation_evidence"]["region_qualified_reconciliation_snapshot"]

    upcoming = evidence["official_fixture_corroboration"]
    assert upcoming["unique_fixtures"] == 30
    assert upcoming["provider_observations"] == {
        "datasportsapi": 30, "highlightly": 19, "football_data": 29
    }
    assert upcoming["provider_observations_with_raw_response_provenance"] == 78
    assert upcoming["kickoff_conflicts"] == 0

    results = evidence["official_result_corroboration"]
    assert results["unique_results"] == 30
    assert results["provider_observations"] == {"football_data": 30}
    assert results["score_conflicts"] == 0

    lineage = evidence["upstream_lineage_review"]
    assert lineage["provider_independence"] == "NOT_ESTABLISHED"
    assert lineage["promotion_authorized"] is False
    assert lineage["prediction_readiness_authorized"] is False

    by_id = {row["source_id"]: row for row in matrix["sources"]}
    assert "PER_RECORD_UPSTREAM_LINEAGE_NOT_DISCLOSED" in by_id["datasportsapi"]["provenance"]["status"]
    assert "PER_MATCH_UPSTREAM_LINEAGE_NOT_DOCUMENTED" in by_id["highlightly"]["provenance"]["status"]
    assert "PER_MATCH_MAPPING_NOT_DOCUMENTED" in by_id["football-data-org"]["provenance"]["status"]
    assert by_id["football-data-org"]["observed_evidence"]["official_result_sample"]["official_final_score_matches"] == 30


def test_source_declared_terms_are_metadata_not_project_permission_gates():
    import re
    from pathlib import Path

    matrix_path = Path(__file__).resolve().parents[1] / "docs" / "source_capability_matrix.v2.json"
    payload = json.loads(matrix_path.read_text(encoding="utf-8"))
    permission_gate = re.compile(
        r"rights|licen[cs]|non.?commercial|personal use|commercial use|public app|"
        r"redistribut|legal|permission|approval|authori[sz]ation|reproduction|"
        r"sublicens|resale|reuse|fair-use|share-alike|third-party rights|provider rights",
        re.IGNORECASE,
    )
    term_rows = 0
    for source in payload["sources"]:
        terms = source.get("source_declared_terms", [])
        term_rows += len(terms)
        for term in terms:
            assert "not a project permission gate" in term.lower()
        for text in source["access_restrictions"]:
            assert not permission_gate.search(text), (source["source_id"], text)
        for text in source["next_evidence"]:
            assert not permission_gate.search(text), (source["source_id"], text)
    assert term_rows > 0


def test_credentialed_owner_authorized_sources_and_scope_exclusions_are_mirrored_in_matrix():
    from pathlib import Path
    controls = json.loads((Path(__file__).resolve().parents[1] / "config" / "source_controls.json").read_text())
    matrix = json.loads((Path(__file__).resolve().parents[1] / "docs" / "source_capability_matrix.v2.json").read_text())
    matrix_by_id = {source["source_id"]: source for source in matrix["sources"]}
    for source_id in ("api-football", "sportmonks", "api-ninjas", "openscores"):
        source = controls["sources"][source_id]
        row = matrix_by_id[source_id]
        assert source["owner_authorized_use"] is True
        assert row["control"]["owner_authorized_use"] is True
        assert row["control"]["activity_permissions"] == source["activity_permissions"]
    assert "future_fixture_discovery" in controls["sources"]["openscores"]["excluded_operations"]
    assert "future_fixture_discovery" in matrix_by_id["openscores"]["control"]["excluded_operations"]
