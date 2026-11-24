from pathlib import Path


def test_open_matchday_workflow_is_held_off_and_never_uploads_disabled_artifacts():
    workflow = Path(".github/workflows/collect-open-matchday-quarantine.yml").read_text(encoding="utf-8")
    collector = Path("src/openfooty/open_matchday_quarantine.py").read_text(encoding="utf-8")
    assert 'cron: "40 22 * * 0"' in workflow
    assert 'cron: "40 22 * * 3"' in workflow
    assert "--max-runs-per-week 2" in workflow
    assert "openfooty.open_matchday_quarantine" in workflow
    assert "source_control.require_source_operation(" in collector
    assert 'SOURCE_ID, "quarantine_collection"' in collector
    assert "workflow_dispatch:" in workflow
    assert "  push:" not in workflow
    assert "retention-days: 30" in workflow
    assert "openfooty.open_matchday_snapshot_diff" in workflow
    assert "openmatchday-snapshot-" in workflow
    assert "Check source-control gate before any collection request" in workflow
    assert "operation_is_allowed(\"open-matchday\", \"quarantine_collection\")" in workflow
    assert "steps.source_gate.outputs.enabled == 'true'" in workflow
    assert "if: always() && steps.source_gate.outputs.enabled == 'true'" in workflow


def test_repository_open_matchday_control_is_held_and_off():
    from openfooty.source_control import operation_is_allowed, source_status

    state = source_status("open-matchday")
    assert state["status"] == "HELD"
    assert state["enabled"] is False
    assert operation_is_allowed("open-matchday", "quarantine_collection") is False
