from pathlib import Path


def test_open_matchday_workflow_is_twice_weekly_and_quarantine_only():
    workflow = Path(".github/workflows/collect-open-matchday-quarantine.yml").read_text(
        encoding="utf-8"
    )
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
    assert "steps.source_gate.outputs.enabled == 'true'" in workflow
    assert 'operation_is_allowed("open-matchday", "quarantine_collection")' in workflow
    assert 'Open-matchday quarantine collection is not enabled; no fixture CSV requests were sent.' in workflow
    assert "fixture_change_report.json" in workflow
