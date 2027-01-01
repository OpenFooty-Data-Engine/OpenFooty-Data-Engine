import pytest

from openfooty.evaluation_breakdowns import (
    bootstrap_confidence_intervals,
    build_extended_evaluation_report,
    extend_evaluation_report,
    outcome_subset_metrics,
    wilson_confidence_interval,
)

EVALUATION_START = "2026-11-01T00:00:00Z"
EVALUATION_END = "2026-12-01T00:00:00Z"
EVALUATION_AS_OF = "2026-12-02T00:00:00Z"


def _baseline_results():
    return [
        {
            "fixture_id": f"baseline-{index}",
            "kickoff_utc": f"2026-10-{index:02d}T15:00:00Z",
            "status": "completed",
            "home_goals": goals,
            "away_goals": conceded,
            "result_observed_at_utc": f"2026-10-{index:02d}T17:00:00Z",
            "source_id": "espn",
            "source_url": f"https://example.org/baseline/{index}",
            "record_hash": f"{index:064x}",
        }
        for index, (goals, conceded) in enumerate(
            [(2, 0), (1, 0), (3, 1), (1, 0), (1, 1), (0, 2)], start=1
        )
    ]


def _prediction(
    index,
    *,
    kickoff="2026-11-10T15:00:00Z",
    created="2026-11-09T10:00:00Z",
    probabilities=None,
    home_goals=1,
    away_goals=0,
):
    from datetime import datetime, timedelta, timezone

    probs = dict(probabilities or {"home": 0.6, "draw": 0.25, "away": 0.15})
    feature_created = (
        (datetime.fromisoformat(created.replace("Z", "+00:00")) - timedelta(minutes=5))
        .astimezone(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )
    return {
        "prediction_id": f"prediction-{index}",
        "fixture_id": f"eng.1:fixture-{index}",
        "competition_id": "eng.1",
        "season_id": "2026",
        "home_team_id": f"home-{index}",
        "away_team_id": f"away-{index}",
        "kickoff_utc": kickoff,
        "prediction_created_at_utc": created,
        "feature_record_generated_at_utc": feature_created,
        "feature_record_sha256": "a" * 64,
        "feature_record_prediction_ready": True,
        "prediction_ready": True,
        "model_version": "model-v1",
        "weight_config_id": "openfooty-original-model-weights-v1",
        "probabilities": probs,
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


def _predictions():
    return [
        _prediction(1, home_goals=2, away_goals=0, created="2026-11-01T09:00:00Z"),
        _prediction(2, home_goals=0, away_goals=1, created="2026-11-03T09:00:00Z"),
        _prediction(
            3,
            home_goals=1,
            away_goals=1,
            created="2026-11-06T09:00:00Z",
            probabilities={"home": 0.30, "draw": 0.40, "away": 0.30},
        ),
        _prediction(4, home_goals=1, away_goals=0, created="2026-11-09T09:00:00Z"),
        _prediction(5, home_goals=2, away_goals=1, created="2026-11-09T14:00:00Z"),
        _prediction(6, home_goals=0, away_goals=0, created="2026-11-10T11:00:00Z"),
    ]


def _rows():
    return build_extended_evaluation_report(
        _predictions(),
        _baseline_results(),
        evaluation_start_utc=EVALUATION_START,
        evaluation_end_utc=EVALUATION_END,
        evaluation_as_of_utc=EVALUATION_AS_OF,
    )


def test_extended_report_keeps_base_fields_and_adds_breakdowns():
    report = _rows()
    assert report["model_version"] == "model-v1"
    assert report["prediction_count"] == 6
    assert report["metrics"]["brier_score"] >= 0
    assert "breakdowns" in report
    assert report["breakdowns"]["prediction_count"] == 6


def test_horizon_breakdown_assigns_lead_time_horizons():
    report = _rows()
    horizons = {
        b["forecast_horizon"]: b["sample_size"] for b in report["breakdowns"]["horizon_breakdowns"]
    }
    # kickoff 2026-11-10; leads: 9d, 7d, 4.25d, 1.25d, 1d, 4h
    assert horizons["final_under_24h"] >= 1
    assert horizons["beyond_seven_days"] >= 1
    assert horizons["within_seven_days"] >= 1
    assert horizons["within_two_days"] >= 1


def test_outcome_subset_metrics_reports_per_outcome():
    report = _rows()
    subsets = report["breakdowns"]["home_draw_away_breakdowns"]
    by_outcome = {s["actual_outcome"]: s for s in subsets}
    assert set(by_outcome) == {"home", "draw", "away"}
    assert by_outcome["home"]["sample_size"] >= 1
    assert "insufficient_sample" in by_outcome["draw"]


def test_confidence_reliability_deciles():
    report = _rows()
    reliability = report["breakdowns"]["confidence_reliability"]
    assert reliability["decile_count"] == 10
    assert len(reliability["bins"]) == 10
    non_empty = [b for b in reliability["bins"] if b["sample_size"] > 0]
    assert non_empty
    for row in non_empty:
        assert 0.0 <= row["mean_predicted_max_probability"] <= 1.0


def _many_predictions(count=32):
    """Build ``count`` valid distinct in-window predictions with varied outcomes."""
    outcomes = [(2, 0), (1, 1), (0, 1)]
    return [
        _prediction(
            index,
            home_goals=outcomes[index % len(outcomes)][0],
            away_goals=outcomes[index % len(outcomes)][1],
            created="2026-11-09T10:00:00Z",
        )
        for index in range(1, count + 1)
    ]


def _evaluated_rows(count=32):
    """Feed predictions through the extended evaluator to get evaluated rows."""
    return build_extended_evaluation_report(
        _many_predictions(count),
        _baseline_results(),
        evaluation_start_utc=EVALUATION_START,
        evaluation_end_utc=EVALUATION_END,
        evaluation_as_of_utc=EVALUATION_AS_OF,
    )["prediction_rows"]


def test_bootstrap_intervals_reproducible_and_bounded():
    rows = _evaluated_rows(32)
    a = bootstrap_confidence_intervals(rows, n_bootstrap=300, seed=20260325)
    b = bootstrap_confidence_intervals(rows, n_bootstrap=300, seed=20260325)
    assert a == b
    assert a["available"] is True
    assert a["insufficient_sample"] is False
    assert a["brier_score"]["point_estimate"] > 0
    assert a["accuracy"]["lower"] <= a["accuracy"]["upper"]


def test_bootstrap_validation_of_arguments():
    with pytest.raises(ValueError, match="n_bootstrap"):
        bootstrap_confidence_intervals([], n_bootstrap=10)


def test_bootstrap_empty_input_returns_unavailable_without_exception():
    result = bootstrap_confidence_intervals([], n_bootstrap=300)
    assert result["available"] is False
    assert result["unavailable_reason"] == "empty_input"
    assert result["sample_size"] == 0
    assert result["insufficient_sample"] is True
    assert result["brier_score"] is None
    assert result["log_loss"] is None
    assert result["accuracy"] is None


def test_bootstrap_single_row_returns_unavailable_without_exception():
    result = bootstrap_confidence_intervals(_evaluated_rows(1), n_bootstrap=300)
    assert result["available"] is False
    assert result["unavailable_reason"] == "insufficient_sample"
    assert result["sample_size"] == 1
    assert result["insufficient_sample"] is True
    assert result["brier_score"] is None
    assert result["accuracy"] is None


def test_bootstrap_below_minimum_sample_returns_unavailable():
    result = bootstrap_confidence_intervals(_evaluated_rows(29), n_bootstrap=300)
    assert result["available"] is False
    assert result["unavailable_reason"] == "insufficient_sample"
    assert result["sample_size"] == 29
    assert result["insufficient_sample"] is True


def test_bootstrap_at_minimum_sample_is_available():
    result = bootstrap_confidence_intervals(_evaluated_rows(30), n_bootstrap=300)
    assert result["available"] is True
    assert result["insufficient_sample"] is False
    assert result["brier_score"] is not None


def test_bootstrap_rejects_bad_minimum_sample_size():
    with pytest.raises(ValueError, match="minimum_sample_size"):
        bootstrap_confidence_intervals(_evaluated_rows(10), minimum_sample_size=0)


def test_extend_evaluation_report_empty_rows_is_safe():
    report = extend_evaluation_report(
        {"prediction_rows": [], "competition_season_breakdowns": []}
    )
    assert report["breakdowns"]["prediction_count"] == 0
    bootstrap = report["breakdowns"]["bootstrap_confidence_intervals"]
    assert bootstrap["available"] is False
    assert bootstrap["unavailable_reason"] == "empty_input"
    assert report["breakdowns"]["home_draw_away_breakdowns"][0]["brier_score"] is None


def test_wilson_interval():
    interval = wilson_confidence_interval(0.8, 100)
    assert interval is not None
    assert 0.0 <= interval["lower"] < 0.8 < interval["upper"] <= 1.0
    assert wilson_confidence_interval(0.8, 0) is None


def test_full_accuracy_gives_unit_wilson_bounds():
    interval = wilson_confidence_interval(1.0, 50)
    assert interval is not None
    assert interval["upper"] == pytest.approx(1.0)


def test_extended_report_rejects_report_without_rows():
    with pytest.raises(ValueError, match="prediction_rows"):
        extend_evaluation_report({"metrics": {}})


def test_empty_group_metrics_have_none_not_crash():
    metrics = outcome_subset_metrics([])
    assert metrics[0]["brier_score"] is None
    assert metrics[0]["insufficient_sample"] is True
