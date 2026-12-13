# ruff: noqa: E401, E701, E702
"""Tests for the independent Auditor's fail-closed review rules."""
import os
import unittest
from unittest.mock import patch
from scripts.agent_roles import pr_review
from scripts.agent_roles.pr_review import approval_eligibility_findings, changed_path_findings, check_state, secret_findings

class AuditorTests(unittest.TestCase):
    def test_high_risk_and_control_plane_paths_are_eligible_for_automated_audit(self):
        findings=changed_path_findings(['data/processed/results.csv','scripts/agent_roles/pr_review.py'])
        self.assertEqual(findings, [])
    def test_unsafe_path_encodings_are_blocked(self):
        self.assertTrue(changed_path_findings(['../outside.py','/absolute/path.py','bad\\\\path.py']))
    def test_ordinary_source_change_is_not_flagged(self):
        self.assertEqual(changed_path_findings(['src/openfooty/feature.py']),[])
    def test_secrets_are_detected(self):
        self.assertTrue(secret_findings(["+TOKEN = 'ghp_"+'A'*30+"'"]))
    def test_check_state_fails_closed(self):
        self.assertEqual(check_state([{'name':'tests','status':'completed','conclusion':'success'}])[0],'passed')
        self.assertEqual(check_state([{'name':'tests','status':'in_progress'}])[0],'pending')
        self.assertEqual(check_state([])[0],'unknown')
    def test_stable_snapshot_waits_for_same_sha_twice_and_uses_latest_head(self):
        old = 'a' * 40
        latest = 'b' * 40
        pr = {'state': 'open', 'head': {'sha': latest}}
        with patch.object(pr_review, 'api', side_effect=[
            {'state': 'open', 'head': {'sha': old}},
            {'state': 'open', 'head': {'sha': latest}},
            {'state': 'open', 'head': {'sha': latest}},
        ]), patch.object(pr_review, 'snapshot', return_value=(pr, [], [])) as snap, patch.object(pr_review.time, 'sleep'):
            result = pr_review.stable_snapshot(1143, old, attempts=3, interval=0)
        self.assertEqual(result, (pr, [], [], latest))
        snap.assert_called_once_with(1143, latest)

    def test_stable_snapshot_fails_closed_if_sha_never_stabilizes(self):
        with patch.object(pr_review, 'api', side_effect=[
            {'state': 'open', 'head': {'sha': 'a' * 40}},
            {'state': 'open', 'head': {'sha': 'b' * 40}},
            {'state': 'open', 'head': {'sha': 'c' * 40}},
        ]), patch.object(pr_review.time, 'sleep'):
            with self.assertRaisesRegex(RuntimeError, 'did not stabilize'):
                pr_review.stable_snapshot(1143, 'a' * 40, attempts=3, interval=0)

    def test_main_retries_review_against_new_sha_after_head_moves(self):
        old = 'a' * 40
        latest = 'b' * 40
        with patch.dict(os.environ, {
            'ROLE_MODE': 'auditor',
            'HEAD_SHA': old,
            'PR_NUMBER': '1143',
            'GITHUB_OUTPUT': '',
        }), patch.object(
            pr_review, 'audit', side_effect=[RuntimeError('PR head SHA changed; refusing stale review'), latest]
        ) as audit, patch.object(
            pr_review, 'api', return_value={'state': 'open', 'head': {'sha': latest}}
        ), patch.object(pr_review.time, 'sleep'):
            pr_review.main()
        self.assertEqual([call.args for call in audit.call_args_list], [(1143, old), (1143, latest)])

    def test_forks_and_self_authored_prs_are_rejected(self):
        base={'state':'open','draft':False,'base':{'repo':{'full_name':'OpenFooty-Data-Engine/OpenFooty-Data-Engine'}},'head':{'repo':{'full_name':'OpenFooty-Data-Engine/OpenFooty-Data-Engine'}},'user':{'login':'contributor'}}
        self.assertEqual(approval_eligibility_findings(base,'openfooty-independent-auditor'),[])
        fork={**base,'head':{'repo':{'full_name':'external/fork'}}}
        self.assertTrue(approval_eligibility_findings(fork,'openfooty-independent-auditor'))
        self_pr={**base,'user':{'login':'openfooty-independent-auditor[bot]'}}
        self.assertTrue(approval_eligibility_findings(self_pr,'openfooty-independent-auditor'))

if __name__=='__main__': unittest.main()
