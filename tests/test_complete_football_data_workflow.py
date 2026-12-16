from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "complete-football-data.yml"


def test_completion_workflow_selects_a_preferred_model_and_bounds_items():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "GEMINI_MODEL: ${{ vars.GEMINI_MODEL || 'gemini-3.5-flash-lite' }}" in text
    assert "COMPLETION_MAX_ITEMS: ${{ github.event.inputs.max_items || '5' }}" in text
    assert "default: \"5\"" in text


def test_completion_workflow_records_and_fails_on_provider_wide_errors():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "completion_worker_errors.json" in text
    assert "Provider-wide investigation failure" in text
    assert 'result["summary"]["processed"] == len(errors)' in text
    assert 'result["summary"]["accepted"] == 0' in text


def test_completion_workflow_probes_grounding_before_investigation():
    text = WORKFLOW.read_text(encoding="utf-8")
    probe = text.index("Probe Gemini grounding entitlement")
    worker = text.index("Investigate queued fields with grounded Gemini")
    assert probe < worker
    assert "completion_grounding_probe.json" in text
    assert "BLOCKED_GROUNDING_QUOTA" in text
    assert "grounding=True" in text
    assert "steps.grounding_probe.outputs.status == 'READY'" in text
