"""Performance-degradation monitoring (EWMA over rolling evaluation)."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

DEFAULT_HALF_LIFE_FIXTURES = 30
DEFAULT_ALERT_SD = 2.0


def ewma(values: Sequence[float], half_life: float = DEFAULT_HALF_LIFE_FIXTURES) -> list[float]:
    if half_life <= 0:
        raise ValueError("half_life must be > 0")
    if not values:
        return []
    decay = math.exp(-math.log(2.0) / half_life)
    result: list[float] = []
    current: float | None = None
    for value in values:
        current = value if current is None else decay * current + (1.0 - decay) * value
        result.append(current)
    return result


def rolling_window_metrics(
    rows: Sequence[Mapping[str, Any]],
    *,
    window_size: int,
    step: int = 1,
) -> list[dict[str, Any]]:
    """Rolling Brier / log-loss / accuracy over chronologically ordered rows."""
    if isinstance(window_size, bool) or not isinstance(window_size, int) or window_size < 1:
        raise ValueError("window_size must be an integer >= 1")
    if isinstance(step, bool) or not isinstance(step, int) or step < 1:
        raise ValueError("step must be an integer >= 1")
    windows: list[dict[str, Any]] = []
    for start in range(0, max(0, len(rows) - window_size + 1), step):
        window = rows[start : start + window_size]
        brier = sum(_brier_row(row) for row in window) / window_size
        log_loss = sum(_log_loss_row(row) for row in window) / window_size
        accuracy = (
            sum(row["predicted_outcome"] == row["actual_outcome"] for row in window) / window_size
        )
        windows.append(
            {
                "first_fixture_index": start,
                "last_fixture_index": start + window_size - 1,
                "window_size": window_size,
                "brier_score": brier,
                "log_loss": log_loss,
                "accuracy": accuracy,
            }
        )
    return windows


def _brier_row(row: Mapping[str, Any]) -> float:
    probs = row["probabilities"]
    actual = row["actual_outcome"]
    return sum(
        (float(probs[label]) - (1.0 if label == actual else 0.0)) ** 2
        for label in ("home", "draw", "away")
    )


def _log_loss_row(row: Mapping[str, Any]) -> float:
    return -math.log(max(float(row["probabilities"][row["actual_outcome"]]), 1e-15))


def assess_degradation(
    rows: Sequence[Mapping[str, Any]],
    *,
    reference_mean: float,
    window_size: int = DEFAULT_HALF_LIFE_FIXTURES,
    half_life: float = DEFAULT_HALF_LIFE_FIXTURES,
    alert_sd: float = DEFAULT_ALERT_SD,
) -> dict[str, Any]:
    """Compare the EWMA of rolling Brier scores against a frozen-training baseline.

    An alert means the recent EWMA mean exceeds ``reference_mean + alert_sd``
    rolling standard deviations. It never changes the model; it only marks
    retraining eligibility.
    """
    if reference_mean < 0:
        raise ValueError("reference_mean must be >= 0")
    metric = rolling_window_metrics(rows, window_size=window_size, step=1)
    brier_values = [w["brier_score"] for w in metric]
    if not brier_values:
        return {
            "detail": "insufficient_rows",
            "action": "none",
            "alerts": [],
        }
    trail = ewma(brier_values, half_life=half_life)
    deviations = [value - reference_mean for value in brier_values]
    sd = (sum(d * d for d in deviations) / len(deviations)) ** 0.5 or 1e-15
    alerts = []
    level = "ok"
    for index, (window, ema) in enumerate(zip(metric, trail)):
        if ema > reference_mean + alert_sd * sd:
            alerts.append(
                {
                    "window_index": index,
                    "first_fixture_index": window["first_fixture_index"],
                    "ewma_brier": ema,
                    "threshold": reference_mean + alert_sd * sd,
                }
            )
    if alerts:
        level = "degraded"
    return {
        "method": "ewma_rolling_brier_vs_frozen_baseline",
        "reference_mean": reference_mean,
        "half_life": half_life,
        "alert_sd": alert_sd,
        "window_size": window_size,
        "level": level,
        "latest_ewma_brier": trail[-1] if trail else None,
        "rolling_standard_deviation": sd,
        "alerts": alerts,
        "action": "none",
    }
