"""Regression checks for corrected Premier League club-profile evidence."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDENTITY_DIR = ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
OWNER = "github:jacksonader003-ship-it"
EXPECTED = {
    "9a1b3a22-3f75-4e27-ab05-244db9bcf971": {
        "name": "Everton",
        "canonical_name": "Everton FC",
        "source_team_id": "11",
        "url": "https://www.premierleague.com/en/clubs/11/everton",
    },
    "afc8affa-f823-454d-baee-826ec761f2d0": {
        "name": "Fulham",
        "canonical_name": "Fulham FC",
        "source_team_id": "54",
        "url": "https://www.premierleague.com/en/clubs/54/fulham",
    },
}


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


class OfficialProfileEvidenceIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load_json(IDENTITY_DIR / "identity_registry.v1.snapshot.json")
        cls.decisions = load_json(IDENTITY_DIR / "official_club_profile_decisions.v1.json")
        cls.candidates = load_json(ROOT / "data" / "identity" / "11footy_epl_2026-27_source_link_candidates.v1.json")

    def test_official_profile_decisions_match_canonical_club_and_native_id(self):
        for canonical_id, expected in EXPECTED.items():
            with self.subTest(club=expected["name"]):
                row = next(x for x in self.decisions["decisions"] if x["canonical_team_id"] == canonical_id)
                self.assertEqual(row["canonical_name"], expected["canonical_name"])
                self.assertEqual(row["source_team_id"], expected["source_team_id"])
                self.assertEqual(row["profile_url"], expected["url"])
                self.assertIn(f"official_profile_url:{expected['url']}", row["evidence_refs"])
                self.assertIn(f"official_profile_title:{expected['name']}", row["evidence_refs"])
                self.assertEqual(row["reviewer_id"], OWNER)

    def test_registry_profile_links_and_aliases_use_the_correct_club_profile(self):
        teams = {x["canonical_team_id"]: x for x in self.registry["canonical_teams"]}
        for canonical_id, expected in EXPECTED.items():
            with self.subTest(club=expected["name"]):
                team = teams[canonical_id]
                self.assertEqual(team["canonical_name"], expected["canonical_name"])
                self.assertIn(f"official_profile_url:{expected['url']}", team["identity_evidence_refs"])
                self.assertIn(f"official_profile_title:{expected['name']}", team["identity_evidence_refs"])
                self.assertEqual(team["reviewer_id"], OWNER)
                profile_links = [
                    x for x in self.registry["source_links"]
                    if x["canonical_team_id"] == canonical_id
                    and x["source_id"] == "premier_league_official_club_profile"
                ]
                self.assertEqual(len(profile_links), 1)
                self.assertEqual(profile_links[0]["source_team_id"], expected["source_team_id"])
                self.assertIn(f"official_profile_url:{expected['url']}", profile_links[0]["evidence_refs"])
                self.assertEqual(profile_links[0]["reviewer_id"], OWNER)
                aliases = [
                    x for x in self.registry["alias_evidence"]
                    if x["canonical_team_id"] == canonical_id
                    and x["source_id"] == "premier_league_official_club_profile"
                ]
                self.assertTrue(aliases)
                self.assertTrue(all(f"official_profile_url:{expected['url']}" in x["evidence_refs"] for x in aliases))

    def test_11footy_candidates_reference_correct_profiles_but_remain_unapproved(self):
        canonical_teams = {
            x["canonical_team_id"]: x for x in self.registry["canonical_teams"]
        }
        for canonical_id, expected in EXPECTED.items():
            with self.subTest(club=expected["name"]):
                row = next(x for x in self.candidates["candidates"] if x["canonical_team_id"] == canonical_id)
                self.assertEqual(row["canonical_identity_status"], "evidence_reviewed")
                self.assertEqual(row["observed_team_name"], expected["name"])
                self.assertEqual(canonical_teams[canonical_id]["canonical_name"], expected["canonical_name"])
                self.assertIn(f"official_profile_url:{expected['url']}", row["canonical_identity_review_evidence_refs"])
                self.assertIn(f"official_profile_title:{expected['name']}", row["canonical_identity_review_evidence_refs"])
                self.assertEqual(row["approval_status"], "NOT_APPROVED")
                self.assertEqual(row["reviewer_ids"], [])
                self.assertIsNone(row["reviewed_at_utc"])

    def test_correction_events_are_append_only_and_owner_attributed(self):
        events = [
            x for x in self.registry["identity_events"]
            if x["event_type"] == "corrected" and "official profile URL/title evidence" in x["reason"]
        ]
        self.assertEqual(len(events), 2)
        self.assertEqual({x["entity_id"] for x in events}, set(EXPECTED))
        self.assertTrue(all(x["actor_id"] == OWNER for x in events))


if __name__ == "__main__":
    unittest.main()
