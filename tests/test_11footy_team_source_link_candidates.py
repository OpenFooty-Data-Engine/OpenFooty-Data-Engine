import json
import unittest
from pathlib import Path

QUEUE_PATH = (
    Path(__file__).parents[1]
    / "data"
    / "identity"
    / "11footy_epl_2026-27_source_link_candidates.v1.json"
)


class ElevenFootyTeamCandidateQueueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.queue = json.loads(QUEUE_PATH.read_text(encoding="utf-8"))

    def test_twenty_current_season_candidates_are_present(self):
        self.assertEqual(self.queue["summary"]["candidate_links"], 20)
        self.assertEqual(len(self.queue["candidates"]), 20)
        self.assertEqual(self.queue["source_snapshot"]["unique_source_teams"], 20)

    def test_candidates_are_unique_and_scoped(self):
        rows = self.queue["candidates"]
        self.assertEqual(len({row["source_team_id"] for row in rows}), 20)
        self.assertEqual(len({row["canonical_team_id"] for row in rows}), 20)
        for row in rows:
            self.assertEqual(row["source_id"], "11footy")
            self.assertEqual(row["source_competition_id"], "1")
            self.assertEqual(row["source_season_id"], "270")
            self.assertEqual(row["canonical_competition_id"], "eng-pl")
            self.assertEqual(row["canonical_season_id"], "eng-pl:2026-27")
            self.assertEqual(row["canonical_identity_status"], "evidence_reviewed")
            self.assertTrue(row["canonical_identity_reviewer_id"])
            self.assertEqual(row["canonical_openfootball_source_link_status"], "approved")

    def test_no_candidate_is_approved_or_has_reviewers(self):
        for row in self.queue["candidates"]:
            self.assertEqual(row["candidate_status"], "candidate")
            self.assertEqual(row["approval_status"], "NOT_APPROVED")
            self.assertEqual(row["reviewer_ids"], [])
            self.assertIsNone(row["reviewed_at_utc"])
        self.assertEqual(self.queue["summary"]["source_link_approvals"], 0)
        self.assertEqual(self.queue["summary"]["two_person_reviews_completed"], 0)
        self.assertEqual(self.queue["official_profile_reference"]["provider_api_links_approved"], 0)

    def test_exact_name_is_explicitly_candidate_only(self):
        for row in self.queue["candidates"]:
            self.assertEqual(row["observed_team_name"], row["official_membership_team_name"])
            self.assertEqual(row["name_match_basis"], "exact_display_name_candidate_only")
            self.assertIn("names do not prove identity", row["decision_basis"])

    def test_source_record_hashes_are_retained_and_valid(self):
        for row in self.queue["candidates"]:
            self.assertEqual(row["source_fixture_appearances"], 38)
            self.assertEqual(len(row["source_record_evidence"]), 2)
            for evidence in row["source_record_evidence"]:
                self.assertTrue(evidence["source_record_id"])
                digest = evidence["raw_record_sha256"]
                self.assertEqual(len(digest), 64)
                self.assertTrue(all(char in "0123456789abcdef" for char in digest))

    def test_stale_snapshot_and_prior_season_gap_remain_explicit(self):
        self.assertEqual(
            self.queue["source_snapshot"]["freshness_status"],
            "STALE_FOR_CURRENT_FIXTURE_SELECTION",
        )
        self.assertEqual(self.queue["summary"]["previous_season_candidates"], 0)
        self.assertTrue(any("No 2025/26 membership is inferred" in item for item in self.queue["limitations"]))

    def test_no_side_effects(self):
        self.assertFalse(self.queue["guardrails"]["identity_registry_mutated"])
        self.assertFalse(self.queue["guardrails"]["source_links_approved"])
        self.assertFalse(self.queue["guardrails"]["natural_collection_performed"])
        self.assertEqual(self.queue["guardrails"]["provider_requests_performed"], 0)


if __name__ == "__main__":
    unittest.main()
