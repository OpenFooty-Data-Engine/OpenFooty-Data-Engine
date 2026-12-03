# ruff: noqa: E401, E701, E702
"""Tests for the independent Auditor's fail-closed review rules."""
import unittest
from scripts.agent_roles.pr_review import approval_eligibility_findings, changed_path_findings, check_state, secret_findings

class AuditorTests(unittest.TestCase):
    def test_sensitive_and_control_plane_paths_are_blocked(self):
        findings=changed_path_findings(['data/processed/results.csv','scripts/agent_roles/pr_review.py'])
        self.assertEqual(len(findings),2)
    def test_ordinary_source_change_is_not_flagged(self):
        self.assertEqual(changed_path_findings(['src/openfooty/feature.py']),[])
    def test_secrets_are_detected(self):
        self.assertTrue(secret_findings(["+TOKEN = 'ghp_"+'A'*30+"'"]))
    def test_check_state_fails_closed(self):
        self.assertEqual(check_state([{'name':'tests','status':'completed','conclusion':'success'}])[0],'passed')
        self.assertEqual(check_state([{'name':'tests','status':'in_progress'}])[0],'pending')
        self.assertEqual(check_state([])[0],'unknown')
    def test_forks_and_self_authored_prs_are_rejected(self):
        base={'state':'open','draft':False,'base':{'repo':{'full_name':'OpenFooty-Data-Engine/OpenFooty-Data-Engine'}},'head':{'repo':{'full_name':'OpenFooty-Data-Engine/OpenFooty-Data-Engine'}},'user':{'login':'contributor'}}
        self.assertEqual(approval_eligibility_findings(base,'openfooty-independent-auditor'),[])
        fork={**base,'head':{'repo':{'full_name':'external/fork'}}}
        self.assertTrue(approval_eligibility_findings(fork,'openfooty-independent-auditor'))
        self_pr={**base,'user':{'login':'openfooty-independent-auditor[bot]'}}
        self.assertTrue(approval_eligibility_findings(self_pr,'openfooty-independent-auditor'))

if __name__=='__main__': unittest.main()
