"""Ordered-logistic calibration of a weight variant on the Phase B holdout.

Fits the same ordered logistic used for the app's per-stage probability
mapping (``probability_mapping_ordered``): ``P(away)=s(c1-beta*z)``,
``P(draw)=s(c2-beta*z)-s(c1-beta*z)``, ``P(home)=1-s(c2-beta*z)`` with ``z``
the home-minus-away component difference over 100. The fit is performed only
on PRE-cut rows (leakage-safe, features use pre-kickoff information) and the
fitted mapping is evaluated with the production evaluator on the POST-cut
holdout.

This module is self-contained (stdlib only) so the reproducibility evidence
cannot drift from the app's fitting logic and nothing is activated.
"""
from __future__ import annotations

import argparse
import json
import math
from datetime import timedelta
from pathlib import Path
from typing import Any, Sequence

from openfooty.evaluation import build_evaluation_report
from openfooty.phase_b_weight_variants import (
    VARIANTS,
    WEIGHT_KEYS,
    _chronological_split,
    _utc_parse,
)

CLASSES = ("home", "draw", "away")
# Fitting hyper-parameters, byte-identical to the app's ordered mapping.
DIFFERENCE_SCALE = 100.0
PROBABILITY_FLOOR = 1e-9
LEARNING_RATE = 0.5
EPOCHS = 3000
L2 = 1e-4


def _sigmoid(value: float) -> float:
    if value >= 0:
        return 1.0 / (1.0 + math.exp(-value))
    exp_value = math.exp(value)
    return exp_value / (1.0 + exp_value)


def ordered_probabilities(beta: float, c1: float, c2: float, z: float) -> dict[str, float]:
    """Return normalized home/draw/away probabilities for difference scale ``z``."""
    s1 = _sigmoid(c1 - beta * z)
    s2 = _sigmoid(c2 - beta * z)
    raw = {"away": s1, "draw": max(0.0, s2 - s1), "home": max(0.0, 1.0 - s2)}
    total = sum(raw.values())
    return {name: raw[name] / total for name in CLASSES}


def _negative_log_likelihood(
    rows: Sequence[dict[str, Any]], c1: float, c2: float, beta: float
) -> float:
    total = 0.0
    for row in rows:
        probabilities = ordered_probabilities(beta, c1, c2, row["difference"] / DIFFERENCE_SCALE)
        total -= math.log(max(PROBABILITY_FLOOR, probabilities[row["outcome"]]))
    total += L2 * beta * beta
    return total


def fit_ordered_logistic(
    rows: Sequence[dict[str, Any]],
) -> tuple[float, float, float]:
    """Fit (beta, c1, c2) by gradient descent on ``(difference, outcome)`` rows."""
    if not rows:
        raise ValueError("fit_ordered_logistic requires at least one row")
    a = 0.0
    gap = math.log(0.5)
    beta = 0.1
    learning_rate = LEARNING_RATE
    current = _negative_log_likelihood(rows, a, a + math.exp(gap), beta)
    for _ in range(EPOCHS):
        grad_a = grad_gap = grad_beta = 0.0
        for row in rows:
            z = row["difference"] / DIFFERENCE_SCALE
            outcome = row["outcome"]
            c1 = a
            c2 = a + math.exp(gap)
            s1 = _sigmoid(c1 - beta * z)
            s2 = _sigmoid(c2 - beta * z)
            probabilities = ordered_probabilities(beta, c1, c2, z)
            probability = max(PROBABILITY_FLOOR, probabilities[outcome])
            d1 = {"away": s1 * (1 - s1), "draw": -s1 * (1 - s1), "home": 0.0}[outcome]
            d2 = {"away": 0.0, "draw": s2 * (1 - s2), "home": -s2 * (1 - s2)}[outcome]
            db = {
                "away": -z * s1 * (1 - s1),
                "draw": z * (s1 * (1 - s1) - s2 * (1 - s2)),
                "home": z * s2 * (1 - s2),
            }[outcome]
            inverse = 1.0 / probability
            grad_a -= inverse * (d1 + d2)
            grad_gap -= inverse * (d2 * math.exp(gap))
            grad_beta -= inverse * db
        count = len(rows)
        grad_a /= count
        grad_gap /= count
        grad_beta = grad_beta / count + 2 * L2 * beta
        candidate_a = a - learning_rate * grad_a
        candidate_gap = gap - learning_rate * grad_gap
        candidate_beta = beta - learning_rate * grad_beta
        candidate = _negative_log_likelihood(
            rows, candidate_a, candidate_a + math.exp(candidate_gap), candidate_beta
        )
        if candidate <= current:
            a, gap, beta, current = candidate_a, candidate_gap, candidate_beta, candidate
        else:
            learning_rate *= 0.5
            if learning_rate < 1e-8:
                break
    return beta, a, a + math.exp(gap)


def variant_difference(row: dict[str, Any], weights: dict[str, float]) -> float | None:
    """Home-minus-away component difference under ``weights`` (same as the scoring path)."""
    components = row.get("prediction_component_scores") or {}
    available = [
        key
        for key in WEIGHT_KEYS
        if (components.get(key) or {}).get("normalised_margin") is not None
    ]
    basis = sum(weights[key] for key in available)
    if basis <= 0:
        return None
    composite = round(
        sum((weights[key] / 100.0) * components[key]["normalised_margin"] for key in available),
        4,
    )
    return composite / (basis / 100.0)


def _outcome_of(row: dict[str, Any]) -> str:
    home = row["actual_result"]["home_goals"]
    away = row["actual_result"]["away_goals"]
    return "home" if home > away else ("away" if away > home else "draw")


def evaluate_calibrated_variant(
    predictions: Sequence[dict[str, Any]],
    baseline_results: Sequence[dict[str, Any]],
    *,
    variant_id: str = "openfooty-reweighted-v1b",
    calibration_bins: int = 10,
) -> dict[str, Any]:
    """Fit an ordered logistic on pre-cut rows and evaluate it on the post-cut holdout."""
    weights = VARIANTS[variant_id]
    evaluated, baseline, cut = _chronological_split(predictions, baseline_results)
    cut_dt = _utc_parse(cut)
    pre_cut = [row for row in predictions if _utc_parse(row["kickoff_utc"]) < cut_dt]

    fit_rows: list[dict[str, Any]] = []
    for row in pre_cut:
        difference = variant_difference(row, weights)
        if difference is None:
            continue
        fit_rows.append(
            {
                "difference": difference,
                "outcome": _outcome_of(row),
                "kickoff_at": _utc_parse(row["kickoff_utc"]),
            }
        )
    fit_rows.sort(key=lambda item: item["kickoff_at"])
    split = max(1, int(len(fit_rows) * 0.8))
    train = fit_rows[:split]
    beta, c1, c2 = fit_ordered_logistic(train)
    n_skipped = sum(
        1 for row in evaluated if variant_difference(row, weights) is None
    )

    cloned: list[dict[str, Any]] = []
    for row in evaluated:
        difference = variant_difference(row, weights)
        if difference is None:
            continue
        probabilities = ordered_probabilities(beta, c1, c2, difference / DIFFERENCE_SCALE)
        clone = dict(row)
        clone["probabilities"] = probabilities
        cloned.append(clone)

    last_kickoff = _utc_parse(evaluated[-1]["kickoff_utc"])
    evaluation_end = (
        (last_kickoff + timedelta(days=1)).isoformat(timespec="seconds").replace("+00:00", "Z")
    )
    as_of = (last_kickoff + timedelta(days=2)).isoformat(timespec="seconds").replace("+00:00", "Z")
    report = build_evaluation_report(
        cloned,
        baseline,
        evaluation_start_utc=cut_dt.isoformat(timespec="seconds").replace("+00:00", "Z"),
        evaluation_end_utc=evaluation_end,
        evaluation_as_of_utc=as_of,
        calibration_bins=calibration_bins,
    )
    metrics = report["metrics"]
    base = metrics.get("baseline") or {}
    return {
        "variant_id": variant_id,
        "cut_utc": cut,
        "fit_rows": len(fit_rows),
        "train_rows": len(train),
        "evaluated_rows": len(cloned),
        "rows_skipped": n_skipped,
        "coefficients": {"beta": round(beta, 9), "c1": round(c1, 9), "c2": round(c2, 9)},
        "sample_size": metrics["sample_size"],
        "accuracy": metrics["accuracy"],
        "brier_score": metrics["brier_score"],
        "log_loss": metrics["log_loss"],
        "expected_calibration_error": metrics["calibration"]["expected_calibration_error"],
        "baseline_brier": base.get("brier_score"),
        "brier_skill_score": base.get("brier_skill_score"),
    }


def render_report(result: dict[str, Any]) -> str:
    c = result["coefficients"]
    return "\n".join(
        [
            "## Phase B ordered-logistic calibration — " + result["variant_id"],
            "",
            f"- Holdout: n={result['sample_size']}, cut {result['cut_utc']}.",
            f"- Fit rows (pre-cut): {result['fit_rows']} (train {result['train_rows']}); evaluated rows: {result['evaluated_rows']}.",
            f"- Coefficients: beta={c['beta']}, c1={c['c1']}, c2={c['c2']}.",
            f"- Accuracy {result['accuracy']:.4f}; Brier {result['brier_score']:.4f};",
            f"  log-loss {result['log_loss']:.4f}; ECE {result['expected_calibration_error']:.4f};",
            f"  baseline Brier {result['baseline_brier']:.4f}; skill +{result['brier_skill_score']:.4f}.",
        ]
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", required=True, help="Phase B predictions cache JSON")
    parser.add_argument("--output", required=True, help="Markdown report output path")
    args = parser.parse_args(argv)
    payload = json.loads(Path(args.predictions).read_text(encoding="utf-8"))
    result = evaluate_calibrated_variant(
        payload["predictions"], payload["baseline_results"]
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_report(result) + "\n", encoding="utf-8")
    print(render_report(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())