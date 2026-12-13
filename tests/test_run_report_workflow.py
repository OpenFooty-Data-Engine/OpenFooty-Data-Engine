from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "collect-football-data.yml"


def test_durable_report_publication_uses_values_from_current_step_process():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    start = workflow.index("      - name: Publish durable run diagnostics")
    end = workflow.index("      - name: Upload machine-readable", start)
    publication_step = workflow[start:end]

    # GitHub step outputs are only available to subsequent steps, not the
    # shell commands later in the same step that creates those outputs.
    assert "steps.run_report_publication.outputs." not in publication_step
    assert 'report_id="$GITHUB_RUN_ID"' in publication_step
    assert 'report_dir="diagnostics/runs/$report_date"' in publication_step
    assert "run report ID does not match GitHub run ID" in publication_step
    assert 'cp "publication/$report_dir/run_$report_id.json"' in publication_step
    assert 'cp "publication/$report_dir/run_$report_id.md"' in publication_step



def test_openfootball_promotion_runs_after_quarantine_collection_and_is_reported():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    collect = workflow.index("      - name: Collect configured OpenFootball competitions")
    promote = workflow.index(
        "      - name: Promote integrity-validated OpenFootball observations to canonical datasets"
    )
    compare = workflow.index("      - name: Compare retained OpenFootball fixture snapshot")
    assert collect < promote < compare
    promotion_step = workflow[promote:compare]
    assert "steps.collect_openfootball.outcome == 'success'" in promotion_step
    assert "openfooty promote-staged-openfootball" in promotion_step
    assert "openfootball_promotion_report.json" in promotion_step
    assert "OPENFOOTBALL_PROMOTION_OUTCOME: ${{ steps.promote_openfootball.outcome }}" in workflow
