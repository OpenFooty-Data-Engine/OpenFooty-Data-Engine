import json
import unittest
from pathlib import Path

from openfooty.layer6_competition_rules import (
    apply_explicit_points_deduction_events,
    classify_segunda_suspended_match,
    classify_segunda_table_scope,
    rank_segunda_multi_club_tie,
    rank_segunda_two_club_tie,
    rank_primera_multi_club_tie,
    rank_primera_two_club_tie,
    classify_primera_table_scope,
    rank_dfl_two_club_tie,
)

ROOT = Path(__file__).resolve().parents[1]
RULE_EXTRACT = ROOT / "data/verification/layer6_rfef_circular84_rule_extract_2026-11-30.json"


def club(team_id, h2h, overall, goals, fair_play):
    return {
        "team_id": team_id,
        "head_to_head_goal_difference": h2h,
        "overall_goal_difference": overall,
        "overall_goals_scored": goals,
        "fair_play_rank": fair_play,
    }


class SegundaTieBreakTests(unittest.TestCase):
    def test_structured_extract_preserves_article_scope_and_non_general_deduction(self):
        extract = json.loads(RULE_EXTRACT.read_text(encoding="utf-8"))
        self.assertEqual(extract["articles"]["14"]["regular_matchdays"], 42)
        self.assertEqual(extract["articles"]["14"]["points"], {"win": 3, "draw": 1, "loss": 0})
        self.assertEqual(extract["articles"]["18"]["general_discretionary_points_deduction_schedule"], "NOT_ESTABLISHED_BY_THIS_ARTICLE")
        self.assertEqual(extract["evidence_limits"]["competition_scope"], "SEGUNDA_DIVISION_ONLY")
        self.assertFalse(extract["evidence_limits"]["provider_rule_equivalence_approved"])

    def test_two_club_head_to_head_goal_difference_has_first_priority(self):
        result = rank_segunda_two_club_tie([
            club("A", 2, -10, 20, 80),
            club("B", -2, 20, 60, 10),
        ])
        self.assertEqual(result["ordered_team_ids"], ["A", "B"])

    def test_two_club_overall_goal_difference_is_second_criterion(self):
        result = rank_segunda_two_club_tie([
            club("A", 0, 3, 20, 80),
            club("B", 0, 1, 60, 10),
        ])
        self.assertEqual(result["ordered_team_ids"], ["A", "B"])

    def test_two_club_goals_scored_is_third_criterion(self):
        result = rank_segunda_two_club_tie([
            club("A", 0, 0, 35, 80),
            club("B", 0, 0, 31, 10),
        ])
        self.assertEqual(result["ordered_team_ids"], ["A", "B"])

    def test_two_club_lower_fair_play_rank_is_better(self):
        result = rank_segunda_two_club_tie([
            club("A", 0, 0, 30, 12),
            club("B", 0, 0, 30, 8),
        ])
        self.assertEqual(result["ordered_team_ids"], ["B", "A"])

    def test_two_club_complete_tie_requires_neutral_venue_decider(self):
        result = rank_segunda_two_club_tie([
            club("A", 0, 0, 30, 10),
            club("B", 0, 0, 30, 10),
        ])
        self.assertEqual(result["status"], "NEUTRAL_VENUE_DECIDER_REQUIRED")
        self.assertEqual(result["ordered_team_ids"], [])

    def test_missing_tie_break_evidence_does_not_invent_order(self):
        result = rank_segunda_two_club_tie([
            {"team_id": "A", "head_to_head_goal_difference": 1},
            {"team_id": "B", "head_to_head_goal_difference": -1},
        ])
        self.assertEqual(result["status"], "UNRESOLVED_REQUIRED_TIE_BREAK_EVIDENCE_MISSING")

    def test_multi_club_unique_mini_table_points_decide_order(self):
        rows = [
            dict(club("A", 1, 0, 30, 20), mini_table_points=6),
            dict(club("B", 0, 0, 30, 20), mini_table_points=3),
            dict(club("C", -1, 0, 30, 20), mini_table_points=0),
        ]
        result = rank_segunda_multi_club_tie(rows)
        self.assertEqual(result["status"], "ORDERED_BY_UNIQUE_MINI_TABLE_POINTS")
        self.assertEqual(result["ordered_team_ids"], ["A", "B", "C"])

    def test_multi_club_two_remaining_tied_use_two_club_criteria(self):
        rows = [
            dict(club("A", 2, 0, 30, 20), mini_table_points=4),
            dict(club("B", -2, 0, 30, 20), mini_table_points=4),
            dict(club("C", 0, 0, 30, 20), mini_table_points=1),
        ]
        result = rank_segunda_multi_club_tie(rows)
        self.assertEqual(result["status"], "ORDERED_BY_MINI_TABLE_THEN_TWO_CLUB_CRITERIA")
        self.assertEqual(result["ordered_team_ids"], ["A", "B", "C"])

    def test_more_than_two_mini_table_tied_clubs_remain_unresolved(self):
        rows = [
            dict(club("A", 1, 0, 30, 20), mini_table_points=4),
            dict(club("B", 0, 0, 30, 20), mini_table_points=4),
            dict(club("C", -1, 0, 30, 20), mini_table_points=4),
        ]
        result = rank_segunda_multi_club_tie(rows)
        self.assertEqual(result["status"], "UNRESOLVED_ARTICLE_17_MULTI_CLUB_MINI_TABLE_TIE")
        self.assertEqual(result["ordered_team_ids"], [])


class SegundaEventAndScopeTests(unittest.TestCase):
    def test_explicit_deduction_event_is_applied_only_to_exact_team_and_season(self):
        result = apply_explicit_points_deduction_events(
            [{"team_id": "A", "points_before_deductions": 20},
             {"team_id": "B", "points_before_deductions": 18}],
            [{
                "competition": "Segunda División", "season": "2026/27",
                "team_id": "A", "points_delta": -4,
                "effective_at": "2026-11-20T12:00:00Z",
                "decision_ref": "RFEF-decision-001",
                "source_url": "https://rfef.es/example/decision",
            }],
            competition="Segunda División", season="2026/27",
        )
        self.assertEqual(result["rows"][0]["points_after_explicit_deductions"], 16)
        self.assertEqual(result["rows"][1]["points_after_explicit_deductions"], 18)
        self.assertEqual(result["policy"], "EXPLICIT_SOURCE_BACKED_EVENTS_ONLY_NO_ARITHMETIC_INFERENCE")

    def test_absence_of_deduction_event_is_not_evidence_of_no_deduction(self):
        result = apply_explicit_points_deduction_events(
            [{"team_id": "A", "points_before_deductions": 20}],
            [],
            competition="Segunda División", season="2026/27",
        )
        row = result["rows"][0]
        self.assertEqual(row["points_after_explicit_deductions"], 20)
        self.assertEqual(row["deduction_event_status"], "NO_EXPLICIT_EVENT_IN_INPUT")
        self.assertTrue(row["absence_of_event_is_not_proof_of_no_deduction"])

    def test_deduction_event_without_timezone_or_source_is_rejected(self):
        event = {
            "competition": "Segunda División", "season": "2026/27",
            "team_id": "A", "points_delta": -4,
            "effective_at": "2026-11-20T12:00:00",
            "decision_ref": "RFEF-decision-001",
            "source_url": "https://rfef.es/example/decision",
        }
        with self.assertRaisesRegex(ValueError, "timezone"):
            apply_explicit_points_deduction_events(
                [{"team_id": "A", "points_before_deductions": 20}], [event],
                competition="Segunda División", season="2026/27",
            )

    def test_wrong_competition_or_season_deduction_event_is_rejected(self):
        event = {
            "competition": "Primera División", "season": "2026/27",
            "team_id": "A", "points_delta": -4,
            "effective_at": "2026-11-20T12:00:00Z",
            "decision_ref": "RFEF-decision-001",
            "source_url": "https://rfef.es/example/decision",
        }
        with self.assertRaisesRegex(ValueError, "scope mismatch"):
            apply_explicit_points_deduction_events(
                [{"team_id": "A", "points_before_deductions": 20}], [event],
                competition="Segunda División", season="2026/27",
            )

    def test_article31_continuation_window_does_not_auto_schedule(self):
        result = classify_segunda_suspended_match(True)
        self.assertEqual(result["status"], "CONTINUATION_WITHIN_24H_WINDOW_IF_POSSIBLE")
        self.assertFalse(result["auto_schedule"])

    def test_article31_persistent_cause_requires_laliga_decision(self):
        result = classify_segunda_suspended_match(False)
        self.assertEqual(
            result["status"],
            "NEW_DATE_REQUIRES_LALIGA_DECISION_AFTER_HEARING_CLUBS_AND_RFEF",
        )
        self.assertFalse(result["auto_schedule"])

    def test_unknown_postponement_cause_keeps_timing_unresolved(self):
        self.assertEqual(
            classify_segunda_suspended_match(None)["status"],
            "POSTPONEMENT_TIMING_UNRESOLVED",
        )

    def test_regular_and_playoff_tables_remain_separate(self):
        regular = classify_segunda_table_scope("Segunda División", "2026/27", "regular_league")
        playoff = classify_segunda_table_scope("Segunda División", "2026/27", "promotion_playoff")
        self.assertEqual(regular["table_scope"], "REGULAR_LEAGUE_CLASSIFICATION_42_MATCHDAYS_HOME_AND_AWAY")
        self.assertEqual(playoff["table_scope"], "PROMOTION_PLAYOFF_SEPARATE_SCOPE")
        self.assertNotEqual(regular["table_scope"], playoff["table_scope"])

    def test_other_competitions_do_not_inherit_segunda_rules(self):
        result = classify_segunda_table_scope("Primera División", "2026/27", "regular_league")
        self.assertEqual(result["status"], "UNKNOWN_COMPETITION_OR_SEASON_SCOPE")
        self.assertIsNone(result["table_scope"])


class DFLTwoClubTieTests(unittest.TestCase):
    def test_live_table_uses_goal_difference_then_goals_scored(self):
        result = rank_dfl_two_club_tie(
            [
                {"team_id": "A", "overall_goal_difference": 4, "overall_goals_scored": 10},
                {"team_id": "B", "overall_goal_difference": 2, "overall_goals_scored": 20},
            ],
            both_direct_fixtures_played=False,
        )
        self.assertEqual(result["status"], "ORDERED_BY_DFL_LIVE_CRITERIA")
        self.assertEqual(result["ordered_team_ids"], ["A", "B"])

    def test_tied_live_criteria_share_position_before_both_direct_fixtures(self):
        result = rank_dfl_two_club_tie(
            [
                {"team_id": "A", "overall_goal_difference": 4, "overall_goals_scored": 10},
                {"team_id": "B", "overall_goal_difference": 4, "overall_goals_scored": 10},
            ],
            both_direct_fixtures_played=False,
        )
        self.assertEqual(
            result["status"],
            "SHARED_TABLE_POSITION_BOTH_DIRECT_FIXTURES_NOT_COMPLETED",
        )
        self.assertEqual(result["ordered_team_ids"], [])

    def test_head_to_head_goal_difference_applies_after_both_fixtures(self):
        result = rank_dfl_two_club_tie(
            [
                {"team_id": "A", "overall_goal_difference": 4, "overall_goals_scored": 10,
                 "head_to_head_goal_difference": 1, "head_to_head_away_goals": 0, "total_away_goals": 3},
                {"team_id": "B", "overall_goal_difference": 4, "overall_goals_scored": 10,
                 "head_to_head_goal_difference": 0, "head_to_head_away_goals": 1, "total_away_goals": 5},
            ],
            both_direct_fixtures_played=True,
        )
        self.assertEqual(result["status"], "ORDERED_BY_DFL_DIRECT_COMPARISON_CRITERIA")
        self.assertEqual(result["ordered_team_ids"], ["A", "B"])

    def test_missing_later_criteria_remain_unresolved(self):
        result = rank_dfl_two_club_tie(
            [
                {"team_id": "A", "overall_goal_difference": 4, "overall_goals_scored": 10},
                {"team_id": "B", "overall_goal_difference": 4, "overall_goals_scored": 10},
            ],
            both_direct_fixtures_played=True,
        )
        self.assertEqual(result["status"], "UNRESOLVED_REQUIRED_TIE_BREAK_EVIDENCE_MISSING")
        self.assertEqual(result["ordered_team_ids"], [])

    def test_final_complete_tie_requires_neutral_venue_decider(self):
        common = {
            "overall_goal_difference": 4, "overall_goals_scored": 10,
            "head_to_head_goal_difference": 0, "head_to_head_away_goals": 1,
            "total_away_goals": 3,
        }
        result = rank_dfl_two_club_tie(
            [dict(common, team_id="A"), dict(common, team_id="B")],
            both_direct_fixtures_played=True,
            classification_stage="final_classification",
        )
        self.assertEqual(result["status"], "NEUTRAL_VENUE_DECIDER_REQUIRED")
        self.assertEqual(result["ordered_team_ids"], [])

    def test_complete_live_season_tie_never_invokes_neutral_venue_decider(self):
        common = {
            "overall_goal_difference": 4, "overall_goals_scored": 10,
            "head_to_head_goal_difference": 0, "head_to_head_away_goals": 1,
            "total_away_goals": 3,
        }
        result = rank_dfl_two_club_tie(
            [dict(common, team_id="A"), dict(common, team_id="B")],
            both_direct_fixtures_played=True,
        )
        self.assertEqual(result["status"], "SHARED_TABLE_POSITION_ALL_IN_SEASON_CRITERIA_EXHAUSTED")

    def test_missing_team_or_duplicate_identity_is_rejected(self):
        result = rank_dfl_two_club_tie(
            [
                {"team_id": "A", "overall_goal_difference": 4, "overall_goals_scored": 10},
                {"team_id": "A", "overall_goal_difference": 2, "overall_goals_scored": 9},
            ],
            both_direct_fixtures_played=False,
        )
        self.assertEqual(result["status"], "INVALID_TEAM_IDENTITY")

    def test_non_boolean_head_to_head_completion_is_rejected(self):
        result = rank_dfl_two_club_tie(
            [{"team_id": "A"}, {"team_id": "B"}],
            both_direct_fixtures_played="yes",
        )
        self.assertEqual(result["status"], "INVALID_HEAD_TO_HEAD_COMPLETION_FLAG")

    def test_unknown_stage_is_not_inferred(self):
        result = rank_dfl_two_club_tie(
            [{"team_id": "A"}, {"team_id": "B"}],
            both_direct_fixtures_played=False,
            classification_stage="playoff",
        )
        self.assertEqual(result["status"], "UNKNOWN_CLASSIFICATION_STAGE")


class PrimeraRuleTests(unittest.TestCase):
    def test_primera_extract_records_2026_27_single_group_and_article10_rules(self):
        path = ROOT / "data/verification/layer6_rfef_primera_rule_extract_2026-12-01.json"
        extract = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(extract["competition"], "Primera División")
        self.assertEqual(extract["season"], "2026/27")
        self.assertEqual(extract["articles"]["6"]["teams"], 20)
        self.assertEqual(extract["articles"]["6"]["grouping"], "SINGLE_GROUP")
        self.assertEqual(extract["articles"]["7"]["regular_matchdays"], 38)
        self.assertEqual(
            extract["articles"]["10"]["two_clubs_tied_on_points"],
            [
                "HEAD_TO_HEAD_GOAL_DIFFERENCE",
                "OVERALL_COMPETITION_GOAL_DIFFERENCE",
                "OVERALL_GOALS_SCORED",
                "FAIR_PLAY_CLASSIFICATION",
                "RFEF_DESIGNATED_NEUTRAL_VENUE_MATCH",
            ],
        )
        self.assertEqual(
            extract["evidence_limits"]["head_to_head_completion_timing"],
            "NOT_SPECIFIED_IN_ARTICLE_10",
        )
        self.assertFalse(extract["evidence_limits"]["provider_rule_equivalence_approved"])

    def test_primera_two_club_article10_uses_same_order_as_segunda_article17(self):
        rows = [
            club("A", 2, -10, 20, 80),
            club("B", -2, 20, 60, 10),
        ]
        primera = rank_primera_two_club_tie(
            rows, competition="Primera División", season="2026/27"
        )
        segunda = rank_segunda_two_club_tie(rows)
        self.assertEqual(primera["ordered_team_ids"], segunda["ordered_team_ids"])
        self.assertEqual(primera["status"], "ORDERED_BY_ARTICLE_10_TWO_CLUB_CRITERIA")
        self.assertEqual(segunda["status"], "ORDERED_BY_ARTICLE_17_TWO_CLUB_CRITERIA")
        self.assertEqual(primera["ordered_team_ids"], ["A", "B"])

    def test_primera_multi_club_article10_preserves_mini_table_stop_condition(self):
        rows = [
            dict(club("A", 2, 0, 30, 20), mini_table_points=4),
            dict(club("B", -2, 0, 30, 20), mini_table_points=4),
            dict(club("C", 0, 0, 30, 20), mini_table_points=1),
        ]
        result = rank_primera_multi_club_tie(
            rows, competition="Primera División", season="2026/27"
        )
        self.assertEqual(result["status"], "ORDERED_BY_MINI_TABLE_THEN_TWO_CLUB_CRITERIA")
        self.assertEqual(result["ordered_team_ids"], ["A", "B", "C"])

    def test_primera_evaluator_rejects_other_competition_or_season(self):
        result = rank_primera_two_club_tie(
            [club("A", 1, 0, 10, 1), club("B", -1, 0, 10, 2)],
            competition="Segunda División",
            season="2026/27",
        )
        self.assertEqual(result["status"], "UNSUPPORTED_COMPETITION_OR_SEASON_SCOPE")
        self.assertEqual(result["ordered_team_ids"], [])

    def test_primera_table_scope_is_one_group_without_split_or_playoff(self):
        regular = classify_primera_table_scope(
            "Primera División", "2026/27", "regular_league"
        )
        self.assertEqual(
            regular["table_scope"],
            "SINGLE_GROUP_20_CLUBS_38_MATCHDAYS_HOME_AND_AWAY",
        )
        playoff = classify_primera_table_scope(
            "Primera División", "2026/27", "promotion_playoff"
        )
        self.assertEqual(playoff["status"], "UNKNOWN_STAGE_NOT_INFERRED")
        self.assertIsNone(playoff["table_scope"])


if __name__ == "__main__":
    unittest.main()
