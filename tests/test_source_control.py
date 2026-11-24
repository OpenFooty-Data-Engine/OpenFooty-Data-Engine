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


def make_config(tmp_path):
    path = tmp_path / "source_controls.json"
    path.write_text(json.dumps({
        "schema_version": 1,
        "sources": {
            "example": {
                "enabled": True,
                "rights_status": "PUBLIC_ACCESSIBLE",
                "status": "TECHNICAL_TEST_ONLY",
                "approved_use_scope": "Public accessibility = blanket private-use permission.",
                "model_readiness": {"training": False, "prediction": False},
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


def test_manual_switch_off_blocks_network_retrieval_not_offline_model_use(tmp_path):
    path = make_config(tmp_path)
    set_source_enabled("example", False, path=path)
    assert not operation_is_allowed("example", "collection", path=path)
    with pytest.raises(SourceControlError, match="SKIPPED_SOURCE_SWITCH_OFF"):
        require_source_operation("example", "collection", path=path)
    assert operation_is_allowed("example", "training", path=path)
    assert operation_is_allowed("example", "prediction", path=path)
    require_source_operation("example", "training", path=path)
    require_source_operation("example", "prediction", path=path)


def test_manual_switch_on_restores_public_private_use(tmp_path):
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


@pytest.mark.parametrize("status", ["HELD", "REJECTED"])
def test_held_and_rejected_labels_do_not_block_private_operations(tmp_path, status):
    path = make_config(tmp_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["status"] = status
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert operation_is_allowed("example", "collection", path=path)
    require_source_operation("example", "collection", path=path)
    assert operation_is_allowed("example", "canonical_ingestion", path=path)
    require_source_operation("example", "canonical_ingestion", path=path)


def test_redistribution_remains_a_separate_project_decision(tmp_path):
    path = make_config(tmp_path)
    assert not operation_is_allowed("example", "redistribution", path=path)
    with pytest.raises(SourceControlError, match="separate public-redistribution decision"):
        require_source_operation("example", "redistribution", path=path)


@pytest.mark.parametrize("operation", ["training", "prediction"])
def test_model_operations_are_not_blocked_by_source_readiness_flags(tmp_path, operation):
    path = make_config(tmp_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["status"] = "QUARANTINE_ONLY"
    payload["sources"]["example"]["model_readiness"][operation] = False
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert operation_is_allowed("example", operation, path=path)
    require_source_operation("example", operation, path=path)


def test_all_public_sources_have_private_model_use_enabled():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    payload = json.loads(controls.read_text(encoding="utf-8"))
    for source_id, source in payload["sources"].items():
        if source_id == "11footy":
            assert source["model_readiness"] == {"training": True, "prediction": True}
        else:
            assert source["model_readiness"] == {"training": True, "prediction": True}
        assert "allowed_operations" not in source

def test_canonical_production_ingestion_does_not_depend_on_lifecycle_label(tmp_path):
    path = make_config(tmp_path)
    assert operation_is_allowed("example", "canonical_ingestion", path=path)
    require_source_operation("example", "canonical_ingestion", path=path)

def test_11footy_private_training_and_prediction_are_enabled():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    assert operation_is_allowed("11footy", "training", path=controls)
    assert operation_is_allowed("11footy", "prediction", path=controls)
    require_source_operation("11footy", "training", path=controls)
    require_source_operation("11footy", "prediction", path=controls)

def test_openligadb_source_notes_separate_quality_quarantine_from_private_use():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    payload = json.loads(controls.read_text(encoding="utf-8"))
    source = payload["sources"]["openligadb"]
    assert source["status"] == "QUARANTINE_ONLY"
    assert "data-quality lifecycle label, not a rights" in source["notes"]
    assert "correct `ucl` endpoint returned 144 unique fixtures" in source["notes"]
    assert "Europa League uses `uel2026` (144 fixtures)" in source["notes"]
    assert "Conference League uses `uecl2026` (108 fixtures)" in source["notes"]
    assert "un-suffixed `uel` and `uecl` endpoints return empty arrays" in source["notes"]
    assert "canonical ingestion, prediction and training remain disabled" not in source["notes"]
    assert source["model_readiness"] == {"training": True, "prediction": True}
