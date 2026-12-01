import json
import unittest
from pathlib import Path

from scripts.build_competition_season_scope_catalogue import build_catalogue

ROOT = Path(__file__).resolve().parents[1]


class CompetitionSeasonScopeCatalogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = build_catalogue(ROOT)
        cls.rows = cls.report["competitions"]

    def test_eight_exact_competition_season_rows(self):
        self.assertEqual(self.report["summary"]["competition_season_rows"], 8)
        self.assertEqual(len({(row["competition_id"], row["season_id"]) for row in self.rows}), 8)
        self.assertTrue(all(row["season_id"] for row in self.rows))

    def test_official_membership_is_not_identity_approval(self):
        self.assertEqual(self.report["summary"]["confirmed_memberships"], 156)
        self.assertTrue(all(row["membership"]["status"] == "CONFIRMED" for row in self.rows))
        self.assertEqual(self.report["summary"]["identity_reviewed_teams"], 155)
        self.assertEqual(self.report["summary"]["identity_unreviewed_teams"], 1)
        self.assertEqual(self.report["summary"]["approved_provider_api_links"], 0)


    def test_premier_league_identity_review_is_complete_for_all_twenty_members(self):
        row = next(item for item in self.rows if item["competition_id"] == "eng-pl")
        self.assertEqual(row["team_identity"]["reviewed"], 20)
        self.assertEqual(row["team_identity"]["unreviewed"], 0)
        self.assertEqual(len(row["team_identity"]["reviewed_canonical_team_ids"]), 20)
        self.assertEqual(row["team_identity"]["provider_api_links_approved"], 0)
        self.assertFalse(row["readiness"]["prediction_ready"])

    def test_championship_identity_review_leaves_only_bristol_city_pending(self):
        row = next(item for item in self.rows if item["competition_id"] == "eng-championship")
        self.assertEqual(row["team_identity"]["reviewed"], 23)
        self.assertEqual(row["team_identity"]["unreviewed"], 1)
        self.assertEqual(len(row["team_identity"]["reviewed_canonical_team_ids"]), 23)
        self.assertEqual(row["team_identity"]["provider_api_links_approved"], 0)

    def test_eredivisie_identity_review_covers_all_18_clubs(self):
        row = next(item for item in self.rows if item["competition_id"] == "nl-eredivisie")
        self.assertEqual(row["team_identity"]["reviewed"], 18)
        self.assertEqual(row["team_identity"]["unreviewed"], 0)
        self.assertEqual(len(row["team_identity"]["reviewed_canonical_team_ids"]), 18)
        self.assertEqual(row["team_identity"]["provider_api_links_approved"], 0)

    def test_primeira_liga_identity_review_covers_all_18_clubs(self):
        row = next(item for item in self.rows if item["competition_id"] == "pt-primeira-liga")
        self.assertEqual(row["team_identity"]["reviewed"], 18)
        self.assertEqual(row["team_identity"]["unreviewed"], 0)
        self.assertEqual(len(row["team_identity"]["reviewed_canonical_team_ids"]), 18)
        self.assertEqual(row["team_identity"]["provider_api_links_approved"], 0)

    def test_membership_does_not_promote_prediction_readiness(self):
        self.assertTrue(self.report["policy"]["membership_is_not_identity_approval"])
        self.assertTrue(self.report["policy"]["feature_evidence_must_be_scoped_to_exact_competition_and_season"])
        self.assertEqual(self.report["summary"]["competition_seasons_prediction_ready"], 0)
        self.assertTrue(all(not row["readiness"]["prediction_ready"] for row in self.rows))

    def test_global_features_are_not_misrepresented_as_row_level(self):
        for row in self.rows:
            for feature in row["feature_evidence"].values():
                self.assertEqual(feature["scope"], "GLOBAL_ONLY_NOT_COMPETITION_SEASON_SCOPED")
            self.assertEqual(
                row["app_join"]["status"],
                "NOT_JOINABLE_NO_APPROVED_APP_TO_ENGINE_COMPETITION_SEASON_CROSSWALK",
            )


    def test_layer6_official_rules_remain_global_and_not_canonical(self):
        evidence = self.report["layer6_official_rules_adjudication"]
        self.assertEqual(evidence["competition_snapshots"], 13)
        self.assertEqual(evidence["verified_current_rule_scopes"], 4)
        self.assertEqual(evidence["partial_or_final_only_current_rule_scopes"], 3)
        self.assertEqual(evidence["official_scope_not_extracted"], 0)
        self.assertEqual(evidence["canonical_rule_eligible"], 0)
        self.assertFalse(evidence["upstream_publisher_known"])
        self.assertFalse(evidence["official_publisher_as_of_known"])
        self.assertEqual(
            evidence["scope"],
            "GLOBAL_ADJUDICATION_NOT_JOINED_TO_CANONICAL_ENGINE_COMPETITION_SEASON_ROWS",
        )
        for row in self.rows:
            rule = row["feature_evidence"]["layer6"]["official_rules_adjudication"]
            self.assertEqual(rule["scope"], "GLOBAL_ONLY_NOT_COMPETITION_SEASON_SCOPED")
            self.assertEqual(rule["canonical_rule_eligible"], 0)
            self.assertFalse(row["readiness"]["prediction_ready"])

    def test_primera_rule_extract_is_pinned_as_a_catalogue_input(self):
        source = self.report["source_files"]["layer6_rfef_primera_rule_extract"]
        self.assertEqual(source["path"], "data/verification/layer6_rfef_primera_rule_extract_2026-12-01.json")
        self.assertEqual(len(source["git_blob_sha1"]), 40)

    def test_source_files_are_hash_pinned(self):
        for source in self.report["source_files"].values():
            self.assertEqual(len(source["git_blob_sha1"]), 40)

    def test_committed_artifact_matches_rebuild(self):
        path = ROOT / "diagnostics/competition_season_scope_catalogue_2026-12-01.json"
        with path.open(encoding="utf-8") as handle:
            committed = json.load(handle)
        self.assertEqual(committed["summary"], self.report["summary"])
        self.assertEqual(committed["source_files"], self.report["source_files"])
        self.assertEqual(committed["layer6_official_rules_adjudication"], self.report["layer6_official_rules_adjudication"])
        rebuilt = {
            (row["competition_id"], row["season_id"]): row
            for row in self.report["competitions"]
        }
        self.assertEqual(len(committed["competitions"]), len(rebuilt))
        for row in committed["competitions"]:
            key = (row["competition_id"], row["season_id"])
            expected = rebuilt[key]
            self.assertEqual(row["membership"], expected["membership"])
            self.assertEqual(row["team_identity"]["reviewed"], expected["team_identity"]["reviewed"])
            self.assertEqual(row["team_identity"]["unreviewed"], expected["team_identity"]["unreviewed"])
            self.assertEqual(
                set(row["team_identity"]["reviewed_canonical_team_ids"]),
                set(expected["team_identity"]["reviewed_canonical_team_ids"]),
            )
            self.assertEqual(row["feature_evidence"], expected["feature_evidence"])
            self.assertEqual(row["readiness"], expected["readiness"])
            self.assertEqual(row["app_join"], expected["app_join"])


    def test_bundesliga_identity_review_is_complete_but_not_prediction_ready(self):
        row = next(
            item for item in self.report["competitions"]
            if item["competition_id"] == "de-bundesliga"
        )
        self.assertEqual(row["membership"]["records"], 1)
        self.assertEqual(row["membership"]["exact_name_matches"], 15)
        self.assertEqual(row["membership"]["explicit_one_to_one_variants"], 3)
        self.assertEqual(row["team_identity"]["reviewed"], 1)
        self.assertEqual(row["team_identity"]["unreviewed"], 0)
        self.assertEqual(row["team_identity"]["provider_api_links_approved"], 0)
        self.assertFalse(row["readiness"]["prediction_ready"])


    def test_ligue1_identity_review_is_complete_but_not_prediction_ready(self):
        row = next(
            item for item in self.report["competitions"]
            if item["competition_id"] == "fr-ligue-1"
        )
        self.assertEqual(row["membership"]["records"], 1)
        self.assertEqual(row["membership"]["exact_name_matches"], 9)
        self.assertEqual(row["membership"]["explicit_one_to_one_variants"], 9)
        self.assertEqual(row["team_identity"]["reviewed"], 1)
        self.assertEqual(row["team_identity"]["unreviewed"], 0)
        self.assertEqual(row["team_identity"]["provider_api_links_approved"], 0)
        self.assertFalse(row["readiness"]["prediction_ready"])


if __name__ == "__main__":
    unittest.main()
