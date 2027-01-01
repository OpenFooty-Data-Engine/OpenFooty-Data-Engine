"""Research harness for experimental challenger weight configs.

Challengers are alternative component-weight configs built from the frozen V1
weights for offline research. The harness can score historical feature records
with a candidate, evaluate the candidate against resolved outcomes and compare
it with the frozen baseline — all without ever writing a row or touching the
production weight file. A challenger that looks good offline still has to pass
the separate pre-registered promotion gate and operator approval before it may
be considered for deployment.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from openfooty.model_prediction_scoring import score_prediction

CHALLENGER_VERSION = "openfooty-challenger-research-v1"
WEIGHT_TOLERANCE = 0.05  # component weights may drift from a 100 % sum by at most this


def variant_weights(
    base_weights: Mapping[str, Any],
    adjustments: Mapping[str, float],
    *,
    config_id: str,
) -> dict[str, Any]:
    """Clone the frozen weights with per-component weight adjustments.

    ``base_weights`` is never mutated. ``adjustments`` maps component names to
    new weight percentages (non-negative). The variant is structurally
    identical to the base config so ``score_prediction`` can consume it
    unchanged.
    """
    if not config_id or not str(config_id).strip():
        raise ValueError("config_id is required for a challenger variant")
    model_weights = dict(base_weights.get("model_weights") or {})
    adjusted: dict[str, float] = {}
    for component, weight in adjustments.items():
        if str(component) not in model_weights:
            raise ValueError(f"unknown component in challenger: {component}")
        if isinstance(weight, bool) or not isinstance(weight, (int, float)) or weight < 0:
            raise ValueError(f"adjustment for {component} must be a non-negative number")
        adjusted[str(component)] = float(weight)

    variant_weights_map = dict(model_weights)
    variant_weights_map.update(adjusted)
    adjusted_total = sum(adjusted.values())
    untouched_mass = sum(weight for name, weight in model_weights.items() if name not in adjusted)
    residual = 100.0 - adjusted_total
    if untouched_mass <= 0 or residual < 0:
        raise ValueError("challenger adjustments leave no room to renormalise to 100 %")
    scale = residual / untouched_mass
    for name, weight in variant_weights_map.items():
        if name not in adjusted:
            variant_weights_map[name] = weight * scale
    total = sum(variant_weights_map.values())
    if not math.isclose(total, 100.0, abs_tol=WEIGHT_TOLERANCE):
        raise ValueError(f"challenger weights sum to {total:.2f}, expected ~100")
    return {
        **dict(base_weights),
        "config_id": config_id,
        "model_weights": variant_weights_map,
        "challenger_of": base_weights.get("config_id"),
    }


def score_candidate(
    feature_record: Mapping[str, Any],
    weights: Mapping[str, Any],
) -> dict[str, Any]:
    """Score a feature record with a challenger weight config (read-only)."""
    result = score_prediction(feature_record, weights=weights)
    return {
        "challenger_probs": result["prediction_probabilities"],
        "composite_margin": result.get("composite_margin"),
        "complete": result.get("complete"),
        "scoring_version": result.get("scoring_version"),
    }


def _fraction(probabilities: Mapping[str, float]) -> dict[str, float]:
    return {label: float(value) / 100.0 for label, value in probabilities.items()}


def _brier(probabilities: Mapping[str, float], actual: str) -> float:
    return sum(
        (float(probabilities[label]) - (1.0 if label == actual else 0.0)) ** 2
        for label in ("home_win", "draw", "away_win")
    )


def evaluate_challenger_on_history(
    rows: Sequence[Mapping[str, Any]],
    weights: Mapping[str, Any],
) -> dict[str, Any]:
    """Evaluate a challenger on resolved historical feature records.

    Each ``row`` must carry ``feature_record`` (a completed feature record the
    frozen encoder produces) and ``actual_outcome`` in {home_win, draw,
    away_win}. Returns per-fixture predictions plus aggregate accuracy, Brier
    and log loss, mirroring how the base evaluator scores the frozen baseline.
    """
    evaluated: list[dict[str, Any]] = []
    for index, row in enumerate(rows):
        actual = str(row.get("actual_outcome") or "").strip()
        if actual not in {"home_win", "draw", "away_win"}:
            raise ValueError(f"row {index} has invalid actual_outcome: {actual!r}")
        scoring = score_candidate(row["feature_record"], weights)
        if not scoring["complete"]:
            scoring["predicted_outcome"] = None
            scoring["probabilities"] = None
            evaluated.append(
                {"fixture_id": row.get("fixture_id"), **scoring, "actual_outcome": actual}
            )
            continue
        probabilities = scoring["challenger_probs"]
        predicted = max(probabilities, key=probabilities.get)
        evaluated.append(
            {
                "fixture_id": row.get("fixture_id"),
                "challenger_probs": probabilities,
                "probabilities": _fraction(probabilities),
                "predicted_outcome": predicted,
                "actual_outcome": actual,
                "complete": True,
            }
        )

    complete = [entry for entry in evaluated if entry["complete"]]
    count = len(complete)
    if count == 0:
        return {
            "schema_version": CHALLENGER_VERSION,
            "evaluated": count,
            "complete": 0,
            "metrics": None,
            "fixtures": evaluated,
        }
    n_accuracy = sum(e["predicted_outcome"] == e["actual_outcome"] for e in complete) / count
    brier = sum(_brier(e["probabilities"], e["actual_outcome"]) for e in complete) / count
    log_loss = (
        sum(-math.log(max(float(e["probabilities"][e["actual_outcome"]]), 1e-15)) for e in complete)
        / count
    )
    return {
        "schema_version": CHALLENGER_VERSION,
        "evaluated": len(evaluated),
        "complete": count,
        "metrics": {
            "accuracy": n_accuracy,
            "brier_score": brier,
            "log_loss": log_loss,
        },
        "fixtures": evaluated,
    }


def compare_candidates(
    baseline_report: Mapping[str, Any],
    challenger_report: Mapping[str, Any],
    *,
    challenger_config_id: str,
) -> dict[str, Any]:
    """Compare a challenger report to the frozen-baseline report."""
    baseline_metrics = baseline_report.get("metrics")
    challenger_metrics = challenger_report.get("metrics")
    if not baseline_metrics or not challenger_metrics:
        return {
            "challenger_config_id": challenger_config_id,
            "comparable": False,
            "reason": "missing_metrics",
        }
    deltas = {
        "accuracy": float(challenger_metrics["accuracy"]) - float(baseline_metrics["accuracy"]),
        "brier_score": float(challenger_metrics["brier_score"])
        - float(baseline_metrics["brier_score"]),
        "log_loss": float(challenger_metrics["log_loss"]) - float(baseline_metrics["log_loss"]),
    }
    return {
        "challenger_config_id": challenger_config_id,
        "comparable": True,
        "baseline": baseline_metrics,
        "challenger": challenger_metrics,
        "deltas_challenger_minus_baseline": deltas,
        "better_on_brier": deltas["brier_score"] < 0,
        "better_on_accuracy": deltas["accuracy"] > 0,
        "decision": "research_only_no_promotion",
    }
