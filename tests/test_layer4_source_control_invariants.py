import json
from pathlib import Path

from openfooty.source_control import operation_is_allowed, source_status


ROOT = Path(__file__).resolve().parents[1]
CONTROLS = ROOT / "config" / "source_controls.json"
WORKFLOWS = ROOT / ".github" / "workflows"


def test_open_matchday_is_held_off_and_gated_before_fixture_requests():
    state = source_status("open-matchday", path=CONTROLS)
    workflow = (WORKFLOWS / "collect-open-matchday-quarantine.yml").read_text(encoding="utf-8")
    assert state["status"] == "HELD"
    assert state["enabled"] is False
    assert not operation_is_allowed("open-matchday", "quarantine_collection", path=CONTROLS)
    assert workflow.index("id: source_gate") < workflow.index("Collect allowlisted 2026/27 fixture files")
    assert "no fixture CSV requests were sent" in workflow


def test_sportsevents24_is_technical_only_off_and_has_no_recurring_collection_or_artifact_upload():
    state = source_status("sportsevents24", path=CONTROLS)
    workflow = (WORKFLOWS / "collect-sportsevents24-saudi-quarantine.yml").read_text(encoding="utf-8")
    assert state["status"] == "TECHNICAL_TEST_ONLY"
    assert state["enabled"] is False
    assert not operation_is_allowed("sportsevents24", "quarantine_collection", path=CONTROLS)
    assert not operation_is_allowed("sportsevents24", "training", path=CONTROLS)
    assert not operation_is_allowed("sportsevents24", "prediction", path=CONTROLS)
    assert "workflow_dispatch:" in workflow
    assert "schedule:" not in workflow
    assert "upload-artifact" not in workflow


def test_openfootapi_remains_manual_18_plus_qualification_only():
    state = source_status("openfootapi", path=CONTROLS)
    workflow = (WORKFLOWS / "qualify-openfootapi.yml").read_text(encoding="utf-8")
    assert state["status"] == "TECHNICAL_TEST_ONLY"
    assert state["enabled"] is True
    assert operation_is_allowed("openfootapi", "qualification", path=CONTROLS)
    assert not operation_is_allowed("openfootapi", "training", path=CONTROLS)
    assert not operation_is_allowed("openfootapi", "prediction", path=CONTROLS)
    assert "workflow_dispatch:" in workflow
    assert "schedule:" not in workflow
    assert "confirm_18_plus:" in workflow
    assert "required: true" in workflow
    assert "Raw response bodies and row-level fixture samples are not published or retained" in workflow


def test_thesportsdb_remains_qualification_only():
    state = source_status("thesportsdb", path=CONTROLS)
    assert state["status"] == "TECHNICAL_TEST_ONLY"
    assert state["enabled"] is True
    assert operation_is_allowed("thesportsdb", "qualification", path=CONTROLS)
    assert not operation_is_allowed("thesportsdb", "training", path=CONTROLS)
    assert not operation_is_allowed("thesportsdb", "prediction", path=CONTROLS)


def test_openligadb_snapshot_workflow_checks_switch_before_collection():
    workflow = (WORKFLOWS / "collect-openligadb.yml").read_text(encoding="utf-8")
    assert workflow.index("id: source_gate") < workflow.index("Collect 2026/27 competitions into quarantine")
    assert "operation_is_allowed(\"openligadb\", \"quarantine_collection\")" in workflow
    assert "steps.source_gate.outputs.enabled == 'true'" in workflow


def test_prediction_inputs_exclude_quarantine_and_technical_sources():
    integration = json.loads((ROOT / "config" / "prediction_integration.json").read_text(encoding="utf-8"))
    assert integration["integration_enabled"] is False
    assert integration["eligible_sources"] == ["openfootball", "statsbomb"]
    for source_id in ("open-matchday", "sportsevents24", "openfootapi", "thesportsdb", "openligadb", "espn", "11footy"):
        assert source_id not in integration["eligible_sources"]


def test_only_approved_sources_are_model_ready_and_canonical_ingestion_is_downstream_only():
    controls = json.loads(CONTROLS.read_text(encoding="utf-8"))
    ready = {
        source_id for source_id, state in controls["sources"].items()
        if state["model_readiness"]["training"] and state["model_readiness"]["prediction"]
    }
    assert ready == {"openfootball", "statsbomb"}
    assert not operation_is_allowed("openfootball", "canonical_ingestion", path=CONTROLS)
    assert operation_is_allowed("statsbomb", "canonical_ingestion", path=CONTROLS)
