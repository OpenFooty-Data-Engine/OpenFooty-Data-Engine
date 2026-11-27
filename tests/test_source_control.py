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
    "discovery", "technical_evaluation", "quarantine_collection",
    "quarantine_retention", "collection_retention", "canonical_ingestion",
    "analytics", "training", "evaluation", "prediction",
    "redistribution", "commercial_use",
)


def permissions(**overrides):
    result = {key: False for key in PERMISSION_KEYS}
    result.update(overrides)
    return result


def make_config(
    tmp_path,
    *,
    status="TECHNICAL_TEST_ONLY",
    enabled=True,
    activity_permissions=None,
    readiness=None,
    public_access_evidence=None,
):
    path = tmp_path / "source_controls.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": 2,
                "global": {"enabled": True},
                "sources": {
                    "example": {
                        "enabled": enabled,
                        "rights_status": "SOURCE_TERMS_REVIEWED",
                        "status": status,
                        "approved_use_scope": "Only explicitly listed activities are approved.",
                        "activity_permissions": activity_permissions
                        or permissions(discovery=True, technical_evaluation=True),
                        "model_readiness": readiness
                        or {"training": False, "prediction": False},
                        "source_register": {
                            "public_access_evidence": public_access_evidence or []
                        },
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    return path


def test_discovery_and_technical_evaluation_require_explicit_permission(tmp_path):
    path = make_config(tmp_path)
    assert operation_is_allowed("example", "discovery", path=path)
    assert operation_is_allowed("example", "technical_evaluation", path=path)
    assert operation_is_allowed("example", "local_audit", path=path)
    assert not operation_is_allowed("example", "qualification", path=path)
    with pytest.raises(SourceControlError):
        require_source_operation("example", "qualification", path=path)

    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["activity_permissions"]["quarantine_collection"] = True
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert operation_is_allowed("example", "qualification", path=path)
    assert operation_is_allowed("example", "quarantine_collection", path=path)


@pytest.mark.parametrize(
    "operation",
    [
        "collection", "quarantine_collection", "quarantine_retention",
        "canonical_ingestion", "analytics", "evaluation", "training",
        "prediction", "redistribution",
    ],
)
def test_missing_activity_permission_fails_closed_even_with_public_evidence(
    tmp_path, operation
):
    path = make_config(
        tmp_path,
        status="DOWNSTREAM_USE_APPROVED",
        activity_permissions=permissions(discovery=True, technical_evaluation=True),
        readiness={"training": True, "prediction": True},
        public_access_evidence=["https://public.example/fixtures"],
    )
    assert not operation_is_allowed("example", operation, path=path)
    with pytest.raises(SourceControlError):
        require_source_operation("example", operation, path=path)


def test_public_access_does_not_change_permission_snapshot(tmp_path):
    configured = permissions(discovery=True, technical_evaluation=True)
    path = make_config(
        tmp_path,
        status="DOWNSTREAM_USE_APPROVED",
        activity_permissions=configured,
        public_access_evidence=["https://public.example/fixtures"],
    )
    snapshot = source_permission_snapshot("example", path=path)
    assert snapshot["activity_permissions"] == configured
    assert snapshot["activity_permissions"]["training"] is False
    assert snapshot["activity_permissions"]["prediction"] is False


def test_quarantine_collection_is_separate_from_retaining_existing_observations(tmp_path):
    path = make_config(
        tmp_path,
        status="QUARANTINE_ONLY",
        activity_permissions=permissions(
            discovery=True,
            technical_evaluation=True,
            quarantine_retention=True,
        ),
    )
    assert operation_is_allowed("example", "quarantine_retention", path=path)
    assert not operation_is_allowed("example", "quarantine_collection", path=path)
    assert not operation_is_allowed("example", "qualification", path=path)

    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["activity_permissions"]["quarantine_collection"] = True
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert operation_is_allowed("example", "quarantine_collection", path=path)
    assert operation_is_allowed("example", "qualification", path=path)


def test_quarantine_only_blocks_production_collection_and_downstream_use(tmp_path):
    path = make_config(
        tmp_path,
        status="QUARANTINE_ONLY",
        activity_permissions=permissions(
            discovery=True,
            technical_evaluation=True,
            quarantine_collection=True,
            quarantine_retention=True,
            collection_retention=True,
            canonical_ingestion=True,
            analytics=True,
            training=True,
            evaluation=True,
            prediction=True,
        ),
    )
    assert operation_is_allowed("example", "quarantine_collection", path=path)
    assert operation_is_allowed("example", "quarantine_retention", path=path)
    for operation in (
        "collection", "canonical_ingestion", "analytics", "training",
        "evaluation", "prediction",
    ):
        assert not operation_is_allowed("example", operation, path=path)


def test_collection_approval_is_separate_from_downstream_model_use(tmp_path):
    path = make_config(
        tmp_path,
        status="COLLECTION_APPROVED",
        activity_permissions=permissions(
            discovery=True,
            collection_retention=True,
        ),
    )
    assert operation_is_allowed("example", "collection", path=path)
    assert not operation_is_allowed("example", "quarantine_collection", path=path)
    assert not operation_is_allowed("example", "canonical_ingestion", path=path)
    assert not operation_is_allowed("example", "training", path=path)


def test_downstream_approval_still_requires_each_activity_permission(tmp_path):
    path = make_config(
        tmp_path,
        status="DOWNSTREAM_USE_APPROVED",
        activity_permissions=permissions(
            discovery=True,
            canonical_ingestion=True,
            analytics=True,
            training=True,
        ),
    )
    assert operation_is_allowed("example", "canonical_ingestion", path=path)
    assert operation_is_allowed("example", "analytics", path=path)
    assert operation_is_allowed("example", "training", path=path)
    assert not operation_is_allowed("example", "prediction", path=path)
    assert not operation_is_allowed("example", "redistribution", path=path)


def test_model_readiness_is_informational_not_a_permission_gate(tmp_path):
    path = make_config(
        tmp_path,
        status="DOWNSTREAM_USE_APPROVED",
        activity_permissions=permissions(
            discovery=True,
            training=True,
            prediction=True,
        ),
        readiness={"training": False, "prediction": False},
    )
    assert operation_is_allowed("example", "training", path=path)
    assert operation_is_allowed("example", "prediction", path=path)


def test_network_switch_off_blocks_retrieval_but_not_separately_authorized_offline_use(
    tmp_path,
):
    path = make_config(
        tmp_path,
        status="DOWNSTREAM_USE_APPROVED",
        enabled=False,
        activity_permissions=permissions(
            discovery=True,
            collection_retention=True,
            canonical_ingestion=True,
            analytics=True,
            training=True,
            prediction=True,
        ),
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


def test_held_and_rejected_sources_fail_closed_for_collection_and_downstream_use(
    tmp_path,
):
    for status in ("HELD", "REJECTED"):
        path = make_config(
            tmp_path,
            status=status,
            activity_permissions=permissions(
                discovery=True,
                technical_evaluation=True,
                quarantine_collection=True,
                collection_retention=True,
                canonical_ingestion=True,
                analytics=True,
                training=True,
                evaluation=True,
                prediction=True,
            ),
        )
        assert operation_is_allowed("example", "discovery", path=path)
        assert not operation_is_allowed("example", "qualification", path=path)
        assert not operation_is_allowed("example", "collection", path=path)
        assert not operation_is_allowed("example", "canonical_ingestion", path=path)
        assert not operation_is_allowed("example", "training", path=path)
        assert not operation_is_allowed("example", "prediction", path=path)


def test_redistribution_and_commercial_use_are_separate_permissions(tmp_path):
    path = make_config(
        tmp_path,
        status="DOWNSTREAM_USE_APPROVED",
        activity_permissions=permissions(
            discovery=True,
            prediction=True,
            redistribution=False,
            commercial_use=False,
        ),
    )
    assert operation_is_allowed("example", "prediction", path=path)
    assert not operation_is_allowed("example", "redistribution", path=path)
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


def test_registry_public_sources_do_not_receive_blanket_downstream_permissions():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    payload = json.loads(controls.read_text(encoding="utf-8"))
    for source_id in (
        "datasportsapi", "highlightly", "open-matchday", "statsbomb",
        "sportsevents24", "espn", "fpl", "strikerapi",
        "openplay_event_dataset", "xgtables_understat_archive",
    ):
        source = payload["sources"][source_id]
        assert source["status"] == "QUARANTINE_ONLY"
        assert source["activity_permissions"]["training"] is False
        assert source["activity_permissions"]["prediction"] is False
        assert source["activity_permissions"]["canonical_ingestion"] is False
        assert source["activity_permissions"]["collection_retention"] is False
        assert not operation_is_allowed(source_id, "training", path=controls)
        assert not operation_is_allowed(source_id, "prediction", path=controls)


def test_football_data_and_football_charts_allow_bounded_quarantine_collection_only():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    for source_id in ("football-data-org", "football-charts-free-api"):
        source = json.loads(controls.read_text(encoding="utf-8"))["sources"][source_id]
        assert source["status"] == "QUARANTINE_ONLY"
        assert source["activity_permissions"]["quarantine_collection"] is True
        assert operation_is_allowed(source_id, "qualification", path=controls)
        assert operation_is_allowed(source_id, "quarantine_collection", path=controls)
        assert operation_is_allowed(source_id, "quarantine_retention", path=controls)
        for operation in (
            "collection", "canonical_ingestion", "analytics", "training",
            "evaluation", "prediction", "redistribution", "commercial_use",
        ):
            assert not operation_is_allowed(source_id, operation, path=controls)


def test_datasportsapi_and_highlightly_cannot_collect_new_quarantine_observations():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    for source_id in ("datasportsapi", "highlightly"):
        assert not operation_is_allowed(source_id, "qualification", path=controls)
        assert not operation_is_allowed(source_id, "quarantine_collection", path=controls)
        assert operation_is_allowed(source_id, "quarantine_retention", path=controls)


def test_openligadb_has_odbl_scope_and_model_use_permission():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    source = json.loads(controls.read_text(encoding="utf-8"))["sources"]["openligadb"]
    assert source["status"] == "DOWNSTREAM_USE_APPROVED"
    assert source["rights_status"].startswith("ODBL_1_0")
    assert source["activity_permissions"]["prediction"] is True
    assert "fair-use" in source["approved_use_scope"]
    assert "share-alike" in source["approved_use_scope"]
    assert operation_is_allowed("openligadb", "prediction", path=controls)


def test_open_matchday_is_quarantine_only_until_source_rights_are_reviewed():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    source = json.loads(controls.read_text(encoding="utf-8"))["sources"]["open-matchday"]
    assert source["status"] == "QUARANTINE_ONLY"
    assert source["activity_permissions"]["quarantine_retention"] is True
    assert source["activity_permissions"]["quarantine_collection"] is False
    assert operation_is_allowed("open-matchday", "quarantine_retention", path=controls)
    assert not operation_is_allowed("open-matchday", "quarantine_collection", path=controls)
    assert not operation_is_allowed("open-matchday", "canonical_ingestion", path=controls)
    assert not operation_is_allowed("open-matchday", "training", path=controls)


def test_fpl_is_not_a_new_collection_source_until_rights_review():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    assert operation_is_allowed("fpl", "quarantine_retention", path=controls)
    assert not operation_is_allowed("fpl", "qualification", path=controls)
    assert not operation_is_allowed("fpl", "collection", path=controls)
    assert not operation_is_allowed("fpl", "training", path=controls)
    assert not operation_is_allowed("fpl", "prediction", path=controls)


def test_cc0_quarantined_football_txt_retains_existing_data_but_does_not_collect_new_data():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    source = json.loads(controls.read_text(encoding="utf-8"))["sources"]["openfootball_football_txt"]
    assert source["status"] == "QUARANTINE_ONLY"
    assert source["rights_status"] == "CC0_1_0_REPOSITORY_LICENSE_VERIFIED_PER_ENTRY"
    assert operation_is_allowed("openfootball_football_txt", "quarantine_retention", path=controls)
    assert not operation_is_allowed("openfootball_football_txt", "qualification", path=controls)
    assert not operation_is_allowed("openfootball_football_txt", "canonical_ingestion", path=controls)


def test_registry_does_not_encode_public_access_as_blanket_permission():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    text = controls.read_text(encoding="utf-8")
    assert "Public accessibility = blanket permission" not in text
    assert "Activity-permission and model_readiness flags are informational, not private-use gates." not in text
    payload = json.loads(text)
    for source in payload["sources"].values():
        assert "quarantine_collection" in source["activity_permissions"]
        assert "Public accessibility = blanket permission" not in source["approved_use_scope"]
