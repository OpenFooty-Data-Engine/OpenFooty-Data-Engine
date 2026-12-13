from pathlib import Path


WORKFLOW = Path(".github/workflows/agent-evidence-review.yml")


def test_evidence_handoff_uses_exact_pr_number_and_skips_stale_prs():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    assert "TARGET_PR_NUMBER: ${{ steps.review.outputs.pr_number }}" in workflow
    assert "github.rest.pulls.get" in workflow
    assert "pr.state !== \"open\"" in workflow
    assert "pr.head?.sha !== sha" in workflow
    assert "PR closed or advanced during auditor wait" in workflow
    assert "Expected exactly one open same-repository PR for this SHA" not in workflow


def test_not_ready_evidence_is_valid_and_never_dispatches_merge_gate():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    assert "if (!readyStatus)" in workflow
    assert "merge gate was not dispatched" in workflow
    assert "Evidence packet is valid but NOT READY" in workflow
