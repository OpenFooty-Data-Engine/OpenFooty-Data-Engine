import json

import pytest

from openfooty.source_control import (
    SourceControlError,
    operation_is_allowed,
    require_source_operation,
    set_global_source_enabled,
    set_source_enabled,
    source_status,
)


def make_config(
    tmp_path,
    *,
    status="TECHNICAL_TEST_ONLY",
    enabled=True,
    training=False,
    prediction=False,
    canonical=False,
    redistribution=False,
):
    path = tmp_path / "source_controls.json"
    path.write_text(json.dumps({
        "schema_version": 1,
        "global": {"enabled": True},
        "sources": {
            "example": {
                "enabled": enabled,
                "rights_status": "TEST_SCOPE",
                "status": status,
                "approved_use_scope": "Test source scope.",
                "model_readiness": {"training": training, "prediction": prediction},
                "canonical_ingestion_authorized": canonical,
                "redistribution_authorized": redistribution,
            }
        },
    }), encoding="utf-8")
    return path


@pytest.mark.parametrize("operation", ["discovery", "qualification"])
def test_technical_test_only_allows_bounded_qualification_only(tmp_path, operation):
    path = make_config(tmp_path)
    assert operation_is_allowed("example", operation, path=path)
    require_source_operation("example", operation, path=path)


@pytest.mark.parametrize("operation", [
    "collection", "quarantine_collection", "live_probe", "refresh", "download",
    "reconciliation", "analytics", "canonical_ingestion", "training",
    "evaluation", "prediction", "redistribution",
])
def test_technical_test_only_blocks_retention_and_downstream_operations(tmp_path, operation):
    path = make_config(tmp_path)
    assert not operation_is_allowed("example", operation, path=path)
    with pytest.raises(SourceControlError):
        require_source_operation("example", operation, path=path)


def test_quarantine_only_allows_quarantine_collection_and_quality_analysis(tmp_path):
    path = make_config(tmp_path, status="QUARANTINE_ONLY", training=True, prediction=True)
    for operation in ("discovery", "qualification", "quarantine_collection", "analytics", "reconciliation"):
        assert operation_is_allowed("example", operation, path=path)
    for operation in ("collection", "canonical_ingestion", "training", "evaluation", "prediction"):
        assert not operation_is_allowed("example", operation, path=path)


def test_collection_approved_does_not_imply_canonical_or_model_use(tmp_path):
    path = make_config(tmp_path, status="COLLECTION_APPROVED", training=True, prediction=True)
    assert operation_is_allowed("example", "collection", path=path)
    assert operation_is_allowed("example", "quarantine_collection", path=path)
    assert not operation_is_allowed("example", "canonical_ingestion", path=path)
    assert not operation_is_allowed("example", "training", path=path)
    assert not operation_is_allowed("example", "prediction", path=path)


def test_downstream_use_requires_explicit_model_readiness(tmp_path):
    path = make_config(tmp_path, status="DOWNSTREAM_USE_APPROVED", training=True, prediction=False)
    assert operation_is_allowed("example", "training", path=path)
    assert operation_is_allowed("example", "evaluation", path=path)
    assert not operation_is_allowed("example", "prediction", path=path)
    with pytest.raises(SourceControlError, match="model_readiness.prediction"):
        require_source_operation("example", "prediction", path=path)


def test_canonical_ingestion_requires_a_separate_explicit_authorization(tmp_path):
    path = make_config(tmp_path, status="DOWNSTREAM_USE_APPROVED", canonical=False)
    assert not operation_is_allowed("example", "canonical_ingestion", path=path)
    with pytest.raises(SourceControlError, match="canonical_ingestion_authorized"):
        require_source_operation("example", "canonical_ingestion", path=path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["canonical_ingestion_authorized"] = True
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert operation_is_allowed("example", "canonical_ingestion", path=path)


def test_redistribution_requires_a_separate_explicit_authorization(tmp_path):
    path = make_config(tmp_path, status="DOWNSTREAM_USE_APPROVED", redistribution=False)
    assert not operation_is_allowed("example", "redistribution", path=path)
    with pytest.raises(SourceControlError, match="redistribution_authorized"):
        require_source_operation("example", "redistribution", path=path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["redistribution_authorized"] = True
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert operation_is_allowed("example", "redistribution", path=path)


@pytest.mark.parametrize("status", ["HELD", "REJECTED"])
def test_held_and_rejected_block_all_operations(tmp_path, status):
    path = make_config(tmp_path, status=status, training=True, prediction=True, canonical=True)
    for operation in ("discovery", "qualification", "collection", "quarantine_collection",
                      "analytics", "canonical_ingestion", "training", "prediction"):
        assert not operation_is_allowed("example", operation, path=path)


def test_source_switch_off_blocks_network_but_allows_quarantine_quality_review(tmp_path):
    path = make_config(tmp_path, status="QUARANTINE_ONLY", enabled=False)
    assert not operation_is_allowed("example", "quarantine_collection", path=path)
    with pytest.raises(SourceControlError, match="SKIPPED_SOURCE_SWITCH_OFF"):
        require_source_operation("example", "quarantine_collection", path=path)
    assert operation_is_allowed("example", "analytics", path=path)


def test_source_switch_off_does_not_override_approved_offline_training(tmp_path):
    path = make_config(tmp_path, status="DOWNSTREAM_USE_APPROVED", enabled=False, training=True)
    assert operation_is_allowed("example", "training", path=path)
    require_source_operation("example", "training", path=path)
    assert not operation_is_allowed("example", "collection", path=path)


def test_global_master_switch_preserves_individual_source_switches(tmp_path):
    path = make_config(tmp_path, status="COLLECTION_APPROVED")
    set_global_source_enabled(False, path=path)
    disabled = json.loads(path.read_text(encoding="utf-8"))
    assert disabled["sources"]["example"]["enabled"] is True
    assert source_status("example", path=path)["enabled"] is False
    set_global_source_enabled(True, path=path)
    assert source_status("example", path=path)["enabled"] is True


def test_manual_switch_cannot_enable_held_or_unqualified_sources(tmp_path):
    from openfooty.source_control import set_source_enabled

    path = make_config(tmp_path, status="HELD", enabled=False)
    with pytest.raises(SourceControlError, match="Cannot enable source"):
        set_source_enabled("example", True, path=path)

    path = make_config(tmp_path, status="DISCOVERED", enabled=False)
    with pytest.raises(SourceControlError, match="Cannot enable source"):
        set_source_enabled("example", True, path=path)


def test_unknown_source_fails_closed(tmp_path):
    path = make_config(tmp_path)
    with pytest.raises(KeyError, match="Unknown source"):
        source_status("missing", path=path)


def test_repository_layer4_source_controls_match_explicit_holds():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    assert source_status("open-matchday", path=controls)["status"] == "HELD"
    assert source_status("open-matchday", path=controls)["enabled"] is False
    assert not operation_is_allowed("open-matchday", "quarantine_collection", path=controls)

    sportsevents = source_status("sportsevents24", path=controls)
    assert sportsevents["status"] == "TECHNICAL_TEST_ONLY"
    assert sportsevents["enabled"] is False
    assert not operation_is_allowed("sportsevents24", "quarantine_collection", path=controls)

    for source_id in ("openfootapi", "thesportsdb"):
        state = source_status(source_id, path=controls)
        assert state["status"] == "TECHNICAL_TEST_ONLY"
        assert operation_is_allowed(source_id, "qualification", path=controls)
        assert not operation_is_allowed(source_id, "quarantine_collection", path=controls)
        assert not operation_is_allowed(source_id, "training", path=controls)
        assert not operation_is_allowed(source_id, "prediction", path=controls)

    assert not operation_is_allowed("11footy", "training", path=controls)
    assert not operation_is_allowed("11footy", "prediction", path=controls)
    assert not operation_is_allowed("openfootball", "prediction", path=controls)
    assert not operation_is_allowed("openligadb", "training", path=controls)
