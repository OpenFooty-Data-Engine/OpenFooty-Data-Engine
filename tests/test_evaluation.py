import pytest

from openfooty.evaluation import (
    _brier,
    build_evaluation_report,
)


EVALUATION_START = "2026-11-01T00:00:00Z"
EVALUATION_END = "2026-12-01T00:00:00Z"
EVALUATION_AS_OF = "2026-12-02T00:00:00Z"


def _baseline_results():
    outcomes = [
        ("home", 2, 0),
        ("home", 1, 0),
        ("home", 3, 1),
        ("home", 1, 0),
        ("draw", 1, 1),
        ("away", 0, 2),
    ]
    rows = []
    for index, (outcome, home, away) in enumerate(outcomes, start=1):
        rows.append({
            "fixture_id": f"baseline-{index}",
            "kickoff_utc": f"2026-10-{index:02d}T15:00:00Z",
            "status": "completed",
            "home_goals": home,
            "away_goals": away,
            "result_observed_at_utc": f"2026-10-{index:02d}T17:00:00Z",
            "source_id": "espn",
            "source_url": f"https://example.org/baseline/{index}",
            "record_hash": f"{index:064x}",
        })
    return rows


def _prediction(
    index,
    *,
    kickoff="2026-11-10T15:00:00Z",
    probabilities=None,
    home_goals=1,
    away_goals=0,
    model_version="model-v1",
    weight_config_id="openfooty-original-model-weights-v1",
):
    return {
        "prediction_id": f"prediction-{index}",
        "fixture_id": f"eng.1:fixture-{index}",
        "competition_id": "eng.1",
        "season_id": "2026",
        "home_team_id": f"home-{index}",
        "away_team_id": f"away-{index}",
        "kickoff_utc": kickoff,
        "prediction_created_at_utc": "2026-11-09T10:00:00Z",
        "feature_record_generated_at_utc": "2026-11-09T09:55:00Z",
        "feature_record_sha256": "a" * 64,
        "feature_record_prediction_ready": True,
        "prediction_ready": True,
        "model_version": model_version,
        "weight_config_id": weight_config_id,
        "probabilities": probabilities or {"home": 0.6, "draw": 0.25, "away": 0.15},
        "actual_result": {
            "status": "completed",
            "home_goals": home_goals,
            "away_goals": away_goals,
            "result_observed_at_utc": "2026-11-10T17:00:00Z",
            "source_id": "espn",
            "source_url": f"https://example.org/result/{index}",
            "record_hash": "b" * 64,
        },
    }


def _report(predictions=None, baseline=None):
    return build_evaluation_report(
        predictions or [
            _prediction(1, home_goals=2, away_goals=0),
            _prediction(2, home_goals=1, away_goals=1,
                        probabilities={"home": 0.2, "draw": 0.6, "away": 0.2}),
            _prediction(3, home_goals=0, away_goals=1,
                        probabilities={"home": 0.1, "draw": 0.2, "away": 0.7}),
        ],
        baseline if baseline is not None else _baseline_results(),
        evaluation_start_utc=EVALUATION_START,
        evaluation_end_utc=EVALUATION_END,
        evaluation_as_of_utc=EVALUATION_AS_OF,
    )


def test_multiclass_brier_score_uses_documented_sum_convention():
    assert _brier({"home": 1.0, "draw": 0.0, "away": 0.0}, "home") == 0.0
    assert _brier(
        {"home": 1 / 3, "draw": 1 / 3, "away": 1 / 3}, "home"
    ) == pytest.approx(2 / 3)


def test_report_computes_metrics_and_chronological_baseline():
    report = _report()
    assert report["prediction_count"] == 3
    assert report["baseline_training_match_count"] == 6
    assert report["model_version"] == "model-v1"
    assert report["metrics"]["accuracy"] == pytest.approx(1.0)
    assert report["metrics"]["brier_score"] >= 0
    assert report["metrics"]["log_loss"] >= 0
    assert report["metrics"]["calibration"]["bin_count"] == 10
    assert report["metrics"]["baseline"]["brier_skill_score"] is not None
    assert report["competition_season_breakdowns"][0]["competition_id"] == "eng.1"
    assert report["leakage_checks"]["chronological_holdout_only"] is True
    assert report["boundaries"]["model_weights_changed"] is False


def test_prediction_created_at_kickoff_is_rejected():
    prediction = _prediction(1)
    prediction["prediction_created_at_utc"] = prediction["kickoff_utc"]
    with pytest.raises(ValueError, match="created at/after kickoff"):
        _report([prediction])


def test_feature_record_created_after_kickoff_is_rejected():
    prediction = _prediction(1)
    prediction["feature_record_generated_at_utc"] = "2026-11-10T15:00:00Z"
    with pytest.raises(ValueError, match="created at/after kickoff"):
        _report([prediction])


def test_feature_record_generated_after_prediction_is_rejected():
    prediction = _prediction(1)
    prediction["feature_record_generated_at_utc"] = "2026-11-09T10:01:00Z"
    with pytest.raises(ValueError, match="feature record generated after the prediction"):
        _report([prediction])


def test_result_observed_before_kickoff_is_rejected():
    prediction = _prediction(1)
    prediction["actual_result"]["result_observed_at_utc"] = "2026-11-10T14:59:00Z"
    with pytest.raises(ValueError, match="observed before kickoff"):
        _report([prediction])


def test_probability_sum_must_equal_one():
    prediction = _prediction(1, probabilities={"home": 0.4, "draw": 0.4, "away": 0.4})
    with pytest.raises(ValueError, match="do not sum to 1"):
        _report([prediction])


def test_prediction_without_ready_feature_record_is_rejected():
    prediction = _prediction(1)
    prediction["feature_record_prediction_ready"] = False
    with pytest.raises(ValueError, match="not backed by a prediction-ready feature record"):
        _report([prediction])


def test_mixed_model_versions_are_rejected():
    first = _prediction(1)
    second = _prediction(2, model_version="model-v2")
    with pytest.raises(ValueError, match="Do not mix model versions"):
        _report([first, second])


def test_duplicate_fixture_ids_are_rejected():
    first = _prediction(1)
    second = _prediction(2)
    second["fixture_id"] = first["fixture_id"]
    with pytest.raises(ValueError, match="Duplicate evaluation fixture IDs"):
        _report([first, second])


def test_baseline_result_must_precede_evaluation_window():
    baseline = _baseline_results()
    baseline[0]["result_observed_at_utc"] = EVALUATION_START
    with pytest.raises(ValueError, match="strictly before evaluation start"):
        _report(baseline=baseline)


def test_prediction_result_must_be_observed_by_evaluation_as_of_time():
    prediction = _prediction(1)
    prediction["actual_result"]["result_observed_at_utc"] = "2026-12-03T10:00:00Z"
    with pytest.raises(ValueError, match="after evaluation as-of time"):
        _report([prediction])
