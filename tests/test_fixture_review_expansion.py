import unittest

from openfooty.fixture_review_expansion import (
    FixtureReviewExpansionError,
    expand_fixture_candidate_packet,
)


def base_packet():
    return {
        "contract_version": "openfooty-fixture-candidate-review-packet-v1",
        "source_snapshot": {"artifact_id": "123", "sha256": "a" * 64},
        "items": [{
            "review_key": "src:audited",
            "source_identity": {"source_fixture_id": "audited"},
            "selection_ready": False,
            "official_crosscheck": {"audit_status": "audited"},
        }],
        "summary": {"official_fixture_identity_confirmed": 1},
        "guardrails": {"offline_only": True},
    }


class FixtureReviewExpansionTests(unittest.TestCase):
    def test_appends_unreviewed_rows_without_changing_audited_item(self):
        packet = base_packet()
        original = dict(packet["items"][0])
        fixtures = [
            {"fixture_id": "audited", "source_id": "src"},
            {
                "fixture_id": "pending", "source_id": "src",
                "competition_id": "eng-pl", "season_id": "2026-27",
                "kickoff_date": "2026-12-01", "home_team_id": "h",
                "away_team_id": "a", "record_hash": "b" * 64,
            },
        ]
        teams = [
            {"team_id": "h", "source_id": "src", "name": "Home", "record_hash": "c" * 64},
            {"team_id": "a", "source_id": "src", "name": "Away", "record_hash": "d" * 64},
        ]
        expanded, summary = expand_fixture_candidate_packet(packet, fixtures, teams)
        self.assertEqual(expanded["items"][0], original)
        pending = expanded["items"][1]
        self.assertEqual(pending["official_crosscheck"]["audit_status"], "not_audited")
        self.assertFalse(pending["selection_ready"])
        self.assertIsNone(pending["identity_review"]["canonical_fixture_id"])
        self.assertIn("official_schedule_crosscheck_not_available", pending["blockers"])
        self.assertEqual(summary["total_review_items"], 2)
        self.assertEqual(summary["provider_requests_attempted"], 0)

    def test_rejects_duplicate_source_fixture_ids(self):
        with self.assertRaisesRegex(FixtureReviewExpansionError, "duplicate retained"):
            expand_fixture_candidate_packet(
                base_packet(),
                [{"fixture_id": "new", "source_id": "src"}, {"fixture_id": "new", "source_id": "src"}],
                [],
            )

    def test_rejects_duplicate_team_ids(self):
        with self.assertRaisesRegex(FixtureReviewExpansionError, "duplicate team ID"):
            expand_fixture_candidate_packet(
                base_packet(),
                [{"fixture_id": "new", "source_id": "src", "home_team_id": "x"}],
                [{"team_id": "x"}, {"team_id": "x"}],
            )


if __name__ == "__main__":
    unittest.main()
