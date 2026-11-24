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


def make_config(tmp_path, *, status="COLLECTION_APPROVED", enabled=True, training=True, prediction=True):
    path = tmp_path / "source_controls.json"
    path.write_text(json.dumps({
        "schema_version": 1,
        "global": {"enabled": True},
        "sources": {
            "example": {
                "enabled": enabled,
                "rights_status": "PUBLIC_ACCESSIBLE",
                "status": status,
                "approved_use_scope": "test fixture",
                "model_readiness": {"training": training, "prediction": prediction},
            }
        },
    }))
    return path


@pytest.mark.parametrize("operation", [
    "discovery", "qualification", "collection", "quarantine_collection",
    "analytics", "evaluation",
])
def test_public_source_does_not_need_per_operation_allowlist(tmp_path, operation):
    path = make_config(tmp_path)
    assert operation_is_allowed("example", operation, path=path)
    require_source_operation("example", operation, path=path)


def test_manual_switch_off_blocks_network_retrieval_not_approved_offline_model_use(tmp_path):
    path = make_config(tmp_path)
    set_source_enabled("example", False, path=path)
    assert not operation_is_allowed("example", "collection", path=path)
    with pytest.raises(SourceControlError, match="SKIPPED_SOURCE_SWITCH_OFF"):
        require_source_operation("example", "collection", path=path)
    assert operation_is_allowed("example", "training", path=path)
    assert operation_is_allowed("example", "prediction", path=path)
    require_source_operation("example", "training", path=path)
    require_source_operation("example", "prediction", path=path)


def test_manual_switch_on_restores_network_retrieval(tmp_path):
    path = make_config(tmp_path)
    set_source_enabled("example", False, path=path)
    state = set_source_enabled("example", True, path=path)
    assert state["enabled"] is True
    require_source_operation("example", "collection", path=path)


def test_global_master_switch_preserves_individual_source_switches(tmp_path):
    path = make_config(tmp_path)
    set_global_source_enabled(False, path=path)
    disabled = json.loads(path.read_text(encoding="utf-8"))
    assert disabled["sources"]["example"]["enabled"] is True
    assert source_status("example", path=path)["enabled"] is False
    set_global_source_enabled(True, path=path)
    assert source_status("example", path=path)["enabled"] is True


def test_unknown_source_fails_closed(tmp_path):
    path = make_config(tmp_path)
    with pytest.raises(KeyError, match="Unknown source"):
        source_status("missing", path=path)


@pytest.mark.parametrize("status", [
    "QUARANTINE_ONLY", "TECHNICAL_TEST_ONLY", "HELD", "REJECTED",
    "DISCOVERED", "ASSESSMENT_REQUIRED",
])
@pytest.mark.parametrize("operation", ["training", "prediction"])
def test_model_operations_block_nonapproved_source_status_even_if_flag_true(tmp_path, status, operation):
    path = make_config(tmp_path, status=status, training=True, prediction=True)
    assert not operation_is_allowed("example", operation, path=path)
    with pytest.raises(SourceControlError, match="model_readiness"):
        require_source_operation("example", operation, path=path)


@pytest.mark.parametrize("operation", ["training", "prediction"])
def test_model_operations_require_the_matching_readiness_flag(tmp_path, operation):
    flags = {"training": True, "prediction": True}
    flags[operation] = False
    path = make_config(tmp_path, status="COLLECTION_APPROVED",
                       training=flags["training"], prediction=flags["prediction"])
    assert not operation_is_allowed("example", operation, path=path)
    with pytest.raises(SourceControlError, match="model_readiness"):
        require_source_operation("example", operation, path=path)


def test_canonical_ingestion_requires_downstream_approval(tmp_path):
    path = make_config(tmp_path, status="COLLECTION_APPROVED")
    assert not operation_is_allowed("example", "canonical_ingestion", path=path)
    with pytest.raises(SourceControlError, match="DOWNSTREAM_USE_APPROVED"):
        require_source_operation("example", "canonical_ingestion", path=path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["status"] = "DOWNSTREAM_USE_APPROVED"
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert operation_is_allowed("example", "canonical_ingestion", path=path)
    require_source_operation("example", "canonical_ingestion", path=path)


def test_redistribution_remains_a_separate_project_decision(tmp_path):
    path = make_config(tmp_path, status="COLLECTION_APPROVED")
    assert not operation_is_allowed("example", "redistribution", path=path)
    with pytest.raises(SourceControlError, match="DOWNSTREAM_USE_APPROVED"):
        require_source_operation("example", "redistribution", path=path)


def test_layer4_source_holds_and_qualification_scopes_are_enforced():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    state = source_status("open-matchday", path=controls)
    assert state["enabled"] is False
    assert state["status"] == "HELD"
    assert not operation_is_allowed("open-matchday", "quarantine_collection", path=controls)

    state = source_status("sportsevents24", path=controls)
    assert state["enabled"] is False
    assert state["status"] == "TECHNICAL_TEST_ONLY"
    assert not operation_is_allowed("sportsevents24", "quarantine_collection", path=controls)
    assert not operation_is_allowed("sportsevents24", "training", path=controls)
    assert not operation_is_allowed("sportsevents24", "prediction", path=controls)

    state = source_status("openfootapi", path=controls)
    assert state["enabled"] is True
    assert state["status"] == "TECHNICAL_TEST_ONLY"
    assert operation_is_allowed("openfootapi", "qualification", path=controls)
    assert not operation_is_allowed("openfootapi", "training", path=controls)
    assert not operation_is_allowed("openfootapi", "prediction", path=controls)

    state = source_status("thesportsdb", path=controls)
    assert state["enabled"] is True
    assert operation_is_allowed("thesportsdb", "qualification", path=controls)
    assert not operation_is_allowed("thesportsdb", "training", path=controls)
    assert not operation_is_allowed("thesportsdb", "prediction", path=controls)

    assert not source_status("sportsapipro", path=controls)["enabled"]
    assert not source_status("spl-fantasy-mirror", path=controls)["enabled"]
    assert operation_is_allowed("openfootball", "training", path=controls)
    assert operation_is_allowed("openfootball", "prediction", path=controls)
    assert operation_is_allowed("statsbomb", "training", path=controls)
    assert not operation_is_allowed("openligadb", "training", path=controls)
    assert not operation_is_allowed("espn", "prediction", path=controls)
