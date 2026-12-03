from pathlib import Path


WORKFLOW = Path(".github/workflows/agent-evidence-review.yml")


def test_evidence_handoff_resolves_pr_from_open_pr_list():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    assert "github.rest.pulls.list" in workflow
    assert '"GET /repos/{owner}/{repo}/commits/{ref}/pulls"' not in workflow
    assert "pr.head?.sha === sha" in workflow
    assert "pr.base?.repo?.full_name" in workflow
    assert "pr.head?.repo?.full_name" in workflow


def test_not_ready_evidence_is_valid_and_never_dispatches_merge_gate():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    assert "if (!readyStatus)" in workflow
    assert "merge gate was not dispatched" in workflow
    assert "Evidence packet is valid but NOT READY" in workflow
