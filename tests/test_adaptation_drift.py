
import pytest

from openfooty.adaptation.drift import assess_drift, categorical_shift, psi_score
from openfooty.adaptation.degradation import assess_degradation, ewma, rolling_window_metrics
from openfooty.adaptation.monitoring import coverage_trend


def test_psi_zero_for_identical_distributions():
    distribution = [0.1 * index for index in range(1, 101)]
    result = psi_score(distribution, distribution)
    assert result["psi"] == pytest.approx(0.0, abs=1e-9)
    assert result["method"] == "population_stability_index"


def test_psi_increases_with_distribution_shift():
    reference = [0.5 + 0.02 * index for index in range(200)]
    shifted = [value + 0.5 for value in reference]
    assert psi_score(reference, shifted)["psi"] > psi_score(reference, reference)["psi"]


def test_psi_rejects_empty_input():
    with pytest.raises(ValueError, match="non-empty"):
        psi_score([], [1.0])


def test_psi_requires_integer_bins():
    with pytest.raises(ValueError, match="bins"):
        psi_score([1.0, 2.0, 3.0], [1.0, 2.0, 3.0], bins=1)


def test_assess_drift_levels_and_thresholds():
    reference = [0.5 + 0.02 * index for index in range(200)]
    assert assess_drift(reference, reference, feature="recent_form")["level"] == "ok"
    shifted = [value + 2.0 for value in reference]
    alarm = assess_drift(
        reference, shifted, feature="recent_form", warning_threshold=0.1, alarm_threshold=0.25
    )
    assert alarm["level"] == "alarm"


def test_assess_drift_validates_threshold_ordering():
    with pytest.raises(ValueError, match="alarm_threshold"):
        assess_drift(
            [1.0, 2.0], [1.0, 2.0], feature="x", warning_threshold=1.0, alarm_threshold=0.5
        )


def test_categorical_shift_reports_per_key_and_divergence():
    result = categorical_shift({"a": 80, "b": 20}, {"a": 20, "b": 80})
    assert result["per_key"]["a"]["shift"] == pytest.approx(-0.6)
    assert result["divergence"] > 0


def test_ewma_monotonic_decreasing_on_constant_input():
    values = [1.0] * 10
    trail = ewma(values, half_life=3)
    assert trail[0] == pytest.approx(1.0)
    assert all(value == pytest.approx(1.0) for value in trail)


def test_ewma_rejects_non_positive_half_life():
    with pytest.raises(ValueError, match="half_life"):
        ewma([1.0], half_life=0)


def test_rolling_window_metrics_shapes():
    rows = [_row(index) for index in range(10)]
    windows = rolling_window_metrics(rows, window_size=5, step=2)
    assert windows
    assert windows[0]["window_size"] == 5
    assert all("brier_score" in w and "log_loss" in w for w in windows)


def test_assess_degradation_no_alert_with_matching_reference():
    rows = [_row(index, correct=True) for index in range(60)]
    result = assess_degradation(rows, reference_mean=0.16, window_size=20, half_life=10)
    assert result["level"] in {"ok", "degraded"}
    assert result["action"] == "none"


def test_assess_degradation_alerts_on_shifting_error():
    rows = [_row(index, correct=(index < 30)) for index in range(60)]
    result = assess_degradation(
        rows, reference_mean=0.05, window_size=20, half_life=5, alert_sd=0.5
    )
    assert result["level"] == "degraded"


def test_coverage_trend_flags_high_blocked_fraction():
    assessments = [
        {
            "window_start_utc": f"2026-11-{day:02d}T00:00:00Z",
            "classification": "BLOCKED" if index % 2 == 0 else "READY",
            "missing_inputs": ["away_statistics"] if index % 2 == 0 else [],
        }
        for day, index in ((1, i) for i in range(10))
    ]
    trend = coverage_trend(assessments, window_days=3, max_blocked_fraction=0.1, min_fixtures=3)
    assert trend["alerts"]
    assert "away_statistics" in trend["windows"][0]["missing_input_counts"]


def test_coverage_trend_insufficient_sample():
    trend = coverage_trend(
        [
            {
                "window_start_utc": "2026-11-01T00:00:00Z",
                "classification": "BLOCKED",
                "missing_inputs": [],
            }
        ],
        window_days=7,
        min_fixtures=5,
    )
    assert trend["windows"][0]["sample_insufficient"] is True
    assert trend["alerts"] == []


def _row(index, correct=True):
    actual = "home" if correct else "draw"
    probabilities = (
        {"home": 0.7, "draw": 0.2, "away": 0.1}
        if correct
        else {"home": 0.2, "draw": 0.7, "away": 0.1}
    )
    return {
        "predicted_outcome": "home",
        "actual_outcome": actual,
        "probabilities": probabilities,
    }
