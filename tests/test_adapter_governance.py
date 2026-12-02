from __future__ import annotations

import copy
import hashlib
import unittest

from openfooty.adapter_governance import (
    GOVERNANCE_VERSION, SCOPE_VERSION, GovernanceError,
    append_identity_proposal, append_identity_review,
    assess_fixture_scope, build_unmatched_candidate_report,
    validate_competition_season_crosswalk, validate_identity_decision_ledger,
)

NOW = "2026-11-30T02:00:00Z"
HASH = hashlib.sha256(b"source-row").hexdigest()
TEAM_A = "10000000-0000-4000-8000-000000000001"
TEAM_B = "10000000-0000-4000-8000-000000000002"
COMP = "20000000-0000-4000-8000-000000000001"
SEASON = "30000000-0000-4000-8000-000000000001"


def ledger():
    return {"registry_version": GOVERNANCE_VERSION, "events": []}


def proposal(**changes):
    return {
        "entity_type": "fixture", "source_namespace": "source-x",
        "source_native_id": "fixture-42", "source_record_hash": HASH,
        "canonical_id": "40000000-0000-4000-8000-000000000001",
        "competition_id": COMP, "season_id": SEASON,
        "home_canonical_team_id": TEAM_A, "away_canonical_team_id": TEAM_B,
        "stable_event_evidence_refs": ["official:event-42"],
        "evidence_refs": ["artifact:1#row-42"], "rationale": "Exact retained source identity.",
        **changes,
    }


def seed_approved_teams(value):
    for index, (team_id, native_id) in enumerate(((TEAM_A, "home-team"), (TEAM_B, "away-team"))):
        proposal_row = {
            "entity_type": "team", "source_namespace": "source-x",
            "source_native_id": native_id, "source_record_hash": HASH,
            "canonical_id": team_id, "competition_id": COMP, "season_id": SEASON,
            "evidence_refs": [f"artifact:team-{index}"],
            "rationale": "Exact source-native team ID and retained evidence.",
        }
        value = append_identity_proposal(
            value, proposal_row, event_id=f"team-proposal-{index}",
            decision_id=f"team-decision-{index}", proposer_id="github:jacksonader003-ship-it",
            occurred_at_utc=NOW,
        )
        value = append_identity_review(
            value, event_id=f"team-approval-{index}",
            decision_id=f"team-decision-{index}", reviewer_id="github:jacksonader003-ship-it",
            reviewed_at_utc=NOW, outcome="approve",
            evidence_refs=[f"review:team-{index}"], rationale="Owner team review passed.",
        )
    return value


def scope_snapshot():
    return {
        "registry_version": SCOPE_VERSION, "generated_at_utc": NOW,
        "competition_season_links": [{
            "source_namespace": "source-x", "source_competition_id": "league-1",
            "source_season_id": "season-2026", "canonical_competition_id": COMP,
            "canonical_season_id": SEASON, "status": "approved",
            "proposer_id": "github:jacksonader003-ship-it", "approver_id": "github:jacksonader003-ship-it",
            "approved_at_utc": NOW, "evidence_refs": ["official:season"],
        }],
        "team_links": [
            {"source_namespace": "source-x", "source_team_id": "home-1",
             "competition_id": COMP, "season_id": SEASON, "canonical_team_id": TEAM_A,
             "status": "approved", "proposer_id": "github:jacksonader003-ship-it", "approver_id": "github:jacksonader003-ship-it",
             "approved_at_utc": NOW, "evidence_refs": ["official:home"]},
            {"source_namespace": "source-x", "source_team_id": "away-1",
             "competition_id": COMP, "season_id": SEASON, "canonical_team_id": TEAM_B,
             "status": "approved", "proposer_id": "github:jacksonader003-ship-it", "approver_id": "github:jacksonader003-ship-it",
             "approved_at_utc": NOW, "evidence_refs": ["official:away"]},
        ],
        "season_memberships": [
            {"canonical_team_id": TEAM_A, "canonical_competition_id": COMP,
             "canonical_season_id": SEASON, "status": "approved", "proposer_id": "github:jacksonader003-ship-it",
             "approver_id": "github:jacksonader003-ship-it", "approved_at_utc": NOW, "evidence_refs": ["roster:a"]},
            {"canonical_team_id": TEAM_B, "canonical_competition_id": COMP,
             "canonical_season_id": SEASON, "status": "approved", "proposer_id": "github:jacksonader003-ship-it",
             "approver_id": "github:jacksonader003-ship-it", "approved_at_utc": NOW, "evidence_refs": ["roster:b"]},
        ],
    }


class IdentityGovernanceTests(unittest.TestCase):
    def test_single_owner_review_appends_events_without_mutating_input(self):
        original = seed_approved_teams(ledger())
        proposed = append_identity_proposal(
            original, proposal(), event_id="event-1", decision_id="decision-1",
            proposer_id="github:jacksonader003-ship-it", occurred_at_utc=NOW,
        )
        approved = append_identity_review(
            proposed, event_id="event-2", decision_id="decision-1",
            reviewer_id="github:jacksonader003-ship-it", reviewed_at_utc=NOW, outcome="approve",
            evidence_refs=["review:checked"], rationale="Owner review passed.",
        )
        self.assertEqual(len(original["events"]), 4)
        self.assertEqual(len(approved["events"]), 6)
        self.assertEqual(validate_identity_decision_ledger(approved)["approved_count"], 3)

    def test_authenticated_project_owner_can_propose_and_approve(self):
        proposed = append_identity_proposal(
            seed_approved_teams(ledger()), proposal(), event_id="event-1", decision_id="decision-1",
            proposer_id="github:jacksonader003-ship-it", occurred_at_utc=NOW,
        )
        self.assertTrue(append_identity_review(
                proposed, event_id="event-2", decision_id="decision-1",
                reviewer_id="github:jacksonader003-ship-it", reviewed_at_utc=NOW, outcome="approve",
                evidence_refs=["review:checked"], rationale="Owner approval.",
            )["events"][-1]["event_type"] == "approval")

    def test_non_owner_cannot_propose_identity_decision(self):
        with self.assertRaisesRegex(GovernanceError, "authenticated project owner"):
            append_identity_proposal(
                ledger(), proposal(), event_id="event-1", decision_id="decision-1",
                proposer_id="github:someone-else", occurred_at_utc=NOW,
            )

    def test_non_owner_cannot_review_identity_decision(self):
        proposed = append_identity_proposal(
            seed_approved_teams(ledger()), proposal(), event_id="event-1",
            decision_id="decision-1", proposer_id="github:jacksonader003-ship-it",
            occurred_at_utc=NOW,
        )
        with self.assertRaisesRegex(GovernanceError, "authenticated project owner"):
            append_identity_review(
                proposed, event_id="event-2", decision_id="decision-1",
                reviewer_id="github:someone-else", reviewed_at_utc=NOW,
                outcome="approve", evidence_refs=["review:checked"],
                rationale="Non-owner review must be rejected.",
            )

    def test_fixture_proposal_requires_prior_independent_team_approvals(self):
        with self.assertRaisesRegex(GovernanceError, "independently approved"):
            append_identity_proposal(
                ledger(), proposal(), event_id="event-1", decision_id="decision-1",
                proposer_id="github:jacksonader003-ship-it", occurred_at_utc=NOW,
            )

    def test_fixture_proposal_requires_stable_event_evidence_and_distinct_teams(self):
        with self.assertRaises(GovernanceError):
            append_identity_proposal(
                ledger(), proposal(stable_event_evidence_refs=[]),
                event_id="event-1", decision_id="decision-1",
                proposer_id="github:jacksonader003-ship-it", occurred_at_utc=NOW,
            )
        with self.assertRaises(GovernanceError):
            append_identity_proposal(
                ledger(), proposal(away_canonical_team_id=TEAM_A),
                event_id="event-1", decision_id="decision-1",
                proposer_id="github:jacksonader003-ship-it", occurred_at_utc=NOW,
            )

    def test_review_event_is_immutable_and_cannot_be_repeated(self):
        proposed = append_identity_proposal(
            seed_approved_teams(ledger()), proposal(), event_id="event-1", decision_id="decision-1",
            proposer_id="github:jacksonader003-ship-it", occurred_at_utc=NOW,
        )
        approved = append_identity_review(
            proposed, event_id="event-2", decision_id="decision-1",
            reviewer_id="github:jacksonader003-ship-it", reviewed_at_utc=NOW, outcome="approve",
            evidence_refs=["review:checked"], rationale="Passed.",
        )
        with self.assertRaisesRegex(GovernanceError, "already has"):
            append_identity_review(
                approved, event_id="event-3", decision_id="decision-1",
                reviewer_id="github:someone-else", reviewed_at_utc=NOW, outcome="reject",
                evidence_refs=["review:later"], rationale="Changed mind.",
            )


class CompetitionSeasonScopeTests(unittest.TestCase):
    def test_exact_crosswalk_and_both_season_memberships_resolve(self):
        snapshot = scope_snapshot()
        self.assertTrue(validate_competition_season_crosswalk(snapshot)["valid"])
        result = assess_fixture_scope({
            "source_namespace": "source-x", "source_competition_id": "league-1",
            "source_season_id": "season-2026", "home_source_team_id": "home-1",
            "away_source_team_id": "away-1",
        }, snapshot)
        self.assertEqual(result["status"], "resolved")
        self.assertEqual(result["canonical_identity"]["home_team_id"], TEAM_A)

    def test_no_name_or_season_inference_when_exact_season_missing(self):
        candidate = {
            "source_namespace": "source-x", "source_competition_id": "league-1",
            "source_season_id": "season-2027", "home_source_team_id": "home-1",
            "away_source_team_id": "away-1",
        }
        result = assess_fixture_scope(candidate, scope_snapshot())
        self.assertEqual(result["status"], "blocked")
        self.assertIn("competition_season_crosswalk_missing", result["blockers"])

    def test_missing_team_membership_blocks_entire_fixture(self):
        snapshot = scope_snapshot()
        snapshot["season_memberships"].pop()
        result = assess_fixture_scope({
            "source_namespace": "source-x", "source_competition_id": "league-1",
            "source_season_id": "season-2026", "home_source_team_id": "home-1",
            "away_source_team_id": "away-1",
        }, snapshot)
        self.assertEqual(result["status"], "blocked")
        self.assertIsNone(result["canonical_identity"])
        self.assertIn("away_season_membership_missing", result["blockers"])

    def test_duplicate_crosswalk_key_is_rejected(self):
        snapshot = scope_snapshot()
        snapshot["competition_season_links"].append(copy.deepcopy(snapshot["competition_season_links"][0]))
        with self.assertRaisesRegex(GovernanceError, "duplicate source competition"):
            validate_competition_season_crosswalk(snapshot)


class UnmatchedSidecarTests(unittest.TestCase):
    def packet(self):
        return {
            "contract_version": "openfooty-fixture-candidate-review-packet-v1",
            "source_snapshot": {"artifact_id": "artifact-1", "run_id": 123,
                                "sha256": HASH},
            "items": [{
                "review_key": "source-x:fixture-42",
                "source_identity": {"source_id": "source-x", "source_fixture_id": "fixture-42",
                                    "source_record_hash": HASH},
                "source_fixture": {"competition_id": "league-1", "season_id": "season-2026",
                                   "kickoff_date": "2026-12-01",
                                   "home_team": {"source_team_id": "home-1", "source_name": "Home FC"},
                                   "away_team": {"source_team_id": "away-1", "source_name": "Away FC"}},
                "identity_review": {"review_status": "pending_manual_review"},
                "blockers": ["canonical_fixture_identity_not_reviewed", "schedule_lifecycle_not_reviewed"],
                "evidence_refs": ["artifact:1#fixture-42"],
            }],
        }

    def test_report_is_request_correlated_hashed_and_paginated(self):
        request = {
            "request_id": "fixture-request-0001",
            "source_calendar_window": {"start_date": "2026-12-01", "end_date": "2026-12-07", "window_days": 7},
            "scope": {"competition_ids": ["league-1"], "season_ids": ["season-2026"]},
        }
        report = build_unmatched_candidate_report(
            self.packet(), request, generated_at_utc=NOW,
            engine_report_ref="run:123/artifact:artifact-1", page_size=1,
        )
        self.assertEqual(report["contract_version"], "openfooty-unmatched-candidate-report-v1")
        self.assertEqual(report["request_id"], request["request_id"])
        self.assertEqual(report["summary"]["total_unmatched"], 1)
        self.assertTrue(report["pagination"]["complete"])
        self.assertEqual(report["candidates"][0]["display_labels"]["home"], "Home FC")
        self.assertNotIn("canonical_fixture_id", report["candidates"][0])
        self.assertEqual(len(report["payload_sha256"]), 64)

    def test_report_uses_exact_retained_packet_artifact_metadata(self):
        packet = self.packet()
        packet["source_snapshot"]["artifact_id"] = None
        packet["source_snapshot"]["run_id"] = None
        request = {
            "request_id": "fixture-request-0001",
            "source_calendar_window": {"start_date": "2026-12-01", "end_date": "2026-12-07", "window_days": 7},
            "scope": {"competition_ids": ["league-1"], "season_ids": ["season-2026"]},
        }
        retained = {
            "artifact_id": "15341927646",
            "run_id": "46340875574",
            "sha256": HASH,
        }
        report = build_unmatched_candidate_report(
            packet, request, generated_at_utc=NOW,
            engine_report_ref="https://github.com/example/run/artifacts/15341927646",
            retained_source_artifact=retained,
        )
        self.assertEqual(report["retained_source_artifact"], retained)

    def test_request_scope_excludes_unrequested_competition(self):
        packet = self.packet()
        packet["items"][0]["source_fixture"]["competition_id"] = "other-league"
        request = {
            "request_id": "fixture-request-0001",
            "source_calendar_window": {"start_date": "2026-12-01", "end_date": "2026-12-07", "window_days": 7},
            "scope": {"competition_ids": ["league-1"], "season_ids": ["season-2026"]},
        }
        report = build_unmatched_candidate_report(packet, request, generated_at_utc=NOW,
                                                  engine_report_ref="run:123", page_size=10)
        self.assertEqual(report["summary"]["total_unmatched"], 0)
        self.assertEqual(report["candidates"], [])


if __name__ == "__main__":
    unittest.main()
