from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "collect-football-data.yml"


def test_daily_provider_collectors_continue_independently():
    workflow = WORKFLOW.read_text(encoding="utf-8")

    # Both provider switches are evaluated before either provider is contacted.
    assert workflow.index("Enforce OpenLigaDB collection manual switch") < workflow.index(
        "Collect configured OpenFootball competitions"
    )
    assert workflow.index("Enforce OpenFootball source switch") < workflow.index(
        "Collect configured OpenFootball competitions"
    )

    # A failure in the first collector must not suppress the independent second collector.
    openligadb_step = workflow.split(
        "- name: Poll and collect OpenLigaDB provider observations", 1
    )[1].split("- name: Record OpenLigaDB collection skip", 1)[0]
    assert "if: always() && steps.openligadb_gate.outputs.enabled == 'true'" in openligadb_step

    # Disabled sources still produce explicit skip evidence even after an earlier step fails.
    assert (
        "if: always() && steps.openfootball_gate.outputs.enabled != 'true'"
        in workflow
    )
    assert (
        "if: always() && steps.openligadb_gate.outputs.enabled != 'true'"
        in workflow
    )


def test_openfootball_promotion_remains_success_gated():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    promotion = workflow.split(
        "- name: Promote integrity-validated OpenFootball observations", 1
    )[1].split("- name: Compare retained OpenFootball fixture snapshot", 1)[0]
    assert "steps.collect_openfootball.outcome == 'success'" in promotion


def test_run_diagnostics_still_execute_after_collection_failure():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    coverage = workflow.split(
        "- name: Build current-season provider coverage report", 1
    )[1].split("- name: Generate consolidated run diagnostics", 1)[0]
    diagnostics = workflow.split(
        "- name: Generate consolidated run diagnostics", 1
    )[1].split("- name: Publish durable run diagnostics", 1)[0]
    assert "if: always()" in coverage
    assert "if: always()" in diagnostics
