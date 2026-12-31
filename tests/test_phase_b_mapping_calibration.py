"""Tests for the Phase B ordered-logistic calibration module."""
from __future__ import annotations

import math

import pytest

from openfooty.phase_b_mapping_calibration import (
    fit_ordered_logistic,
    ordered_probabilities,
    render_report,
)


def _rows() -> list[dict]:
    # Linearly separable: positive difference -> home, negative -> away.
    rows = []
    for difference in list(range(-80, 0, 5)) + list(range(5, 85, 5)):
        outcome = "home" if difference > 0 else "away"
        rows.append({"difference": float(difference), "outcome": outcome})
    return rows


def test_ordered_probabilities_valid_and_monotonic():
    for z in (-2.0, -0.5, 0.0, 0.5, 2.0):
        probabilities = ordered_probabilities(beta=3.0, c1=-0.8, c2=0.35, z=z)
        assert set(probabilities) == {"home", "draw", "away"}
        assert math.isclose(sum(probabilities.values()), 1.0, rel_tol=1e-9, abs_tol=1e-12)
        assert all(0.0 <= value <= 1.0 for value in probabilities.values())
    home_low = ordered_probabilities(3.0, -0.8, 0.35, -2.0)["home"]
    home_high = ordered_probabilities(3.0, -0.8, 0.35, 2.0)["home"]
    assert home_high > home_low
    away_low = ordered_probabilities(3.0, -0.8, 0.35, 2.0)["away"]
    away_high = ordered_probabilities(3.0, -0.8, 0.35, -2.0)["away"]
    assert away_high > away_low


def test_fit_learns_positive_beta_and_is_deterministic():
    first = fit_ordered_logistic(_rows())
    second = fit_ordered_logistic(_rows())
    assert first == second
    beta, c1, c2 = first
    assert beta > 0.0
    assert c1 < c2


def test_render_report_has_key_values():
    result = {
        "variant_id": "openfooty-reweighted-v1b",
        "cut_utc": "2026-03-21 15:00:00+00",
        "fit_rows": 10,
        "train_rows": 8,
        "evaluated_rows": 12,
        "rows_skipped": 0,
        "coefficients": {"beta": 2.5, "c1": -0.8, "c2": 0.3},
        "sample_size": 12,
        "accuracy": 0.5,
        "brier_score": 0.61,
        "log_loss": 1.02,
        "expected_calibration_error": 0.03,
        "baseline_brier": 0.64,
        "brier_skill_score": 0.04,
    }
    report = render_report(result)
    assert "openfooty-reweighted-v1b" in report
    assert "beta=2.5" in report
    assert "skill +0.0400" in report


def test_fit_requires_rows():
    with pytest.raises(ValueError):
        fit_ordered_logistic([])