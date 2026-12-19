import unittest
from unittest.mock import patch

import scripts.agent_roles.pr_review as pr_review

SHA = "a" * 40
NUMBER = 7
PR = {"number": NUMBER, "state": "open"}
FILES = [{"filename": "a.py", "patch": "+x = 1"}]
CHECKS = [{"name": "test", "status": "completed", "conclusion": "success"}]
RECON = {
    "scan_id": "scan",
    "head_sha": SHA,
    "files_inventoried": 1,
    "inventory_truncated": False,
    "category_counts": {},
    "workflow_files": [],
    "test_paths": [],
    "agent_instruction_files": [],
}
PACKET_MARKER = "<!-- openfooty-evidence:" + SHA + " -->"
FINAL_MARKER = "<!-- openfooty-evidence-final:" + SHA + " -->"


class EvidenceReviewTests(unittest.TestCase):
    def _run(self, comments, audit_conclusion="success"):
        calls = []

        def fake_api(method, path, payload=None):
            calls.append((method, path, payload))
            return {}

        with patch.object(pr_review, "stable_snapshot", return_value=(PR, FILES, CHECKS, SHA)), \
             patch.object(pr_review, "snapshot", return_value=(PR, FILES, CHECKS)), \
             patch.object(pr_review, "load_reconnaissance", return_value=RECON), \
             patch.object(pr_review, "resolve_audit_conclusion", return_value=audit_conclusion), \
             patch.object(pr_review, "paged", return_value=list(comments)), \
             patch.object(pr_review, "api", side_effect=fake_api):
            pr_review.evidence(NUMBER, SHA, "Tests", "success")
        return calls

    def test_ready_packet_is_one_comment_with_both_markers(self):
        calls = self._run([])
        self.assertEqual(len(calls), 1)
        method, path, payload = calls[0]
        self.assertEqual(method, "POST")
        self.assertIn("/issues/%d/comments" % NUMBER, path)
        body = payload["body"]
        self.assertIn(PACKET_MARKER, body)
        self.assertIn(FINAL_MARKER, body)
        self.assertNotIn("## Evidence review completed", body)

    def test_existing_packet_is_patched_to_ready_with_marker(self):
        existing = {"id": 11, "body": PACKET_MARKER + "\nStatus: NOT READY — old\n"}
        calls = self._run([existing])
        self.assertEqual(len(calls), 1)
        method, path, payload = calls[0]
        self.assertEqual(method, "PATCH")
        self.assertIn("/issues/comments/11", path)
        self.assertIn(FINAL_MARKER, payload["body"])
        self.assertIn("READY FOR AUTOMATIC MERGE", payload["body"])

    def test_existing_ready_packet_is_downgraded_without_marker(self):
        existing = {"id": 12, "body": PACKET_MARKER + "\n" + FINAL_MARKER + "\nStatus: READY FOR AUTOMATIC MERGE — old\n"}
        calls = self._run([existing], audit_conclusion="failure")
        self.assertEqual(len(calls), 1)
        method, path, payload = calls[0]
        self.assertEqual(method, "PATCH")
        self.assertNotIn(FINAL_MARKER, payload["body"])
        self.assertIn("NOT READY", payload["body"])
