# ruff: noqa: E401, E701, E702
"""Tests for the three-role capabilities and SHA-bound handoffs."""
import unittest
from scripts.cloud_agent.role_contract import Action, HandoffManifest, Role, permits

class RoleCapabilityTests(unittest.TestCase):
    def test_auditor_can_approve_but_cannot_edit_or_merge(self):
        self.assertTrue(permits(Role.AUDITOR, Action.APPROVE_PR))
        for action in (Action.PROPOSE_PATCH, Action.PUBLISH_PR, Action.MERGE_PR, Action.MERGE_ELIGIBLE_PR, Action.CHANGE_CONTROL_PLANE):
            self.assertFalse(permits(Role.AUDITOR, action))
    def test_engineering_and_evidence_review_cannot_approve(self):
        for role in (Role.ENGINEERING, Role.EVIDENCE_REVIEW):
            self.assertFalse(permits(role, Action.APPROVE_PR))
    def test_handoff_manifest_is_sha_and_file_bound(self):
        sha='a'*40
        manifest=HandoffManifest.create('OpenFooty-Data-Engine/OpenFooty-Data-Engine',12,sha,('README.md','src/openfooty/example.py'))
        self.assertTrue(manifest.matches_snapshot(sha,('README.md','src/openfooty/example.py')))
        self.assertFalse(manifest.matches_snapshot('b'*40,('README.md','src/openfooty/example.py')))
    def test_invalid_repository_is_rejected(self):
        with self.assertRaises(ValueError): HandoffManifest.create('external/repo',1,'a'*40,('README.md',))

if __name__=='__main__': unittest.main()
