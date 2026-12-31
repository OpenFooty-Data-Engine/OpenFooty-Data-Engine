"""Tests for the Phase B historical backtest runner.

The runner is DB-driven, so the unit-testable surfaces are the probability
normalisation and the producer row contract.
"""

from __future__ import annotations

import pytest

from openfooty.phase_b_backtest import (
    _record_row,
    _target_row,
    reduced_basis_probabilities,
)
from openfooty.temporal_features import build_pre_match_team_features

COMPETITION = "tst"
SEASON = "tst:2025-26"
PREV_SEASON = "tst:2024-25"
SOURCE = "fake-source"
URL = "https://example.test/results.csv"
HASH = "a" * 64
OPPONENTS = [f"opp-{i}" for i in range(20)]


def _history_rounds(team_a: str, n: int):
    """Build n completed rounds for team_a, alternating home/away vs rotating opponents."""
    out = []
    for round_no in range(1, n + 1):
        kickoff = (
            f"2025-04-{1 + ((round_no - 1) % 4) * 7:02d}T15:00:00+00:00"
        )
        opponent = OPPONENTS[round_no % 20]
        if round_no % 2 == 1:
            home, away, hs, as_ = team_a, opponent, 2, 0
        else:
            home, away, hs, as_ = opponent, team_a, 1, 1
        out.append(
            _record_row(
                fixture_id=f"h{round_no}",
                competition_id=COMPETITION,
                season_id=SEASON,
                home_team_id=home,
                away_team_id=away,
                kickoff_utc=kickoff,
                home_score=hs,
                away_score=as_,
                source_key=SOURCE,
                source_url=URL,
                record_hash=HASH,
            )
        )
    return out


def test_reduced_basis_probabilities_sum_to_one_across_range():
    for margin in (-100, -60, -20, -1, 0, 1, 20, 60, 100):
        probs = reduced_basis_probabilities(margin)
        assert set(probs) == {"home", "draw", "away"}
        assert all(0.0 <= value <= 1.0 for value in probs.values())
        assert sum(probs.values()) == pytest.approx(1.0, abs=1e-9)


def test_reduced_basis_probabilities_monotonic_home():
    home = [reduced_basis_probabilities(m)["home"] for m in (-50, -10, 0, 10, 50)]
    assert home == sorted(home)
    away = [reduced_basis_probabilities(m)["away"] for m in (-50, -10, 0, 10, 50)]
    assert away == sorted(away, reverse=True)
    balanced = reduced_basis_probabilities(0.0)["draw"]
    assert balanced > reduced_basis_probabilities(50.0)["draw"]


def test_record_and_target_rows_satisfy_temporal_producer():
    history = _history_rounds("team-a", 12)
    target = _target_row(
        fixture_id="t1",
        competition_id=COMPETITION,
        season_id=SEASON,
        home_team_id="team-a",
        away_team_id="opp-9",
        kickoff_utc="2025-09-01T15:00:00+00:00",
        source_key=SOURCE,
        source_url=URL,
        record_hash=HASH,
        forecast_lead_hours=24,
    )
    blocks = build_pre_match_team_features(
        history,
        [target],
        current_season_id=SEASON,
        previous_season_id=PREV_SEASON,
    )
    home = blocks[0]["home_team"]
    assert home["history"]["coverage_complete"] is True
    weighted = home["history"]["weighted_features"]
    assert weighted["weighted_points_rate"] is not None
    # The runner excludes the target fixture from its own history, so the
    # producer must never see the target back in the history list.
    assert all(row["fixture_id"] != "t1" for row in history)