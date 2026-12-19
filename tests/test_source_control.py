import json

import pytest

from openfooty.source_control import (
    SourceControlError,
    operation_is_allowed,
    require_source_operation,
    set_global_source_enabled,
    set_source_enabled,
    source_permission_snapshot,
    source_status,
)


PERMISSION_KEYS = (
    "discovery", "technical_evaluation", "quarantine_retention",
    "collection_retention", "canonical_ingestion", "analytics",
    "training", "evaluation", "prediction", "redistribution",
    "commercial_use",
)


def permissions(**overrides):
    result = {key: False for key in PERMISSION_KEYS}
    result.update(overrides)
    return result


def make_config(tmp_path, *, status="TECHNICAL_TEST_ONLY", enabled=True,
                activity_permissions=None, readiness=None, public_access_evidence=None):
    path = tmp_path / "source_controls.json"
    path.write_text(json.dumps({
        "schema_version": 2,
        "global": {"enabled": True},
        "project_owner_public_use_authorization": {
            "authorized": False, "authorization_date": None, "scope": ""
        },
        "sources": {
            "example": {
                "enabled": enabled,
                "rights_status": "SOURCE_TERMS_REVIEWED",
                "status": status,
                "approved_use_scope": "Explicit test scope; no permission inferred from public accessibility.",
                "activity_permissions": activity_permissions or permissions(
                    discovery=True, technical_evaluation=True
                ),
                "model_readiness": readiness or {"training": False, "prediction": False},
                "source_register": {"public_access_evidence": public_access_evidence or []},
            }
        },
    }))
    return path


def test_discovery_and_bounded_technical_evaluation_require_explicit_permission(tmp_path):
    path = make_config(tmp_path)
    assert operation_is_allowed("example", "discovery", path=path)
    assert operation_is_allowed("example", "qualification", path=path)
    require_source_operation("example", "technical_evaluation", path=path)


@pytest.mark.parametrize("operation", [
    "collection", "quarantine_collection", "canonical_ingestion",
    "analytics", "evaluation", "training", "prediction", "redistribution",
])
def test_missing_public_access_evidence_does_not_trigger_blanket_permission(tmp_path, operation):
    path = make_config(
        tmp_path,
        status="DOWNSTREAM_USE_APPROVED",
        readiness={"training": True, "prediction": True},
    )
    assert not operation_is_allowed("example", operation, path=path)
    with pytest.raises(SourceControlError):
        require_source_operation("example", operation, path=path)


def test_public_access_grants_private_use_but_not_public_redistribution_or_commercial_use(tmp_path):
    path = make_config(
        tmp_path,
        status="DOWNSTREAM_USE_APPROVED",
        activity_permissions=permissions(discovery=True),
        readiness={"training": True, "prediction": True},
        public_access_evidence=["https://public.example/fixtures"],
    )
    for operation in (
        "collection", "quarantine_collection", "quarantine_retention",
        "canonical_ingestion", "analytics", "evaluation", "training", "prediction",
    ):
        assert operation_is_allowed("example", operation, path=path), operation
    assert not operation_is_allowed("example", "redistribution", path=path)
    assert not operation_is_allowed("example", "public_release", path=path)
    assert not operation_is_allowed("example", "commercial_use", path=path)


def test_project_owner_authorization_covers_public_redistribution_and_commercial_use(tmp_path):
    path = make_config(
        tmp_path,
        status="TECHNICAL_TEST_ONLY",
        activity_permissions=permissions(discovery=True),
        public_access_evidence=["https://public.example/fixtures"],
    )
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["project_owner_public_use_authorization"] = {
        "authorized": True,
        "authorization_date": "2026-11-30",
        "scope": "Project-owner authorization for redistribution and commercial use of publicly accessible source material.",
    }
    path.write_text(json.dumps(payload), encoding="utf-8")

    for operation in ("redistribution", "public_release", "resale", "sublicensing", "commercial_use"):
        assert operation_is_allowed("example", operation, path=path), operation
    snapshot = source_permission_snapshot("example", path=path)
    assert snapshot["activity_permissions"]["redistribution"] is True
    assert snapshot["activity_permissions"]["commercial_use"] is True


def test_project_owner_public_use_authorization_requires_public_access_evidence(tmp_path):
    path = make_config(tmp_path, status="TECHNICAL_TEST_ONLY")
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["project_owner_public_use_authorization"] = {
        "authorized": True,
        "authorization_date": "2026-11-30",
        "scope": "Project-owner authorization for publicly accessible source material.",
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert not operation_is_allowed("example", "redistribution", path=path)
    assert not operation_is_allowed("example", "commercial_use", path=path)


def test_project_owner_public_use_authorization_does_not_override_explicit_technical_exclusions(tmp_path):
    path = make_config(
        tmp_path,
        status="TECHNICAL_TEST_ONLY",
        public_access_evidence=["https://public.example/fixtures"],
    )
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["project_owner_public_use_authorization"] = {
        "authorized": True,
        "authorization_date": "2026-11-30",
        "scope": "Project-owner authorization for publicly accessible source material.",
    }
    payload["sources"]["example"]["excluded_operations"] = ["commercial_use"]
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert not operation_is_allowed("example", "commercial_use", path=path)
    assert operation_is_allowed("example", "redistribution", path=path)


def test_permission_snapshot_reports_effective_private_use_for_public_source(tmp_path):
    path = make_config(
        tmp_path,
        status="TECHNICAL_TEST_ONLY",
        activity_permissions=permissions(discovery=True),
        public_access_evidence=["https://public.example/fixtures"],
    )
    snapshot = source_permission_snapshot("example", path=path)
    for activity in (
        "collection_retention", "quarantine_retention", "canonical_ingestion",
        "analytics", "training", "evaluation", "prediction",
    ):
        assert snapshot["activity_permissions"][activity] is True
    assert snapshot["activity_permissions"]["redistribution"] is False
    assert snapshot["activity_permissions"]["commercial_use"] is False


@pytest.mark.parametrize("status", [
    "DISCOVERED", "ASSESSMENT_REQUIRED", "TECHNICAL_TEST_ONLY",
    "QUARANTINE_ONLY", "HELD", "REJECTED",
])
def test_public_access_overrides_all_lifecycle_and_model_readiness_for_all_uses(tmp_path, status):
    path = make_config(
        tmp_path,
        status=status,
        activity_permissions=permissions(discovery=True),
        readiness={"training": False, "prediction": False},
        public_access_evidence=["https://public.example/fixtures"],
    )
    for operation in (
        "discovery", "technical_evaluation", "local_audit", "collection",
        "quarantine_collection", "quarantine_retention", "canonical_ingestion",
        "analytics", "evaluation", "training", "prediction",
    ):
        assert operation_is_allowed("example", operation, path=path), (status, operation)
    assert not operation_is_allowed("example", "redistribution", path=path)
    assert not operation_is_allowed("example", "commercial_use", path=path)


def test_collection_approval_is_separate_from_downstream_model_use(tmp_path):
    path = make_config(
        tmp_path,
        status="COLLECTION_APPROVED",
        activity_permissions=permissions(discovery=True, collection_retention=True),
    )
    assert operation_is_allowed("example", "collection", path=path)
    assert not operation_is_allowed("example", "canonical_ingestion", path=path)
    assert not operation_is_allowed("example", "training", path=path)


def test_quarantine_only_allows_raw_quarantine_retention_not_canonical_or_model_use(tmp_path):
    path = make_config(
        tmp_path,
        status="QUARANTINE_ONLY",
        enabled=False,
        activity_permissions=permissions(
            discovery=True, technical_evaluation=True, quarantine_retention=True
        ),
    )
    assert not operation_is_allowed("example", "quarantine_collection", path=path)
    assert operation_is_allowed("example", "quarantine_retention", path=path)
    assert not operation_is_allowed("example", "collection", path=path)
    assert not operation_is_allowed("example", "canonical_ingestion", path=path)
    assert not operation_is_allowed("example", "training", path=path)
    assert not operation_is_allowed("example", "prediction", path=path)


def test_model_readiness_is_informational_for_explicit_private_use(tmp_path):
    path = make_config(
        tmp_path,
        status="DOWNSTREAM_USE_APPROVED",
        activity_permissions=permissions(
            discovery=True, collection_retention=True, canonical_ingestion=True,
            analytics=True, training=True, evaluation=True, prediction=True
        ),
        readiness={"training": True, "prediction": False},
    )
    assert operation_is_allowed("example", "collection", path=path)
    assert operation_is_allowed("example", "canonical_ingestion", path=path)
    assert operation_is_allowed("example", "analytics", path=path)
    assert operation_is_allowed("example", "training", path=path)
    assert operation_is_allowed("example", "evaluation", path=path)
    assert operation_is_allowed("example", "prediction", path=path)


def test_network_switch_off_blocks_retrieval_but_not_separately_authorized_offline_use(tmp_path):
    path = make_config(
        tmp_path,
        status="DOWNSTREAM_USE_APPROVED",
        enabled=False,
        activity_permissions=permissions(
            discovery=True, collection_retention=True, canonical_ingestion=True,
            analytics=True, training=True, prediction=True
        ),
        readiness={"training": True, "prediction": True},
    )
    assert not operation_is_allowed("example", "collection", path=path)
    with pytest.raises(SourceControlError, match="SKIPPED_SOURCE_SWITCH_OFF"):
        require_source_operation("example", "collection", path=path)
    assert operation_is_allowed("example", "training", path=path)
    assert operation_is_allowed("example", "prediction", path=path)


def test_switch_on_does_not_grant_collection_without_activity_permission(tmp_path):
    path = make_config(tmp_path, status="COLLECTION_APPROVED")
    state = set_source_enabled("example", True, path=path)
    assert state["enabled"] is True
    assert not operation_is_allowed("example", "collection", path=path)


def test_held_and_rejected_sources_fail_closed_for_collection_and_downstream_use(tmp_path):
    for status in ("HELD", "REJECTED"):
        path = make_config(
            tmp_path,
            status=status,
            activity_permissions=permissions(
                discovery=True, technical_evaluation=True, collection_retention=True,
                canonical_ingestion=True, analytics=True, training=True,
                evaluation=True, prediction=True
            ),
            readiness={"training": True, "prediction": True},
        )
        assert operation_is_allowed("example", "discovery", path=path)
        assert not operation_is_allowed("example", "collection", path=path)
        assert not operation_is_allowed("example", "canonical_ingestion", path=path)
        assert not operation_is_allowed("example", "training", path=path)
        assert not operation_is_allowed("example", "prediction", path=path)


def test_redistribution_and_commercial_use_are_separate_permissions(tmp_path):
    path = make_config(
        tmp_path,
        status="DOWNSTREAM_USE_APPROVED",
        activity_permissions=permissions(
            discovery=True, prediction=True, redistribution=False, commercial_use=False
        ),
        readiness={"training": False, "prediction": True},
    )
    assert operation_is_allowed("example", "prediction", path=path)
    assert not operation_is_allowed("example", "redistribution", path=path)
    assert not operation_is_allowed("example", "commercial_use", path=path)


def test_explicit_public_use_approvals_enable_only_the_approved_public_uses(tmp_path):
    path = make_config(
        tmp_path,
        status="TECHNICAL_TEST_ONLY",
        activity_permissions=permissions(discovery=True),
        public_access_evidence=["https://public.example/fixtures"],
    )
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["public_use_approvals"] = {
        "redistribution": True,
        "commercial_use": False,
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert operation_is_allowed("example", "prediction", path=path)
    assert operation_is_allowed("example", "redistribution", path=path)
    assert operation_is_allowed("example", "public_release", path=path)
    assert not operation_is_allowed("example", "commercial_use", path=path)


def test_global_master_switch_preserves_individual_source_switches(tmp_path):
    path = make_config(tmp_path)
    set_global_source_enabled(False, path=path)
    disabled = json.loads(path.read_text(encoding="utf-8"))
    assert disabled["sources"]["example"]["enabled"] is True
    assert source_status("example", path=path)["enabled"] is False
    set_global_source_enabled(True, path=path)
    assert source_status("example", path=path)["enabled"] is True


def test_unknown_source_and_unknown_operation_fail_closed(tmp_path):
    path = make_config(tmp_path)
    with pytest.raises(KeyError, match="Unknown source"):
        source_status("missing", path=path)
    assert not operation_is_allowed("example", "invented_operation", path=path)
    with pytest.raises(SourceControlError, match="Unsupported source operation"):
        require_source_operation("example", "invented_operation", path=path)


def test_missing_or_incomplete_activity_permissions_fail_config_load(tmp_path):
    path = make_config(tmp_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    del payload["sources"]["example"]["activity_permissions"]["prediction"]
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="activity permissions"):
        source_status("example", path=path)


def test_publicly_accessible_registry_sources_are_permitted_for_private_uses():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    payload = json.loads(controls.read_text(encoding="utf-8"))
    public_sources = {
        source_id for source_id, source in payload["sources"].items()
        if source.get("source_register", {}).get("public_access_evidence")
    }
    assert public_sources
    for source_id in public_sources:
        excluded = set(payload["sources"][source_id].get("excluded_operations", []))
        for operation in ("canonical_ingestion", "analytics", "evaluation", "training", "prediction"):
            if operation not in excluded:
                assert operation_is_allowed(source_id, operation, path=controls), (source_id, operation)
        if "redistribution" not in excluded:
            assert operation_is_allowed(source_id, "redistribution", path=controls), source_id
        if "commercial_use" not in excluded:
            assert operation_is_allowed(source_id, "commercial_use", path=controls), source_id


def test_openligadb_source_terms_remain_metadata_under_owner_blanket_use_rule():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    source = json.loads(controls.read_text(encoding="utf-8"))["sources"]["openligadb"]
    assert source["status"] == "DOWNSTREAM_USE_APPROVED"
    assert source["rights_status"].startswith("ODBL_1_0")
    assert source["activity_permissions"]["prediction"] is True
    assert "redistribution" in source["approved_use_scope"].lower()
    assert "commercial use" in source["approved_use_scope"].lower()
    assert operation_is_allowed("openligadb", "redistribution", path=controls)
    assert operation_is_allowed("openligadb", "commercial_use", path=controls)
    matrix_path = Path(__file__).resolve().parents[1] / "docs" / "source_capability_matrix.v2.json"
    matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
    openligadb = next(row for row in matrix["sources"] if row["source_id"] == "openligadb")
    assert any("share-alike" in term.lower() for term in openligadb.get("source_declared_terms", []))


def test_open_matchday_is_held_switch_off_and_preserves_offline_private_access():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    source = json.loads(controls.read_text(encoding="utf-8"))["sources"]["open-matchday"]
    assert source["status"] == "HELD"
    assert source["enabled"] is False
    assert source["activity_permissions"]["training"] is True
    assert source["activity_permissions"]["prediction"] is True
    assert operation_is_allowed("open-matchday", "quarantine_retention", path=controls)
    assert operation_is_allowed("open-matchday", "canonical_ingestion", path=controls)
    assert operation_is_allowed("open-matchday", "training", path=controls)
    assert operation_is_allowed("open-matchday", "prediction", path=controls)
    assert not operation_is_allowed("open-matchday", "quarantine_collection", path=controls)
    assert not operation_is_allowed("open-matchday", "collection", path=controls)
    with pytest.raises(SourceControlError, match="SKIPPED_SOURCE_SWITCH_OFF"):
        require_source_operation("open-matchday", "quarantine_collection", path=controls)


def test_openfootball_football_txt_private_use_is_not_blocked_by_quarantine_label():
    state = source_status("openfootball_football_txt")
    assert state["status"] == "QUARANTINE_ONLY"
    assert state["enabled"] is True
    assert state["rights_status"] == "CC0_1_0_REPOSITORY_LICENSE_VERIFIED_PER_ENTRY"
    assert operation_is_allowed("openfootball_football_txt", "quarantine_collection")
    assert operation_is_allowed("openfootball_football_txt", "quarantine_retention")
    for operation in ("collection", "canonical_ingestion", "analytics", "training", "evaluation", "prediction"):
        assert operation_is_allowed("openfootball_football_txt", operation)


def test_fpl_public_source_allows_private_quarantine_collection_only():
    assert operation_is_allowed("fpl", "quarantine_collection")
    assert operation_is_allowed("fpl", "collection")
    assert operation_is_allowed("fpl", "training")
    assert operation_is_allowed("fpl", "prediction")
    assert operation_is_allowed("fpl", "redistribution")
    assert operation_is_allowed("fpl", "commercial_use")


def test_owner_authorized_credentialed_source_allows_offline_use_but_network_switch_gates_collection(tmp_path):
    path = make_config(
        tmp_path,
        status="DISCOVERED",
        enabled=False,
        activity_permissions={key: True for key in PERMISSION_KEYS},
    )
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["owner_authorized_use"] = True
    payload["sources"]["example"]["source_register"] = {
        "public_access_evidence": [],
        "credentialed_access_evidence": ["https://api.example.test/"],
    }
    path.write_text(json.dumps(payload), encoding="utf-8")

    assert operation_is_allowed("example", "training", path=path)
    assert not operation_is_allowed("example", "redistribution", path=path)
    assert not operation_is_allowed("example", "collection", path=path)
    snapshot = source_permission_snapshot("example", path=path)
    assert snapshot["owner_authorized_use"] is True
    assert snapshot["activity_permissions"]["training"] is True


def test_explicit_source_scope_exclusion_blocks_future_fixture_discovery(tmp_path):
    path = make_config(
        tmp_path,
        status="DOWNSTREAM_USE_APPROVED",
        enabled=True,
        activity_permissions={key: True for key in PERMISSION_KEYS},
    )
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["owner_authorized_use"] = True
    payload["sources"]["example"]["excluded_operations"] = ["future_fixture_discovery"]
    payload["sources"]["example"]["source_register"] = {
        "public_access_evidence": [],
        "credentialed_access_evidence": ["https://api.example.test/"],
    }
    path.write_text(json.dumps(payload), encoding="utf-8")

    assert not operation_is_allowed("example", "future_fixture_discovery", path=path)
    with pytest.raises(SourceControlError) as exc:
        require_source_operation("example", "future_fixture_discovery", path=path)
    assert exc.value.status == "SOURCE_OPERATION_EXCLUDED"


def test_all_public_sources_inherit_project_owner_redistribution_and_commercial_authorization():
    from pathlib import Path

    config_path = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    authorization = config["project_owner_public_use_authorization"]
    assert authorization["authorized"] is True
    for source_id, source in config["sources"].items():
        evidence = source.get("source_register", {}).get("public_access_evidence", [])
        if not evidence:
            continue
        snapshot = source_permission_snapshot(source_id, path=config_path)
        excluded = set(source.get("excluded_operations", []))
        assert snapshot["public_access_evidence_present"] is True, source_id
        assert snapshot["project_owner_public_use_authorization"]["authorized"] is True, source_id
        if "redistribution" not in excluded:
            assert snapshot["activity_permissions"]["redistribution"] is True, source_id
        if "commercial_use" not in excluded:
            assert snapshot["activity_permissions"]["commercial_use"] is True, source_id


def test_adp08_restrictive_publisher_notice_does_not_block_publicly_accessible_source(tmp_path):
    path = make_config(
        tmp_path,
        status="HELD",
        activity_permissions=permissions(),
        public_access_evidence=["https://public.example/fixtures"],
    )
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["project_owner_public_use_authorization"] = {
        "authorized": True,
        "authorization_date": "2026-11-30",
        "scope": "ADP-08 project-wide public-access authorization.",
    }
    payload["sources"]["example"]["rights_status"] = "PUBLISHER_TERMS_PROHIBIT_AUTOMATED_USE"
    payload["sources"]["example"]["terms_status"] = "RESTRICTIVE_NOTICE_RECORDED_AS_PROVENANCE"
    path.write_text(json.dumps(payload), encoding="utf-8")

    for operation in (
        "collection", "quarantine_collection", "canonical_ingestion",
        "training", "prediction", "redistribution", "commercial_use",
    ):
        assert operation_is_allowed("example", operation, path=path), operation
    snapshot = source_permission_snapshot("example", path=path)
    assert snapshot["rights_status"] == "PUBLISHER_TERMS_PROHIBIT_AUTOMATED_USE"
    assert snapshot["activity_permissions"]["commercial_use"] is True
