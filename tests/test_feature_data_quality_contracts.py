import json
from pathlib import Path


def test_feature_data_quality_contracts_preserve_model_and_missingness_rules():
    root = Path(__file__).parents[1]
    spec = json.loads(
        (root / "data/feature_data_quality_contracts_2026-11-27.json").read_text(
            encoding="utf-8"
        )
    )
    assert spec["status"] == "SPECIFIED_WITH_EXISTING_PARTIAL_IMPLEMENTATION_NOT_COMPLETE"
    assert spec["target_layers"] == [6, 7, 8]
    controls = spec["common_controls"]
    assert controls["no_missing_value_imputation"] is True
    assert controls["no_zero_substitution_for_missing_metrics"] is True
    assert controls["no_silent_window_extension"] is True
    assert controls["no_missing_component_weight_renormalization"] is True
    assert controls["no_automatic_fuzzy_identity_links"] is True
    assert spec["contracts"]["team_performance"]["rolling_window"] == {
        "exact_match_count": 10,
        "latest_5_weight": 0.6,
        "previous_5_weight": 0.4,
        "only_explicitly_final_matches": True,
        "if_fewer_than_10": "NOT_READY",
        "silent_window_extension": False,
        "missing_match_imputation": False,
    }
    weights = spec["model_contract"]["weights"]
    assert weights["recent_form"] == 0.20
    assert weights["goals_scored"] == 0.10
    assert weights["goals_conceded"] == 0.10
    assert weights["home_away"] == 0.10
    assert weights["strength_of_schedule"] == 0.15
    assert weights["player_availability"] == 0.05
    assert weights["tactical_analysis"] == 0.30
    assert round(sum(weights["tactical_components"].values()), 2) == 0.30
    assert spec["model_contract"]["missing_component_policy"].startswith("NOT_READY")
    assert all(value.startswith("PARTIAL IMPLEMENTATION") for value in spec["layer_acceptance"].values())
