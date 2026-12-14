"""Tests for the rank-based V1 tactical score."""

from __future__ import annotations

import unittest

from openfooty.tactical_rule_score import (
    TacticalRuleError,
    build_rule_scored_tactics,
    division_ranks,
    percentile_ranks,
    score_tactical_matchup,
    unavailable_tactics,
    v3_tactics_block,
)


WORKED_HOME = {
    "playing_style_rank": 0.65,
    "defensive_structure_rank": 0.70,
    "attacking_approach_rank": 0.75,
}
WORKED_AWAY = {
    "playing_style_rank": 0.45,
    "defensive_structure_rank": 0.35,
    "attacking_approach_rank": 0.40,
}


class PercentileRankTests(unittest.TestCase):
    def test_lowest_is_zero_and_highest_is_one(self):
        ranks = percentile_ranks({"a": 1, "b": 2, "c": 3, "d": 4})
        self.assertEqual(ranks["a"], 0.0)
        self.assertEqual(ranks["d"], 1.0)
        self.assertAlmostEqual(ranks["b"], 1 / 3, places=6)
        self.assertAlmostEqual(ranks["c"], 2 / 3, places=6)

    def test_ties_share_the_average_rank(self):
        ranks = percentile_ranks({"a": 1, "b": 1, "c": 2, "d": 3})
        self.assertAlmostEqual(ranks["a"], 1 / 6, places=6)
        self.assertAlmostEqual(ranks["b"], 1 / 6, places=6)
        self.assertAlmostEqual(ranks["c"], 2 / 3, places=6)
        self.assertEqual(ranks["d"], 1.0)

    def test_one_team_has_no_defined_rank(self):
        with self.assertRaises(TacticalRuleError):
            percentile_ranks({"a": 1})

    def test_negative_values_are_rejected(self):
        with self.assertRaises(TacticalRuleError):
            percentile_ranks({"a": -1, "b": 1})


class DivisionRankTests(unittest.TestCase):
    def setUp(self):
        self.rates = {
            "a": {
                "shots_for_per_match": 15,
                "shots_against_per_match": 5,
                "shots_on_target_for_per_match": 6,
                "shots_on_target_against_per_match": 3,
            },
            "b": {
                "shots_for_per_match": 12,
                "shots_against_per_match": 8,
                "shots_on_target_for_per_match": 5,
                "shots_on_target_against_per_match": 4,
            },
            "c": {
                "shots_for_per_match": 10,
                "shots_against_per_match": 10,
                "shots_on_target_for_per_match": 4,
                "shots_on_target_against_per_match": 5,
            },
            "d": {
                "shots_for_per_match": 8,
                "shots_against_per_match": 12,
                "shots_on_target_for_per_match": 3,
                "shots_on_target_against_per_match": 6,
            },
        }

    def test_ranks_follow_the_documented_direction(self):
        ranks = division_ranks(self.rates)
        self.assertEqual(ranks["a"]["playing_style_rank"], 1.0)
        self.assertEqual(ranks["a"]["attacking_approach_rank"], 1.0)
        self.assertEqual(ranks["a"]["defensive_structure_rank"], 1.0)
        self.assertEqual(ranks["d"]["playing_style_rank"], 0.0)
        self.assertEqual(ranks["d"]["attacking_approach_rank"], 0.0)
        self.assertEqual(ranks["d"]["defensive_structure_rank"], 0.0)

    def test_explicit_shot_share_is_used_when_present(self):
        rates = {
            "a": {
                "shot_share": 0.8,
                "shots_on_target_for_per_match": 6,
                "shots_on_target_against_per_match": 3,
            },
            "b": {
                "shot_share": 0.2,
                "shots_on_target_for_per_match": 3,
                "shots_on_target_against_per_match": 6,
            },
        }
        ranks = division_ranks(rates)
        self.assertEqual(ranks["a"]["playing_style_rank"], 1.0)
        self.assertEqual(ranks["b"]["playing_style_rank"], 0.0)

    def test_missing_metric_is_not_imputed(self):
        rates = dict(self.rates)
        rates["a"] = {
            "shots_for_per_match": 15,
            "shots_against_per_match": 5,
            "shots_on_target_for_per_match": 6,
        }
        ranks = division_ranks(rates)
        self.assertIsNone(ranks["a"]["defensive_structure_rank"])
        self.assertIn("shots_on_target_against_per_match", ranks["a"]["missing_metrics"])
        self.assertIsNotNone(ranks["b"]["defensive_structure_rank"])

    def test_builder_refuses_to_score_with_missing_metrics(self):
        rates = dict(self.rates)
        rates["a"] = {
            "shots_for_per_match": 15,
            "shots_against_per_match": 5,
            "shots_on_target_for_per_match": 6,
        }
        result = build_rule_scored_tactics(
            home_team_id="a",
            away_team_id="b",
            team_rates=rates,
            matches_reviewed=10,
        )
        self.assertFalse(result["available"])
        self.assertEqual(result["assessment_basis"], "unavailable")
        self.assertIn("shots_on_target_against_per_match", result["reason"])


class WorkedExampleTests(unittest.TestCase):
    def test_overcoming_blockers_worked_example(self):
        result = score_tactical_matchup(
            WORKED_HOME,
            WORKED_AWAY,
            home_team_id="home",
            away_team_id="away",
            matches_reviewed=10,
        )
        self.assertTrue(result["available"])
        self.assertEqual(result["assessment_basis"], "rule_scored")
        self.assertEqual(result["home"]["tactical_score"], 69.6)
        self.assertEqual(result["away"]["tactical_score"], 37.0)
        self.assertEqual(result["home"]["sub_scores"]["playing_style"], 65.0)
        self.assertEqual(result["home"]["sub_scores"]["defensive_structure"], 70.0)
        self.assertEqual(result["home"]["sub_scores"]["attacking_approach"], 75.0)
        self.assertEqual(result["home"]["sub_scores"]["tactical_compatibility"], 68.4)
        self.assertEqual(result["home"]["weighted_contributions"]["playing_style"], 3.9)
        self.assertEqual(result["home"]["weighted_contributions"]["defensive_structure"], 4.9)
        self.assertEqual(result["home"]["weighted_contributions"]["attacking_approach"], 5.25)
        self.assertEqual(result["home"]["weighted_contributions"]["tactical_compatibility"], 6.84)

    def test_scores_stay_inside_zero_and_one_hundred(self):
        result = score_tactical_matchup(
            {
                "playing_style_rank": 1.0,
                "defensive_structure_rank": 1.0,
                "attacking_approach_rank": 1.0,
            },
            {
                "playing_style_rank": 0.0,
                "defensive_structure_rank": 0.0,
                "attacking_approach_rank": 0.0,
            },
            home_team_id="home",
            away_team_id="away",
            matches_reviewed=10,
        )
        for side in ("home", "away"):
            self.assertGreaterEqual(result[side]["tactical_score"], 0.0)
            self.assertLessEqual(result[side]["tactical_score"], 100.0)

    def test_ranks_outside_zero_one_are_rejected(self):
        with self.assertRaises(TacticalRuleError):
            score_tactical_matchup(
                {**WORKED_HOME, "attacking_approach_rank": 1.5},
                WORKED_AWAY,
                home_team_id="home",
                away_team_id="away",
                matches_reviewed=10,
            )


class V3BlockTests(unittest.TestCase):
    def test_available_block_matches_the_v3_shape(self):
        assessment = score_tactical_matchup(
            WORKED_HOME,
            WORKED_AWAY,
            home_team_id="home",
            away_team_id="away",
            matches_reviewed=10,
        )
        block = v3_tactics_block(assessment, "home")
        self.assertEqual(block["assessment_basis"], "rule_scored")
        self.assertEqual(block["matches_reviewed"], 10)
        self.assertEqual(block["playing_style"], 65.0)
        self.assertEqual(block["rules_version"], "tactical-rank-rules-v1")
        self.assertFalse(block["cross_division"])

    def test_unavailable_block_carries_no_scores(self):
        block = v3_tactics_block(unavailable_tactics("no shot data"), "away")
        self.assertEqual(block["assessment_basis"], "unavailable")
        self.assertIsNone(block["playing_style"])
        self.assertIsNone(block["defensive_structure"])
        self.assertIsNone(block["attacking_approach"])
        self.assertIsNone(block["tactical_compatibility"])


if __name__ == "__main__":
    unittest.main()
