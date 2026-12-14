import json
import unittest

from openfooty.dynamic_team_strength import (
    INITIAL_TEAM_VARIANCE,
    DynamicTeamStrengthState,
    build_state_snapshot,
    update_with_match,
)


def _observation(home, away, home_goals, away_goals, kickoff, match_id=None, weight=1.0):
    return {
        "home_team_id": home,
        "away_team_id": away,
        "home_goals": home_goals,
        "away_goals": away_goals,
        "kickoff_at_utc": kickoff,
        "match_id": match_id or f"{home}-{away}-{kickoff}",
        "weight": weight,
    }


class DynamicTeamStrengthTests(unittest.TestCase):
    def test_initial_state_uses_priors(self):
        state = DynamicTeamStrengthState()
        team = state.team("A")
        self.assertEqual(team.attack, 0.0)
        self.assertEqual(team.defense, 0.0)
        self.assertEqual(team.attack_variance, INITIAL_TEAM_VARIANCE)

    def test_home_win_moves_attack_and_defence(self):
        state = DynamicTeamStrengthState()
        update_with_match(
            state, home_team_id="H", away_team_id="A", home_goals=3, away_goals=0
        )
        self.assertGreater(state.teams["H"].attack, 0.0)
        self.assertLess(state.teams["A"].attack, 0.0)
        self.assertLess(state.teams["A"].defense, 0.0)
        self.assertGreater(state.teams["H"].defense, 0.0)

    def test_uncertainty_decreases_after_observation(self):
        state = DynamicTeamStrengthState()
        update_with_match(
            state, home_team_id="H", away_team_id="A", home_goals=2, away_goals=1
        )
        self.assertLess(state.teams["H"].attack_variance, INITIAL_TEAM_VARIANCE)
        self.assertLess(state.teams["A"].defense_variance, INITIAL_TEAM_VARIANCE)

    def test_reliability_weight_controls_the_update(self):
        strong = DynamicTeamStrengthState()
        weak = DynamicTeamStrengthState()
        update_with_match(
            strong, home_team_id="H", away_team_id="A", home_goals=4, away_goals=0, weight=1.0
        )
        update_with_match(
            weak, home_team_id="H", away_team_id="A", home_goals=4, away_goals=0, weight=0.2
        )
        self.assertGreater(
            abs(strong.teams["H"].attack), abs(weak.teams["H"].attack)
        )

    def test_snapshot_excludes_future_observations(self):
        snapshot = build_state_snapshot(
            [
                _observation("H", "A", 2, 0, "2026-01-01T15:00:00Z"),
                _observation("H", "B", 1, 1, "2026-02-01T15:00:00Z"),
            ],
            as_of_utc="2026-01-15T00:00:00Z",
        )
        self.assertEqual(len(snapshot["updates"]), 1)
        self.assertNotIn("B", snapshot["teams"])

    def test_snapshot_is_reproducible(self):
        observations = [
            _observation("H", "A", 2, 0, "2026-01-01T15:00:00Z"),
            _observation("A", "H", 1, 1, "2026-01-08T15:00:00Z"),
        ]
        first = build_state_snapshot(observations, updated_at_utc="2026-01-10T00:00:00Z")
        second = build_state_snapshot(observations, updated_at_utc="2026-01-10T00:00:00Z")
        self.assertEqual(first["snapshot_sha256"], second["snapshot_sha256"])
        self.assertEqual(first["state_version"], "dynamic-team-strength-v1")

    def test_snapshot_round_trips_through_json(self):
        snapshot = build_state_snapshot(
            [_observation("H", "A", 2, 0, "2026-01-01T15:00:00Z")],
            updated_at_utc="2026-01-02T00:00:00Z",
        )
        restored = json.loads(json.dumps(snapshot))
        self.assertEqual(restored["snapshot_sha256"], snapshot["snapshot_sha256"])
        self.assertIn("H", restored["teams"])
        self.assertEqual(restored["updates"][0]["home_goals"], 2)

    def test_empty_observations_produce_empty_teams(self):
        snapshot = build_state_snapshot([], updated_at_utc="2026-01-01T00:00:00Z")
        self.assertEqual(snapshot["teams"], {})
        self.assertEqual(snapshot["updates"], [])

    def test_invalid_weight_is_rejected(self):
        state = DynamicTeamStrengthState()
        with self.assertRaises(ValueError):
            update_with_match(
                state, home_team_id="H", away_team_id="A", home_goals=1, away_goals=0, weight=0.0
            )


if __name__ == "__main__":
    unittest.main()
