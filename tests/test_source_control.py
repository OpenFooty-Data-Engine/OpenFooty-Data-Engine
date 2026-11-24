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
                "public_access_verified": True,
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


def test_unverified_public_access_blocks_private_use_but_not_discovery(tmp_path):
    path = make_config(tmp_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["public_access_verified"] = False
    path.write_text(json.dumps(payload), encoding="utf-8")

    assert operation_is_allowed("example", "qualification", path=path)
    assert not operation_is_allowed("example", "collection", path=path)
    assert not operation_is_allowed("example", "training", path=path)
    with pytest.raises(SourceControlError, match="not verified as publicly accessible"):
        require_source_operation("example", "collection", path=path)


def test_unknown_operation_fails_closed(tmp_path):
    path = make_config(tmp_path)
    assert not operation_is_allowed("example", "made_up_operation", path=path)
    with pytest.raises(SourceControlError, match="Unsupported source operation"):
        require_source_operation("example", "made_up_operation", path=path)


def test_manual_switch_off_blocks_every_operation(tmp_path):
    path = make_config(tmp_path)
    set_source_enabled("example", False, path=path)
    assert not operation_is_allowed("example", "collection", path=path)
    with pytest.raises(SourceControlError, match="is OFF"):
        require_source_operation("example", "collection", path=path)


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
def test_model_operations_require_data_readiness_not_source_permission(tmp_path, operation):
    path = make_config(tmp_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["status"] = "QUARANTINE_ONLY"
    payload["sources"]["example"]["model_readiness"][operation] = False
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert not operation_is_allowed("example", operation, path=path)
    with pytest.raises(SourceControlError, match="Model Data Readiness Gate passes"):
        require_source_operation("example", operation, path=path)

    payload["sources"]["example"]["model_readiness"][operation] = True
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert operation_is_allowed("example", operation, path=path)
    require_source_operation("example", operation, path=path)


def test_all_current_sources_start_with_model_operations_disabled():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    payload = json.loads(controls.read_text(encoding="utf-8"))
    for source in payload["sources"].values():
        assert source["model_readiness"] == {"training": False, "prediction": False}
        assert isinstance(source["public_access_verified"], bool)
        assert "allowed_operations" not in source

def test_canonical_production_ingestion_does_not_depend_on_lifecycle_label(tmp_path):
    path = make_config(tmp_path)
    assert operation_is_allowed("example", "canonical_ingestion", path=path)
    require_source_operation("example", "canonical_ingestion", path=path)


def test_current_public_access_classification_is_explicit():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    payload = json.loads(controls.read_text(encoding="utf-8"))
    public_sources = {
        "11footy", "openligadb", "statsbomb", "football-data-co-uk", "open-matchday",
        "openfootball", "uefa", "voetbalinbelgie", "rfef_segunda", "lega_b_serie_b",
        "lfp_ligue_2", "saudi_pro_league", "caf_afcon_2027", "thesportsdb",
        "sportsevents24", "espn", "spl-fantasy-mirror",
    }
    for source_id, source in payload["sources"].items():
        assert source["public_access_verified"] is (source_id in public_sources)
