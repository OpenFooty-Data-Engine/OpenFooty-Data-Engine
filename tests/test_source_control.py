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
                "allowed_operations": ["qualification"],
                "rights_status": "HOLD",
                "status": "TECHNICAL_TEST_ONLY",
                "approved_use_scope": "qualification only",
                "model_readiness": {"training": False, "prediction": False},
            }
        },
    }))
    return path


def test_enabled_source_allows_only_listed_operation(tmp_path):
    path = make_config(tmp_path)
    assert operation_is_allowed("example", "qualification", path=path)
    assert not operation_is_allowed("example", "collection", path=path)
    require_source_operation("example", "qualification", path=path)
    with pytest.raises(SourceControlError, match="does not permit operation"):
        require_source_operation("example", "collection", path=path)


def test_manual_switch_off_blocks_even_allowed_operation(tmp_path):
    path = make_config(tmp_path)
    state = set_source_enabled("example", False, path=path)
    assert state["enabled"] is False
    with pytest.raises(SourceControlError, match="is OFF"):
        require_source_operation("example", "qualification", path=path)


def test_manual_switch_on_restores_configured_operations(tmp_path):
    path = make_config(tmp_path)
    set_source_enabled("example", False, path=path)
    state = set_source_enabled("example", True, path=path)
    assert state["enabled"] is True
    require_source_operation("example", "qualification", path=path)



def test_global_master_switch_preserves_individual_source_switches(tmp_path):
    path = make_config(tmp_path)
    set_global_source_enabled(False, path=path)
    disabled = json.loads(path.read_text(encoding="utf-8"))
    assert disabled["sources"]["example"]["enabled"] is True
    assert source_status("example", path=path)["enabled"] is False

    set_global_source_enabled(True, path=path)
    restored = json.loads(path.read_text(encoding="utf-8"))
    assert restored["sources"]["example"]["enabled"] is True
    assert source_status("example", path=path)["enabled"] is True


def test_unknown_source_fails_closed(tmp_path):
    path = make_config(tmp_path)
    with pytest.raises(KeyError, match="Unknown source"):
        source_status("missing", path=path)


def test_openligadb_quarantine_collection_is_allowed_while_reconciliation_stays_blocked():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"

    assert operation_is_allowed("openligadb", "quarantine_collection", path=controls)
    assert not operation_is_allowed("openligadb", "collection", path=controls)
    assert not operation_is_allowed("openligadb", "reconciliation", path=controls)
    require_source_operation("openligadb", "quarantine_collection", path=controls)
    with pytest.raises(SourceControlError, match="not allowed"):
        require_source_operation("openligadb", "reconciliation", path=controls)


def test_invalid_source_status_fails_closed(tmp_path):
    path = make_config(tmp_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["status"] = "UNRESTRICTED"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="Invalid or missing source status"):
        source_status("example", path=path)


def test_missing_source_status_fails_closed(tmp_path):
    path = make_config(tmp_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    del payload["sources"]["example"]["status"]
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="Invalid or missing source status"):
        source_status("example", path=path)


def test_quarantine_status_blocks_general_collection_even_if_listed(tmp_path):
    path = make_config(tmp_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["status"] = "QUARANTINE_ONLY"
    payload["sources"]["example"]["allowed_operations"] = ["qualification", "collection", "quarantine_collection"]
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert operation_is_allowed("example", "quarantine_collection", path=path)
    assert not operation_is_allowed("example", "collection", path=path)
    with pytest.raises(SourceControlError, match="status 'QUARANTINE_ONLY'"):
        require_source_operation("example", "collection", path=path)


def test_technical_test_status_blocks_collection_even_if_listed(tmp_path):
    path = make_config(tmp_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["allowed_operations"] = ["qualification", "collection"]
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert not operation_is_allowed("example", "collection", path=path)


@pytest.mark.parametrize("status", ["HELD", "REJECTED"])
def test_held_and_rejected_sources_block_every_operation(tmp_path, status):
    path = make_config(tmp_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["status"] = status
    payload["sources"]["example"]["allowed_operations"] = ["qualification", "collection", "prediction"]
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert not operation_is_allowed("example", "qualification", path=path)
    assert not operation_is_allowed("example", "prediction", path=path)


def test_downstream_use_requires_status_and_explicit_operation_allowlist(tmp_path):
    path = make_config(tmp_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["status"] = "DOWNSTREAM_USE_APPROVED"
    payload["sources"]["example"]["allowed_operations"] = ["qualification", "analytics"]
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert operation_is_allowed("example", "analytics", path=path)
    assert not operation_is_allowed("example", "prediction", path=path)
    with pytest.raises(SourceControlError, match="not allowed"):
        require_source_operation("example", "prediction", path=path)


@pytest.mark.parametrize(
    ("source_id", "operation", "expected_allowed"),
    [
        ("rfef_segunda", "discovery", True),
        ("rfef_segunda", "qualification", False),
        ("rfef_segunda", "quarantine_collection", False),
        ("rfef_segunda", "collection", False),
        ("lega_b_serie_b", "discovery", False),
        ("lega_b_serie_b", "collection", False),
        ("lfp_ligue_2", "quarantine_collection", False),
        ("lfp_ligue_2", "training", False),
        ("saudi_pro_league", "qualification", False),
        ("saudi_pro_league", "collection", False),
        ("caf_afcon_2027", "discovery", True),
        ("caf_afcon_2027", "qualification", False),
        ("caf_afcon_2027", "prediction", False),
    ],
)
def test_current_season_gap_sources_remain_fail_closed(source_id, operation, expected_allowed):
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    assert operation_is_allowed(source_id, operation, path=controls) is expected_allowed
    if expected_allowed:
        require_source_operation(source_id, operation, path=controls)
    else:
        with pytest.raises(SourceControlError):
            require_source_operation(source_id, operation, path=controls)


def test_football_data_second_division_candidate_remains_manual_research_only():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    assert operation_is_allowed("football-data-co-uk", "qualification", path=controls)
    assert operation_is_allowed("football-data-co-uk", "permission_followup", path=controls)
    for operation in ("quarantine_collection", "collection", "training", "prediction"):
        assert not operation_is_allowed("football-data-co-uk", operation, path=controls)
        with pytest.raises(SourceControlError):
            require_source_operation("football-data-co-uk", operation, path=controls)


def test_espn_switch_allows_only_qualification_and_quarantine_collection():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"

    assert operation_is_allowed("espn", "qualification", path=controls)
    assert operation_is_allowed("espn", "quarantine_collection", path=controls)
    assert not operation_is_allowed("espn", "collection", path=controls)
    assert not operation_is_allowed("espn", "canonical_ingestion", path=controls)
    assert not operation_is_allowed("espn", "prediction", path=controls)
    require_source_operation("espn", "quarantine_collection", path=controls)



@pytest.mark.parametrize("operation", ["training", "prediction"])
def test_public_quarantine_source_can_use_model_operations_when_explicitly_enabled(tmp_path, operation):
    path = make_config(tmp_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["status"] = "QUARANTINE_ONLY"
    payload["sources"]["example"]["allowed_operations"] = ["qualification", "quarantine_collection", operation]
    payload["sources"]["example"]["approved_use_scope"] = (
        "Private model use permitted after the Model Data Readiness Gate; no canonical ingestion or redistribution."
    )
    payload["sources"]["example"]["model_readiness"][operation] = True
    path.write_text(json.dumps(payload), encoding="utf-8")

    assert operation_is_allowed("example", operation, path=path)
    require_source_operation("example", operation, path=path)


@pytest.mark.parametrize("operation", ["training", "prediction"])
def test_quarantine_model_operations_still_require_explicit_allowlist(tmp_path, operation):
    path = make_config(tmp_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["status"] = "QUARANTINE_ONLY"
    payload["sources"]["example"]["allowed_operations"] = ["qualification", "quarantine_collection"]
    payload["sources"]["example"]["model_readiness"][operation] = True
    path.write_text(json.dumps(payload), encoding="utf-8")

    assert not operation_is_allowed("example", operation, path=path)
    with pytest.raises(SourceControlError, match="not allowed"):
        require_source_operation("example", operation, path=path)


def test_current_quarantine_sources_are_not_model_enabled_until_readiness_passes():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    for source_id in ("openligadb", "open-matchday", "sportsevents24", "spl-fantasy-mirror", "espn"):
        assert not operation_is_allowed(source_id, "training", path=controls)
        assert not operation_is_allowed(source_id, "prediction", path=controls)



@pytest.mark.parametrize("operation", ["training", "prediction"])
def test_model_operation_requires_readiness_flag_even_when_allowlisted(tmp_path, operation):
    path = make_config(tmp_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["example"]["status"] = "QUARANTINE_ONLY"
    payload["sources"]["example"]["allowed_operations"] = ["qualification", "quarantine_collection", operation]
    payload["sources"]["example"]["model_readiness"][operation] = False
    path.write_text(json.dumps(payload), encoding="utf-8")

    assert not operation_is_allowed("example", operation, path=path)
    with pytest.raises(SourceControlError, match="Model Data Readiness Gate passes"):
        require_source_operation("example", operation, path=path)


def test_all_current_sources_start_with_model_operations_disabled():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    payload = json.loads(controls.read_text(encoding="utf-8"))
    for source in payload["sources"].values():
        assert source["model_readiness"] == {"training": False, "prediction": False}


def test_layer4_restricted_sources_have_only_the_explicit_qualification_scope():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    payload = json.loads(controls.read_text(encoding="utf-8"))
    for source_id in ("sportsevents24", "openfootapi", "thesportsdb", "11footy"):
        source = payload["sources"][source_id]
        assert source["status"] == "TECHNICAL_TEST_ONLY"
        assert source["allowed_operations"] == ["qualification"]
        assert source["model_readiness"]["training"] is False
        assert source["model_readiness"]["prediction"] is False
    assert operation_is_allowed("openfootapi", "qualification", path=controls)
    assert not operation_is_allowed("sportsevents24", "quarantine_collection", path=controls)
    assert not operation_is_allowed("openfootapi", "training", path=controls)


def test_open_matchday_is_held_off_and_cannot_be_called():
    from pathlib import Path

    controls = Path(__file__).resolve().parents[1] / "config" / "source_controls.json"
    payload = json.loads(controls.read_text(encoding="utf-8"))
    source = payload["sources"]["open-matchday"]
    assert source["enabled"] is False
    assert source["status"] == "HELD"
    assert source["allowed_operations"] == []
    assert not operation_is_allowed("open-matchday", "quarantine_collection", path=controls)
