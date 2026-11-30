import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "diagnostics" / "model_feature_readiness_review_2026-11-30.json"
WEIGHTS = ROOT / "config" / "model_feature_weights.json"
LAYER6 = ROOT / "data" / "verification" / "layer6_standings_validation_update_2026-11-29.json"
LAYER7 = ROOT / "data" / "verification" / "datasportsapi_official_statistics_consolidated_2026-11-28.json"
LAYER8 = ROOT / "data" / "verification" / "layer8_prematch_availability_aggregate_2026-11-29.json"
TACTICAL = ROOT / "data" / "verification" / "tactical_compatibility_validation_2026-11-27.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_readiness_review_preserves_original_model_weights_and_history_policy():
    report = read(REPORT)
    weights = read(WEIGHTS)
    model = report["model_contract"]

    assert model["model_weights_percent"] == weights["model_weights"]
    assert model["tactical_subweights_percent"] == weights["tactical_subweights"]
    assert model["history_window_matches"] == weights["history_window"] == 10
    assert model["latest_five_weight"] == weights["latest_five_weight"] == 0.6
    assert model["preceding_five_weight"] == weights["preceding_five_weight"] == 0.4
    assert model["weight_config_policy"] == weights["policy"]


def test_readiness_review_reconciles_layer6_layer7_and_layer8_evidence():
    report = read(REPORT)
    layer6 = read(LAYER6)
    layer7 = read(LAYER7)
    layer8 = read(LAYER8)

    assert report["layer6_evidence"]["status"] == layer6["decision"]["layer6_status"]
    assert report["layer6_evidence"]["same_date_official"]["rows"] == layer6["comparison_sets"][0]["rows"]
    assert report["layer7_evidence"]["completed_fixtures"] == layer7["scope"]["total_fixtures"]
    assert report["layer7_evidence"]["competitions"] == layer7["scope"]["unique_competitions"]
    assert report["layer7_evidence"]["comparison_records"]["total"] == layer7["totals"]["comparison_records"]
    assert report["layer7_evidence"]["comparison_records"]["conflicting"] == layer7["totals"]["conflicting_records"]
    assert report["layer7_evidence"]["scalar_values"]["conflicting"] == layer7["totals"]["conflicting_scalar_values"]
    assert report["layer8_evidence"]["datasportsapi"]["squad_player_records"] == layer8["totals"]["squad_player_records"]
    assert report["layer8_evidence"]["datasportsapi"]["players_with_injury_object"] == layer8["totals"]["players_with_injury_object"]
    assert report["layer8_evidence"]["datasportsapi"]["players_without_injury_object"] == layer8["totals"]["players_without_injury_object"]


def test_tactical_compatibility_and_player_impact_remain_fail_closed():
    report = read(REPORT)
    tactical = read(TACTICAL)
    compatibility = report["tactical_compatibility_evidence"]

    assert compatibility["decision"] == tactical["decision"]
    assert compatibility["training_matches"] == tactical["candidate_formula_v1"]["training_matches"]
    assert compatibility["holdout_matches"] == tactical["candidate_formula_v1"]["holdout_matches"]
    assert compatibility["compatibility_score_generated"] is False
    assert compatibility["tactical_compatibility_component_activated"] is False
    assert report["feature_components"]["player_availability"]["status"] == "OBSERVATIONS_ONLY_IMPACT_NOT_VALIDATED"
    assert report["layer8_evidence"]["fpl"]["player_records"] == 674
    assert report["layer8_evidence"]["fpl"]["missing_next_round_chance"] == 277


def test_model_readiness_remains_disabled_and_no_weights_or_values_are_changed():
    report = read(REPORT)
    controls = report["controls"]
    unified = report["unified_feature_record_readiness"]

    assert report["decision"] == "NOT_PREDICTION_READY; KEEP_WEIGHTED_SCORING_TRAINING_AND_PREDICTION_DISABLED"
    assert controls["original_model_weights_unchanged"] is True
    assert controls["missing_values_imputed"] is False
    assert controls["missing_component_weights_renormalized"] is False
    assert controls["training_enabled"] is False
    assert controls["prediction_enabled"] is False
    assert controls["production_feature_activation"] is False
    assert unified["weighted_scoring_implemented"] is False
    assert unified["prediction_ready"] is False
    assert unified["prediction_score"] is None
    assert unified["prediction_probabilities"] is None
