import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
QUEUE_PATH = ROOT / "data" / "identity" / "11footy_epl_2026-27_source_link_candidates.v1.json"
IDENTITY_REGISTRY_PATH = ROOT / "data" / "identity" / "openfootball_seed_2026-11-29" / "identity_registry.v1.snapshot.json"


class ElevenFootyTeamCandidateQueueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.queue = json.loads(QUEUE_PATH.read_text(encoding="utf-8"))
        cls.registry = json.loads(IDENTITY_REGISTRY_PATH.read_text(encoding="utf-8"))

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


    def test_official_membership_reference_is_blob_pinned(self):
        reference = self.queue["official_membership_reference"]
        evidence_path = ROOT / reference["path"]
        raw = evidence_path.read_bytes()
        git_blob = hashlib.sha1(
            b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw
        ).hexdigest()
        self.assertEqual(reference["git_blob_sha1"], git_blob)

    def test_each_candidate_matches_a_confirmed_official_membership_decision(self):
        decisions_path = ROOT / self.queue["official_membership_reference"]["path"]
        decisions = json.loads(decisions_path.read_text(encoding="utf-8"))["decisions"]
        confirmed = {
            (
                row["membership_id"],
                row["canonical_team_id"],
                row["competition_id"],
                row["season_id"],
            ): row
            for row in decisions
            if row["decision"] == "confirmed"
            and row["source_id"] == "openfootball_football_json"
        }
        for candidate in self.queue["candidates"]:
            key = (
                candidate["official_membership_decision_id"],
                candidate["canonical_team_id"],
                candidate["canonical_competition_id"],
                candidate["canonical_season_id"],
            )
            self.assertIn(key, confirmed)
            self.assertEqual(
                confirmed[key]["official_team_name"],
                candidate["official_membership_team_name"],
            )

    def test_no_11footy_link_has_been_promoted_to_identity_registry(self):
        self.assertFalse(
            any(row["source_id"] == "11footy" for row in self.registry["source_links"])
        )

    def test_no_side_effects(self):
        self.assertFalse(self.queue["guardrails"]["identity_registry_mutated"])
        self.assertFalse(self.queue["guardrails"]["source_links_approved"])
        self.assertFalse(self.queue["guardrails"]["natural_collection_performed"])
        self.assertEqual(self.queue["guardrails"]["provider_requests_performed"], 0)


if __name__ == "__main__":
    unittest.main()
