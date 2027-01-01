"""Sample-size-aware evaluation breakdowns for the chronological 1X2 evaluator.

This module extends ``openfooty.evaluation.build_evaluation_report`` with the
reporting dimensions the Phase-4 validation protocol requires but that the base
report does not emit: forecast-horizon breakdowns, home/draw/away subsets,
confidence-reliability deciles, Wilson confidence intervals for accuracy and
bootstrap confidence intervals over fixtures. It is entirely read-only: it
never touches a database, never writes production rows and never changes model
weights. Every subsection carries an explicit ``sample_size`` and an
``insufficient_sample`` flag so small groups are reported instead of gated.
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from typing import Any

from openfooty.evaluation import OUTCOMES, build_evaluation_report

# Pre-registered default for the untouched validation window (see the Phase-4
# validation protocol): a window opened after the final development cut. The
# seed makes bootstrap draws reproducible across runs.
DEFAULT_TEST_SEED = 20260325
MIN_GROUP_SAMPLE = 30
WILSON_Z = 1.96

# Horizon buckets, exclusive upper bounds expressed as days before kickoff.
HORIZON_BUCKETS: tuple[tuple[str, float | None], ...] = (
    ("final_under_24h", 1.0),
    ("within_two_days", 2.0),
    ("within_four_days", 4.0),
    ("within_seven_days", 7.0),
    ("beyond_seven_days", None),
)


def _utc(value: object) -> datetime:
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return parsed.astimezone(timezone.utc)


def _brier_row(probabilities: Mapping[str, float], actual: str) -> float:
    return float(
        sum((probabilities[label] - (1.0 if label == actual else 0.0)) ** 2 for label in OUTCOMES)
    )


def _log_loss_row(probabilities: Mapping[str, float], actual: str, floor: float = 1e-15) -> float:
    return -math.log(max(float(probabilities[actual]), floor))


def wilson_confidence_interval(
    accuracy: float,
    sample_size: int,
    z: float = WILSON_Z,
) -> dict[str, float | None] | None:
    """Two-sided Wilson interval for a binomial proportion (descriptive)."""
    if sample_size <= 0 or not 0.0 <= accuracy <= 1.0:
        return None
    scale = 1.0 + z * z / sample_size
    centre = (accuracy + z * z / (2.0 * sample_size)) / scale
    margin = (
        z
        * math.sqrt(
            accuracy * (1.0 - accuracy) / sample_size + z * z / (4.0 * sample_size * sample_size)
        )
        / scale
    )
    return {
        "point_estimate": accuracy,
        "sample_size": sample_size,
        "confidence_level": 0.95,
        "method": "wilson",
        "lower": max(0.0, centre - margin),
        "upper": min(1.0, centre + margin),
    }


def _row_metrics(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    count = len(rows)
    if count == 0:
        return {
            "sample_size": 0,
            "insufficient_sample": True,
            "accuracy": None,
            "brier_score": None,
            "log_loss": None,
        }
    correct = sum(row["predicted_outcome"] == row["actual_outcome"] for row in rows)
    accuracy = correct / count
    brier = sum(_brier_row(row["probabilities"], row["actual_outcome"]) for row in rows) / count
    log_loss = (
        sum(_log_loss_row(row["probabilities"], row["actual_outcome"]) for row in rows) / count
    )
    return {
        "sample_size": count,
        "insufficient_sample": count < MIN_GROUP_SAMPLE,
        "accuracy": accuracy,
        "accuracy_wilson_ci": wilson_confidence_interval(accuracy, count),
        "brier_score": brier,
        "log_loss": log_loss,
    }


def outcome_subset_metrics(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Score the prediction on each actual-outcome subset (home/draw/away)."""
    subsets: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        subsets[row["actual_outcome"]].append(row)
    breakdown: list[dict[str, Any]] = []
    for outcome in OUTCOMES:
        subset = subsets.get(outcome, [])
        metrics = _row_metrics(subset)
        breakdown.append(
            {
                "actual_outcome": outcome,
                **metrics,
            }
        )
    return breakdown


def horizon_breakdown(
    rows: Sequence[Mapping[str, Any]],
    buckets: tuple[tuple[str, float | None], ...] = HORIZON_BUCKETS,
) -> list[dict[str, Any]]:
    """Bucket forecasts by lead time from the recorded forecast timestamp.

    The lead time is ``kickoff - prediction_created_at_utc``, which mirrors the
    production information cutoff: only forecasts created strictly before kickoff
    are eligible (the base evaluator already enforces this).
    """
    bucketed: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        kickoff = _utc(row["kickoff_utc"])
        created = _utc(row["prediction_created_at_utc"])
        lead_days = (kickoff - created).total_seconds() / 86400.0
        for name, upper_days in buckets:
            if upper_days is None or lead_days < upper_days:
                bucketed[name].append(row)
                break
    breakdown: list[dict[str, Any]] = []
    for name, _ in buckets:
        metrics = _row_metrics(bucketed.get(name, []))
        breakdown.append({"forecast_horizon": name, **metrics})
    return breakdown


def confidence_reliability(rows: Sequence[Mapping[str, Any]], deciles: int = 10) -> dict[str, Any]:
    """Decile bins of the predicted max probability vs observed win rate."""
    if isinstance(deciles, bool) or not isinstance(deciles, int) or deciles < 2:
        raise ValueError("deciles must be an integer >= 2")
    bins: list[list[Mapping[str, Any]]] = [[] for _ in range(deciles)]
    for row in rows:
        max_probability = max(row["probabilities"].values())
        index = min(
            deciles - 1,
            max(0, int(math.floor(max_probability * deciles))),
        )
        bins[index].append(row)
    reliability: list[dict[str, Any]] = []
    for index in range(deciles):
        entries = bins[index]
        if not entries:
            reliability.append(
                {
                    "bin_index": index,
                    "lower_inclusive": index / deciles,
                    "upper_exclusive": (index + 1) / deciles if index < deciles - 1 else 1.0,
                    "sample_size": 0,
                    "insufficient_sample": True,
                    "mean_predicted_max_probability": None,
                    "observed_win_rate": None,
                }
            )
            continue
        mean_predicted = float(sum(max(row["probabilities"].values()) for row in entries)) / len(
            entries
        )
        observed = float(
            sum(row["predicted_outcome"] == row["actual_outcome"] for row in entries)
        ) / len(entries)
        reliability.append(
            {
                "bin_index": index,
                "lower_inclusive": index / deciles,
                "upper_exclusive": (index + 1) / deciles if index < deciles - 1 else 1.0,
                "sample_size": len(entries),
                "insufficient_sample": len(entries) < MIN_GROUP_SAMPLE,
                "mean_predicted_max_probability": mean_predicted,
                "observed_win_rate": observed,
                "absolute_calibration_error": abs(mean_predicted - observed),
            }
        )
    return {
        "method": "max_probability_deciles",
        "decile_count": deciles,
        "bins": reliability,
    }


def bootstrap_confidence_intervals(
    rows: Sequence[Mapping[str, Any]],
    *,
    n_bootstrap: int = 2000,
    seed: int = DEFAULT_TEST_SEED,
    alpha: float = 0.05,
    minimum_sample_size: int = MIN_GROUP_SAMPLE,
) -> dict[str, Any]:
    """Bootstrap 95 % CIs over fixtures for Brier, log loss and accuracy.

    Fixtures are resampled (not results), as required by the validation
    protocol. The draw is seeded and therefore reproducible.

    Confidence intervals are only reported when the input is neither empty nor
    below ``minimum_sample_size``; otherwise the metric fields are set to
    ``None`` and an ``available=False`` / ``unavailable_reason`` marker is
    returned so a small group is never presented with a misleading (or
    degenerate) interval.
    """
    if n_bootstrap < 100:
        raise ValueError("n_bootstrap must be >= 100")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    if (
        isinstance(minimum_sample_size, bool)
        or not isinstance(minimum_sample_size, int)
        or minimum_sample_size < 1
    ):
        raise ValueError("minimum_sample_size must be an integer >= 1")

    count = len(rows)
    if count == 0:
        return {
            "method": "bootstrap_resample_fixtures",
            "available": False,
            "unavailable_reason": "empty_input",
            "sample_size": 0,
            "insufficient_sample": True,
            "minimum_sample_size": minimum_sample_size,
            "n_bootstrap": n_bootstrap,
            "seed": seed,
            "confidence_level": 1.0 - alpha,
            "brier_score": None,
            "log_loss": None,
            "accuracy": None,
        }
    if count < minimum_sample_size:
        return {
            "method": "bootstrap_resample_fixtures",
            "available": False,
            "unavailable_reason": "insufficient_sample",
            "sample_size": count,
            "insufficient_sample": True,
            "minimum_sample_size": minimum_sample_size,
            "n_bootstrap": n_bootstrap,
            "seed": seed,
            "confidence_level": 1.0 - alpha,
            "brier_score": None,
            "log_loss": None,
            "accuracy": None,
        }

    rng = __import__("random").Random(seed)
    brier_boot: list[float] = []
    log_boot: list[float] = []
    accuracy_boot: list[float] = []
    for _ in range(n_bootstrap):
        sample = [rows[i] for i in rng.choices(range(count), k=count)]
        brier_boot.append(
            sum(_brier_row(row["probabilities"], row["actual_outcome"]) for row in sample) / count
        )
        log_boot.append(
            sum(_log_loss_row(row["probabilities"], row["actual_outcome"]) for row in sample)
            / count
        )
        accuracy_boot.append(
            float(sum(row["predicted_outcome"] == row["actual_outcome"] for row in sample)) / count
        )
    lower = alpha / 2.0
    upper = 1.0 - alpha / 2.0

    def _interval(values: list[float]) -> dict[str, float]:
        ordered = sorted(values)
        return {
            "lower": ordered[int(math.floor(lower * len(ordered))) - 1],
            "upper": ordered[int(math.floor(upper * len(ordered))) - 1],
            "point_estimate": sum(values) / len(values),
        }

    return {
        "method": "bootstrap_resample_fixtures",
        "available": True,
        "unavailable_reason": None,
        "sample_size": count,
        "insufficient_sample": False,
        "minimum_sample_size": minimum_sample_size,
        "n_bootstrap": n_bootstrap,
        "seed": seed,
        "confidence_level": 1.0 - alpha,
        "brier_score": _interval(brier_boot),
        "log_loss": _interval(log_boot),
        "accuracy": _interval(accuracy_boot),
    }


def extend_evaluation_report(report: Mapping[str, Any]) -> dict[str, Any]:
    rows = report.get("prediction_rows")
    if not isinstance(rows, list):
        raise ValueError("Report has no prediction_rows; regenerate with build_evaluation_report")
    return {
        **dict(report),
        "breakdowns": {
            "prediction_count": len(rows),
            "minimum_group_sample_size": MIN_GROUP_SAMPLE,
            "horizon_breakdowns": horizon_breakdown(rows),
            "home_draw_away_breakdowns": outcome_subset_metrics(rows),
            "confidence_reliability": confidence_reliability(rows),
            "bootstrap_confidence_intervals": bootstrap_confidence_intervals(rows),
            "actual_class_counts": dict(Counter(row["actual_outcome"] for row in rows)),
            "predicted_class_counts": dict(Counter(row["predicted_outcome"] for row in rows)),
            "all_competition_groups_meet_minimum_sample": all(
                metrics["sample_size"] == 0 or metrics["sample_size"] >= MIN_GROUP_SAMPLE
                for metrics in (
                    breakdown["metrics"] for breakdown in report["competition_season_breakdowns"]
                )
            ),
        },
    }


def build_extended_evaluation_report(
    predictions: Sequence[Mapping[str, Any]],
    baseline_results: Sequence[Mapping[str, Any]],
    *,
    evaluation_start_utc: str,
    evaluation_end_utc: str,
    evaluation_as_of_utc: str,
    calibration_bins: int = 10,
) -> dict[str, Any]:
    report = build_evaluation_report(
        predictions,
        baseline_results,
        evaluation_start_utc=evaluation_start_utc,
        evaluation_end_utc=evaluation_end_utc,
        evaluation_as_of_utc=evaluation_as_of_utc,
        calibration_bins=calibration_bins,
    )
    return extend_evaluation_report(report)
