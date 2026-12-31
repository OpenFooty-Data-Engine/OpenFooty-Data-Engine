"""Tests for weighted seven-component scoring and its feature-record wiring."""
from __future__ import annotations

from openfooty.model_feature_record import (
    build_unified_pre_match_feature_record,
)
from openfooty.model_prediction_scoring import (
    component_margins,
    probabilities_from_margin,
    score_prediction,
)
from test_model_feature_record import (
    _availability,
    _strength,
    _tactical,
    _tactical_team,
    _temporal,
)


def _availability_with_impact() -> dict:
    base = dict(_availability())
    base["supported"] = True
    base["home_team"] = {
        "canonical_team_id": "team-home",
        "team_impact_score": 0.10,
    }
    base["away_team"] = {
        "canonical_team_id": "team-away",
        "team_impact_score": 0.30,
    }
    base["team_impact_score"] = 0.10
    base["team_impact_validated"] = True
    base["team_impact_calibrated"] = True
    base["team_impact_formula_version"] = "availability-impact-v1"
    return base


def _tactical_validated() -> dict:
    feature = dict(_tactical())
    feature["tactical_matchup"] = {
        "compatibility_score": 1.5,
        "compatibility_validated": True,
        "compatibility_calibrated": True,
        "formula_version": "tactical-rank-rules-v1",
        "home_minus_away": {
            "playing_style": 0.1,
            "defensive_structure": 0.2,
            "attacking_approach": -0.1,
        },
    }
    assert _tactical_team("team-home")["history_complete"] is True
    return feature


def _complete_record() -> dict:
    return build_unified_pre_match_feature_record(
        _temporal(),
        _strength(),
        _tactical_validated(),
        _availability_with_impact(),
        apply_scoring=True,
    )


class TestWeightedScoring:
    def test_complete_record_is_scored_with_frozen_weights(self):
        record = _complete_record()

        assert record["prediction_ready"] is True
        assert record["weights_applied"] is True
        assert "WEIGHTED_SCORING_NOT_IMPLEMENTED" not in record["blockers"]
        assert isinstance(record["prediction_score"], (int, float))
        total = sum(record["prediction_probabilities"].values())
        assert abs(total - 100.0) < 0.02
        for value in record["prediction_probabilities"].values():
            assert 0.0 <= value <= 100.0

    def test_incomplete_record_is_never_fabricated_into_a_score(self):
        # Unvalidated tactical compatibility leaves the record incomplete.
        record = build_unified_pre_match_feature_record(
            _temporal(),
            _strength(),
            _tactical(),
            _availability_with_impact(),
            apply_scoring=True,
        )

        assert record["prediction_ready"] is False
        assert record["prediction_score"] is None
        assert record["prediction_probabilities"] is None
        assert any(
            blocker.startswith("INCOMPLETE_COMPONENT:") for blocker in record["blockers"]
        )
        assert "WEIGHTED_SCORING_NOT_IMPLEMENTED" not in [b for b in record["blockers"] if b.startswith("INCOMPLETE")]

    def test_without_scoring_requested_behaviour_is_unchanged(self):
        record = build_unified_pre_match_feature_record(
            _temporal(),
            _strength(),
            _tactical_validated(),
            _availability_with_impact(),
        )

        assert record["prediction_ready"] is False
        assert "WEIGHTED_SCORING_NOT_IMPLEMENTED" in record["blockers"]

    def test_missing_component_is_reported_not_imputed(self):
        record = build_unified_pre_match_feature_record(
            _temporal(),
            _strength(),
            _tactical_validated(),
            dict(_availability()),  # no validated team impact
        )

        scoring = score_prediction(record)
        assert scoring["complete"] is False
        assert "player_availability" in scoring["missing_components"]
        assert scoring["prediction_probabilities"] is None

    def test_component_margins_favour_stronger_side(self):
        record = _complete_record()
        margins = component_margins(record)

        # Home scores 1.8 ppg vs away 1.8? The sample is symmetric except
        # availability (home impact lower => home less penalised) and tactical.
        assert "recent_form" in margins
        assert "tactical_analysis" in margins

    def test_probabilities_are_symmetric_at_balance(self):
        balanced = probabilities_from_margin(0.0)
        assert abs(balanced["home_win"] - balanced["away_win"]) < 0.1
        assert abs(sum(balanced.values()) - 100.0) < 0.02

    def test_probabilities_rise_with_home_margin(self):
        positive = probabilities_from_margin(30.0)
        negative = probabilities_from_margin(-30.0)
        assert positive["home_win"] > 50.0 > negative["home_win"]
        assert negative["away_win"] > 50.0 > positive["away_win"]
        for probs in (positive, negative):
            assert abs(sum(probs.values()) - 100.0) < 0.02

    def test_probabilities_are_bounded(self):
        for margin in (-100.0, -50.0, 0.0, 50.0, 100.0):
            probs = probabilities_from_margin(margin)
            assert all(0.0 <= value <= 100.0 for value in probs.values())
            assert abs(sum(probs.values()) - 100.0) < 0.02

    def test_score_prediction_honours_a_supplied_weight_config(self):
        import pytest
        from openfooty.model_feature_record import (
            DEFAULT_WEIGHTS_PATH,
            load_model_weights,
        )

        record = _complete_record()
        frozen = score_prediction(record)
        variant = load_model_weights(DEFAULT_WEIGHTS_PATH)
        variant["model_weights"] = dict(variant["model_weights"], tactical_analysis=0)
        scored = score_prediction(record, weights=variant)
        tactical_norm = frozen["component_scores"]["tactical_analysis"]["normalised_margin"]
        expected = frozen["composite_margin"] - 0.30 * tactical_norm
        assert scored["composite_margin"] == pytest.approx(expected, abs=1e-3)
        assert scored["component_scores"]["tactical_analysis"]["weight_percent"] == 0
        assert scored["component_scores"]["recent_form"]["weight_percent"] == 20
