import json
from pathlib import Path


def test_model_feature_readiness_review_keeps_scoring_disabled():
    path = (
        Path(__file__).resolve().parents[1]
        / "diagnostics"
        / "model_feature_readiness_review_2026-11-26.json"
    )
    report = json.loads(path.read_text(encoding="utf-8"))

    assert report["model_contract"]["model_weights_percent"] == {
        "recent_form": 20,
        "goals_scored": 10,
        "goals_conceded": 10,
        "home_away": 10,
        "strength_of_schedule": 15,
        "player_availability": 5,
        "tactical_analysis": 30,
    }
    assert report["model_contract"]["tactical_subweights_percent"] == {
        "playing_style": 6,
        "defensive_structure": 7,
        "attacking_approach": 7,
        "tactical_compatibility": 10,
    }
    assert report["tactical_readiness"]["compatibility_score"] is None
    assert report["availability_readiness"]["team_impact_score"] is None
    assert report["unified_feature_record_readiness"]["weighted_scoring_implemented"] is False
    assert report["unified_feature_record_readiness"]["prediction_ready"] is False
    assert report["unified_feature_record_readiness"]["training_use"] is False
    assert report["model_contract"]["weight_config_policy"]["apply_weights"] is False
