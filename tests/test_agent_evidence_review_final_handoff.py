"""Regression coverage for Evidence Review handoff races."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.agent_roles import pr_review


class EvidenceReviewHandoffTests(unittest.TestCase):
    def _run_main(self, *, api_result, evidence_result=None, evidence_error=None, resolve_error=None):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "github-output.txt"
            env = {
                "ROLE_MODE": "evidence",
                "HEAD_SHA": "a" * 40,
                "PR_NUMBER": "" if resolve_error is not None else "123",
                "GITHUB_OUTPUT": str(output),
                "TRIGGER_WORKFLOW": "Tests",
                "AUDIT_CONCLUSION": "success",
            }
            with patch.dict(os.environ, env, clear=False):
                with patch.object(pr_review, "api", return_value=api_result):
                    if resolve_error is not None:
                        with patch.object(pr_review, "resolve_pr_number", side_effect=resolve_error):
                            pr_review.main()
                    elif evidence_error is not None:
                        with patch.object(pr_review, "evidence", side_effect=evidence_error):
                            pr_review.main()
                    else:
                        with patch.object(pr_review, "evidence", return_value=evidence_result):
                            pr_review.main()
            return output.read_text(encoding="utf-8")

    def test_closed_pr_before_review_is_a_clean_skip(self):
        output = self._run_main(api_result={"state": "closed"})
        self.assertIn("skip=true", output)
        self.assertIn("pr_number=123", output)
        self.assertNotIn("head_sha=", output)

    def test_pr_closed_during_review_is_a_clean_skip(self):
        output = self._run_main(
            api_result={"state": "open"},
            evidence_error=RuntimeError("PR is no longer open; refusing review"),
        )
        self.assertIn("skip=true", output)
        self.assertIn("pr_number=123", output)

    def test_no_open_pr_association_is_a_clean_skip(self):
        output = self._run_main(
            api_result={"state": "open"},
            resolve_error=RuntimeError("Expected exactly one open same-repository PR for the exact head SHA; found 0"),
        )
        self.assertIn("skip=true", output)
        self.assertNotIn("head_sha=", output)

    def test_open_pr_returns_exact_head_and_pr_number(self):
        expected_sha = "b" * 40
        output = self._run_main(api_result={"state": "open"}, evidence_result=expected_sha)
        self.assertIn("skip=false", output)
        self.assertIn("head_sha=" + expected_sha, output)
        self.assertIn("pr_number=123", output)

    def test_workflow_finalizer_uses_pr_number_and_skips_stale_handoffs(self):
        workflow = (
            Path(__file__).resolve().parents[1]
            / ".github"
            / "workflows"
            / "agent-evidence-review.yml"
        ).read_text(encoding="utf-8")
        expected_output = "TARGET_PR_NUMBER: " + chr(36) + "{{ steps.review.outputs.pr_number }}"
        self.assertIn(expected_output, workflow)
        self.assertIn("steps.review.outputs.skip != 'true'", workflow)
        self.assertIn("github.rest.pulls.get", workflow)
        self.assertIn("PR closed or advanced during auditor wait", workflow)
        self.assertNotIn("Expected exactly one open same-repository PR for this SHA", workflow)


if __name__ == "__main__":
    unittest.main()
