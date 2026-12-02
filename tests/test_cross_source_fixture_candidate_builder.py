from __future__ import annotations

import unittest

from openfooty.cross_source_fixture_candidate_builder import (
    CrossSourceCandidateBuildError,
    build_cross_source_candidate_registry,
)
from openfooty.cross_source_fixture_identity import validate_cross_source_fixture_identity


HOME = "10000000-0000-4000-8000-000000000001"
AWAY = "10000000-0000-4000-8000-000000000002"


def candidate(source_team_id, canonical_team_id, name):
    return {
        "candidate_id": f"11footy:1:270:{source_team_id}",
        "source_id": "11footy",
        "source_team_id": source_team_id,
        "source_competition_id": "1",
        "source_season_id": "270",
        "candidate_status": "candidate",
        "approval_status": "NOT_APPROVED",
        "canonical_identity_status": "evidence_reviewed",
        "canonical_openfootball_source_link_status": "approved",
        "canonical_team_id": canonical_team_id,
        "observed_team_name": name,
        "official_membership_decision_id": f"decision-{source_team_id}",
    }


def openfootball_link(source_team_id, canonical_team_id):
    return {
        "link_id": f"of-link-{source_team_id}",
        "source_id": "openfootball_football_json",
        "source_team_id": source_team_id,
        "source_competition_id": "eng-pl",
        "source_season_id": "eng-pl:2026-27",
        "canonical_team_id": canonical_team_id,
        "link_status": "approved",
    }


def footy_record(record_id, home, away, kickoff, digest):
    return {
        "competition_id": "1",
        "season_id": "270",
        "source_record_id": record_id,
        "raw_record_sha256": digest * 64,
        "retrieved_at_utc": "2026-11-24T00:47:47Z",
        "competition_timezone": "Europe/London",
        "kickoff_utc": kickoff,
        "home_team_id": home,
        "away_team_id": away,
    }


def openfootball_record(fixture_id, home, away, local_time, digest):
    return {
        "fixture_id": fixture_id,
        "source_record_id": "",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": home,
        "away_team_id": away,
        "kickoff_date": "2026-12-05",
        "kickoff_time_local": local_time,
        "kickoff_timezone": "",
        "retrieved_at_utc": "2026-12-01T11:13:04Z",
        "record_hash": digest * 64,
    }


class CrossSourceCandidateBuilderTests(unittest.TestCase):
    def build(self, records=None, openfootball_rows=None, team_candidates=None):
        return build_cross_source_candidate_registry(
            footy_payload={
                "source_id": "11footy",
                "retrieved_at_utc": "2026-11-24T00:47:47Z",
                "records": records or [
                    footy_record("11f-1", "11-home", "11-away", "2026-12-05T15:00:00Z", "a"),
                    footy_record("11f-2", "11-away", "11-home", "2026-12-05T15:00:00Z", "b"),
                ],
            },
            openfootball_rows=openfootball_rows or [
                openfootball_record("of-1", "of-home", "of-away", "15:00", "c"),
                openfootball_record("of-2", "of-away", "of-home", "16:00", "d"),
            ],
            team_candidates=team_candidates or [
                candidate("11-home", HOME, "Home FC"),
                candidate("11-away", AWAY, "Away FC"),
            ],
            openfootball_team_links=[
                openfootball_link("of-home", HOME),
                openfootball_link("of-away", AWAY),
            ],
            generated_at_utc="2026-12-02T12:00:00Z",
        )

    def test_exact_and_conflicting_fixture_links_are_classified_without_approval(self):
        registry, report = self.build()
        self.assertEqual(report["fixture_count"], 2)
        self.assertEqual(report["candidate_exact_kickoff_count"], 1)
        self.assertEqual(report["blocked_kickoff_conflict_count"], 1)
        self.assertEqual(report["approved_link_count"], 0)
        self.assertEqual(registry["links"][0]["identity_status"], "candidate")
        self.assertEqual(registry["links"][1]["identity_status"], "blocked")
        self.assertTrue(all(
            row["kickoff_assumption_review_status"] == "UNREVIEWED"
            and row["canonical_fixture_id"] is None
            and row["reviewer_ids"] is None
            for row in registry["links"]
        ))


    def test_retained_candidate_snapshot_matches_report_and_remains_unapproved(self):
        from pathlib import Path
        import json

        root = Path(__file__).parents[1]
        registry = json.loads(
            (root / "data" / "identity" / "cross_source_fixture_identity.v1.snapshot.json")
            .read_text(encoding="utf-8")
        )
        report = json.loads(
            (root / "reports" / "cross_source_fixture_identity_candidate_build" / "latest.json")
            .read_text(encoding="utf-8")
        )
        result = validate_cross_source_fixture_identity(registry)
        self.assertTrue(result["valid"])
        self.assertEqual(result["link_count"], 380)
        self.assertEqual(result["status_counts"], {"candidate": 329, "approved": 0, "blocked": 51})
        self.assertEqual(report["fixture_count"], 380)
        self.assertEqual(report["candidate_exact_kickoff_count"], 329)
        self.assertEqual(report["blocked_kickoff_conflict_count"], 51)
        self.assertEqual(report["approved_link_count"], 0)
        self.assertEqual(report["timezone_assumption_unreviewed_count"], 380)
        self.assertEqual(result["status_counts"]["candidate"], report["candidate_exact_kickoff_count"])
        self.assertEqual(result["status_counts"]["blocked"], report["blocked_kickoff_conflict_count"])
        for row in registry["links"]:
            self.assertEqual(row["source_a"]["source_id"], "11footy")
            self.assertEqual(row["source_b"]["source_id"], "openfootball_football_json")
            self.assertEqual(row["kickoff_assumption_review_status"], "UNREVIEWED")
            self.assertIsNone(row["canonical_fixture_id"])
            self.assertIsNone(row["reviewer_ids"])
            self.assertIsNone(row["reviewed_at_utc"])
            for source in (row["source_a"], row["source_b"]):
                digest = source["source_record_sha256"]
                self.assertEqual(len(digest), 64)
                self.assertTrue(all(char in "0123456789abcdef" for char in digest))
            if row["identity_status"] == "candidate":
                self.assertEqual(row["kickoff_decision"], "EXACT_UTC_MATCH")
            else:
                self.assertEqual(row["identity_status"], "blocked")
                self.assertEqual(row["kickoff_decision"], "KICKOFF_CONFLICT")

    def test_timezone_assumption_is_explicitly_preserved(self):
        registry, _ = self.build()
        source_b = registry["links"][0]["source_b"]
        self.assertIsNone(source_b["source_kickoff_timezone"])
        self.assertEqual(source_b["source_kickoff_timezone_basis"], "CROSS_SOURCE_COMPETITION_ASSUMPTION")
        self.assertEqual(source_b["source_kickoff_at_utc"], "2026-12-05T15:00:00Z")

    def test_unapproved_team_candidate_scope_is_rejected(self):
        teams = [candidate("11-home", HOME, "Home FC"), candidate("11-away", AWAY, "Away FC")]
        teams[0]["approval_status"] = "APPROVED"
        with self.assertRaises(CrossSourceCandidateBuildError):
            self.build(team_candidates=teams)

    def test_unmatched_openfootball_fixture_is_rejected(self):
        rows = [openfootball_record("of-1", "of-home", "of-away", "15:00", "c")]
        with self.assertRaises(CrossSourceCandidateBuildError):
            self.build(openfootball_rows=rows)


if __name__ == "__main__":
    unittest.main()
