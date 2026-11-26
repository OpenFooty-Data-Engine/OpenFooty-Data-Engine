from pathlib import Path


def test_espn_previous_snapshot_download_uses_attempt_suffixed_artifact():
    workflow = Path(".github/workflows/layer4-espn-fixture-quarantine.yml").read_text(
        encoding="utf-8"
    )

    assert 'select(.event == "schedule")' in workflow
    assert "actions/runs/$PREVIOUS_RUN_ID/artifacts?per_page=100" in workflow
    assert 'startswith("espn-layer4-fixtures-")' in workflow
    assert 'gh run download "$PREVIOUS_RUN_ID" --name "$PREVIOUS_ARTIFACT_NAME"' in workflow
    assert 'gh run download "$PREVIOUS_RUN_ID" --name "espn-layer4-fixtures-$PREVIOUS_RUN_ID"' not in workflow


def test_openfootball_snapshot_cache_is_explicitly_saved_after_successful_diff():
    workflow = Path(".github/workflows/collect-football-data.yml").read_text(
        encoding="utf-8"
    )
    restore = workflow.index("- name: Restore OpenFootball fixture snapshot baseline cache")
    compare = workflow.index("- name: Compare retained OpenFootball fixture snapshot")
    save = workflow.index("- name: Save updated OpenFootball fixture snapshot baseline cache")
    skip = workflow.index("- name: Record OpenFootball collection skip", save)

    assert restore < compare < save < skip
    restore_block = workflow[restore:compare]
    save_block = workflow[save:skip]
    assert "uses: actions/cache/restore@v4" in restore_block
    assert "uses: actions/cache@v4" not in restore_block
    assert "uses: actions/cache/save@v4" in save_block
    assert "steps.openfootball_diff.outcome == 'success'" in save_block
    assert "openfootball-fixture-state-${{ github.run_id }}" in save_block
