from pathlib import Path


def test_baseline_seed_workflow_uses_retained_artifact_without_provider_requests():
    workflow = Path(
        ".github/workflows/seed-open-matchday-snapshot-baseline.yml"
    ).read_text(encoding="utf-8")
    assert "workflow_dispatch:" in workflow
    assert "  push:" in workflow
    assert ".github/workflows/seed-open-matchday-snapshot-baseline.yml" in workflow
    assert "artifact-ids: 14826163565" in workflow
    assert "run-id: 45192774626" in workflow
    assert "actions: read" in workflow
    assert "openfooty.seed_open_matchday_snapshot" in workflow
    assert "find .cache/openmatchday_seed -type f -name fixtures.json" in workflow
    assert "openmatchday-snapshot-seed-2026-11-23" in workflow
    assert "football-data.co.uk" not in workflow
    assert "open-matchday/master/data/" not in workflow
