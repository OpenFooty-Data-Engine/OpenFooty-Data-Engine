import pytest

from openfooty.challenger_research import (
    compare_candidates,
    evaluate_challenger_on_history,
    score_candidate,
    variant_weights,
)
from openfooty.model_feature_record import load_model_weights


def _frozen_weights():
    return load_model_weights()


def _feature_record(home_points_rate=2.4, away_points_rate=1.1):
    return {
        "fixture_id": "eng.1:fx",
        "components": {
            "recent_form": {
                "home": {"weighted_points_rate": home_points_rate},
                "away": {"weighted_points_rate": away_points_rate},
            },
            "goals_scored": {
                "home_weighted_goals_for_per_match": 2.0,
                "away_weighted_goals_for_per_match": 1.0,
            },
            "goals_conceded": {
                "home_weighted_goals_against_per_match": 0.9,
                "away_weighted_goals_against_per_match": 1.5,
            },
            "home_away": {
                "home_team_home_venue": {"weighted_features": {"weighted_points_rate": 1.6}},
                "away_team_away_venue": {"weighted_features": {"weighted_points_rate": 1.2}},
            },
            "strength_of_schedule": {
                "home": {"weighted_strength_of_schedule": 2.0},
                "away": {"weighted_strength_of_schedule": 1.8},
            },
            "player_availability": {
                "observations": {
                    "home_team": {"team_impact_score": 0.7},
                    "away_team": {"team_impact_score": 0.3},
                }
            },
            "tactical_analysis": {
                "tactical_compatibility": {"status": {"complete": True}, "score": 2.0}
            },
        },
        "evidence_refs": ["evidence-1"],
    }


def test_variant_weights_never_mutates_base_and_keeps_sum():
    base = _frozen_weights()
    variant = variant_weights(base, {"recent_form": 30.0}, config_id="challenger-a")
    assert base["model_weights"]["recent_form"] != 30.0
    assert variant["model_weights"]["recent_form"] == 30.0
    assert variant["challenger_of"] == base.get("config_id")
    assert sum(variant["model_weights"].values()) == pytest.approx(100.0)


def test_variant_weights_rejects_unknown_component():
    with pytest.raises(ValueError, match="unknown component"):
        variant_weights(_frozen_weights(), {"made_up": 10.0}, config_id="bad")


def test_variant_weights_rejects_bad_sum():
    with pytest.raises(ValueError, match="leave no room to renormalise"):
        variant_weights(_frozen_weights(), {"recent_form": 200.0}, config_id="bad")


def test_variant_weights_requires_config_id():
    with pytest.raises(ValueError, match="config_id"):
        variant_weights(_frozen_weights(), {}, config_id=" ")


def test_score_candidate_complete_home_favoured():
    frozen = _frozen_weights()
    variant = variant_weights(frozen, {"recent_form": 40.0}, config_id="challenger-home")
    scoring = score_candidate(_feature_record(), variant)
    assert scoring["complete"] is True
    probs = scoring["challenger_probs"]
    assert probs["home_win"] > probs["away_win"]
    assert sum(probs.values()) == pytest.approx(100.0, abs=1e-3)


def test_evaluate_challenger_on_history_metrics():
    frozen = _frozen_weights()
    variant = variant_weights(frozen, {"recent_form": 40.0}, config_id="challenger-home")
    rows = [
        {"fixture_id": f"fx-{i}", "feature_record": _feature_record(), "actual_outcome": "home_win"}
        for i in range(10)
    ]
    report = evaluate_challenger_on_history(rows, variant)
    assert report["complete"] == 10
    assert report["metrics"]["accuracy"] >= 0.5
    assert report["metrics"]["brier_score"] > 0
    assert report["metrics"]["log_loss"] > 0


def test_evaluate_challenger_rejects_bad_actual():
    frozen = _frozen_weights()
    rows = [
        {"fixture_id": "fx-0", "feature_record": _feature_record(), "actual_outcome": "surprise"}
    ]
    with pytest.raises(ValueError, match="actual_outcome"):
        evaluate_challenger_on_history(rows, frozen)


def test_compare_candidates_reports_deltas():
    weighted = variant_weights(_frozen_weights(), {"recent_form": 40.0}, config_id="c1")
    baseline = evaluate_challenger_on_history(
        [{"feature_record": _feature_record(), "actual_outcome": "home_win"} for _ in range(5)],
        _frozen_weights(),
    )
    challenger = evaluate_challenger_on_history(
        [{"feature_record": _feature_record(), "actual_outcome": "home_win"} for _ in range(5)],
        weighted,
    )
    comparison = compare_candidates(baseline, challenger, challenger_config_id="c1")
    assert comparison["comparable"] is True
    assert comparison["decision"] == "research_only_no_promotion"
    assert comparison["deltas_challenger_minus_baseline"]["brier_score"] is not None


def test_compare_candidates_uncomparable_when_no_metrics():
    comparison = compare_candidates({"metrics": None}, {"metrics": None}, challenger_config_id="x")
    assert comparison["comparable"] is False
