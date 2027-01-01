"""Chronological, leakage-safe evaluation of stored 1X2 predictions."""
from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

OUTCOMES = ("home", "draw", "away")
COMPLETED_STATUSES = frozenset({
    "completed", "finished", "final", "full time", "ft", "aet", "pen"
})
LOG_LOSS_FLOOR = 1e-15
BASELINE_LAPLACE_ALPHA = 1.0
EVALUATION_VERSION = "chronological-1x2-evaluation-v1"


def _utc(value: object, field: str) -> datetime:
    raw = str(value or "").strip()
    if not raw:
        raise ValueError(f"Missing {field}")
    parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"Timezone-naive {field}: {raw}")
    return parsed.astimezone(timezone.utc)


def _score(value: object, field: str) -> int:
    if isinstance(value, bool):
        raise ValueError(f"Invalid {field}: {value!r}")
    raw = str(value if value is not None else "").strip()
    if not raw.isdigit():
        raise ValueError(f"Invalid {field}: {value!r}")
    return int(raw)


def _outcome(home_goals: int, away_goals: int) -> str:
    if home_goals > away_goals:
        return "home"
    if home_goals < away_goals:
        return "away"
    return "draw"


def _validate_provenance(row: Mapping[str, Any], prefix: str) -> None:
    for field in ("source_id", "source_url", "record_hash"):
        value = str(row.get(field) or "").strip()
        if not value:
            raise ValueError(f"{prefix} is missing result provenance field {field}")
    digest = str(row["record_hash"]).lower()
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError(f"{prefix} result record_hash must be SHA-256")


def _validate_result(
    result: Mapping[str, Any],
    *,
    kickoff: datetime,
    observed_not_after: datetime,
    prefix: str,
) -> tuple[int, int, str]:
    status = str(result.get("status") or "").strip().casefold()
    if status not in COMPLETED_STATUSES:
        raise ValueError(f"{prefix} is not a completed final result")
    home_goals = _score(result.get("home_goals"), f"{prefix}.home_goals")
    away_goals = _score(result.get("away_goals"), f"{prefix}.away_goals")
    observed = _utc(result.get("result_observed_at_utc"), f"{prefix}.result_observed_at_utc")
    if observed < kickoff:
        raise ValueError(f"{prefix} result was observed before kickoff")
    if observed > observed_not_after:
        raise ValueError(f"{prefix} result was observed after evaluation as-of time")
    _validate_provenance(result, prefix)
    return home_goals, away_goals, _outcome(home_goals, away_goals)


def _validate_probabilities(value: object, prefix: str) -> dict[str, float]:
    if not isinstance(value, Mapping) or set(value) != set(OUTCOMES):
        raise ValueError(f"{prefix} probabilities must contain exactly home, draw and away")
    probabilities: dict[str, float] = {}
    for outcome in OUTCOMES:
        raw = value[outcome]
        if isinstance(raw, bool):
            raise ValueError(f"{prefix} probability for {outcome} is invalid")
        try:
            probability = float(raw)
        except (TypeError, ValueError) as error:
            raise ValueError(f"{prefix} probability for {outcome} is invalid") from error
        if not math.isfinite(probability) or not 0 <= probability <= 1:
            raise ValueError(f"{prefix} probability for {outcome} is outside [0, 1]")
        probabilities[outcome] = probability
    if abs(sum(probabilities.values()) - 1.0) > 1e-6:
        raise ValueError(f"{prefix} probabilities do not sum to 1")
    return probabilities


def _validate_prediction(
    row: Mapping[str, Any],
    *,
    evaluation_start: datetime,
    evaluation_end: datetime,
    as_of: datetime,
) -> dict[str, Any]:
    prediction_id = str(row.get("prediction_id") or "").strip()
    fixture_id = str(row.get("fixture_id") or "").strip()
    competition_id = str(row.get("competition_id") or "").strip()
    season_id = str(row.get("season_id") or "").strip()
    home_team_id = str(row.get("home_team_id") or "").strip()
    away_team_id = str(row.get("away_team_id") or "").strip()
    if not all((prediction_id, fixture_id, competition_id, season_id, home_team_id, away_team_id)):
        raise ValueError("Prediction is missing a required fixture identity field")
    if home_team_id == away_team_id:
        raise ValueError(f"Prediction {prediction_id} has identical home/away teams")

    kickoff = _utc(row.get("kickoff_utc"), f"{prediction_id}.kickoff_utc")
    if not evaluation_start <= kickoff < evaluation_end:
        raise ValueError(f"Prediction {prediction_id} is outside the chronological evaluation window")
    created = _utc(row.get("prediction_created_at_utc"), f"{prediction_id}.prediction_created_at_utc")
    feature_created = _utc(
        row.get("feature_record_generated_at_utc"),
        f"{prediction_id}.feature_record_generated_at_utc",
    )
    if created >= kickoff or feature_created >= kickoff:
        raise ValueError(f"Prediction {prediction_id} or its feature record was created at/after kickoff")
    if feature_created > created:
        raise ValueError(
            f"Prediction {prediction_id} references a feature record generated after the prediction"
        )
    if created > as_of:
        raise ValueError(f"Prediction {prediction_id} was created after evaluation as-of time")

    if row.get("feature_record_prediction_ready") is not True or row.get("prediction_ready") is not True:
        raise ValueError(f"Prediction {prediction_id} is not backed by a prediction-ready feature record")
    feature_hash = str(row.get("feature_record_sha256") or "").lower()
    if not re.fullmatch(r"[0-9a-f]{64}", feature_hash):
        raise ValueError(f"Prediction {prediction_id} has invalid feature_record_sha256")
    model_version = str(row.get("model_version") or "").strip()
    weight_config_id = str(row.get("weight_config_id") or "").strip()
    if not model_version or not weight_config_id:
        raise ValueError(f"Prediction {prediction_id} is missing model version/weight config")

    probabilities = _validate_probabilities(row.get("probabilities"), prediction_id)
    actual = row.get("actual_result")
    if not isinstance(actual, Mapping):
        raise ValueError(f"Prediction {prediction_id} is missing actual_result")
    home_goals, away_goals, actual_outcome = _validate_result(
        actual,
        kickoff=kickoff,
        observed_not_after=as_of,
        prefix=f"Prediction {prediction_id} actual_result",
    )
    return {
        "prediction_id": prediction_id,
        "fixture_id": fixture_id,
        "competition_id": competition_id,
        "season_id": season_id,
        "home_team_id": home_team_id,
        "away_team_id": away_team_id,
        "kickoff": kickoff,
        "kickoff_utc": kickoff.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "prediction_created_at_utc": created.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "feature_record_generated_at_utc": feature_created.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "feature_record_sha256": feature_hash,
        "model_version": model_version,
        "weight_config_id": weight_config_id,
        "probabilities": probabilities,
        "predicted_outcome": max(OUTCOMES, key=lambda label: probabilities[label]),
        "actual_outcome": actual_outcome,
        "home_goals": home_goals,
        "away_goals": away_goals,
        "result_source_id": actual["source_id"],
        "result_source_url": actual["source_url"],
        "result_observed_at_utc": actual["result_observed_at_utc"],
        "result_record_hash": actual["record_hash"],
    }


def _validate_baseline_result(
    row: Mapping[str, Any],
    *,
    evaluation_start: datetime,
) -> dict[str, Any]:
    fixture_id = str(row.get("fixture_id") or "").strip()
    if not fixture_id:
        raise ValueError("Baseline result is missing fixture_id")
    kickoff = _utc(row.get("kickoff_utc"), f"Baseline {fixture_id}.kickoff_utc")
    observed = _utc(
        row.get("result_observed_at_utc"),
        f"Baseline {fixture_id}.result_observed_at_utc",
    )
    if kickoff >= evaluation_start or observed >= evaluation_start:
        raise ValueError(f"Baseline result {fixture_id} is not strictly before evaluation start")
    home_goals, away_goals, actual = _validate_result(
        row,
        kickoff=kickoff,
        observed_not_after=evaluation_start,
        prefix=f"Baseline result {fixture_id}",
    )
    return {
        "fixture_id": fixture_id,
        "kickoff": kickoff,
        "actual_outcome": actual,
        "home_goals": home_goals,
        "away_goals": away_goals,
        "source_id": row["source_id"],
        "source_url": row["source_url"],
        "result_observed_at_utc": row["result_observed_at_utc"],
        "record_hash": row["record_hash"],
    }


def _brier(probabilities: Mapping[str, float], actual: str) -> float:
    return sum(
        (probabilities[label] - (1.0 if label == actual else 0.0)) ** 2
        for label in OUTCOMES
    )


def _log_loss(probabilities: Mapping[str, float], actual: str) -> tuple[float, bool]:
    probability = probabilities[actual]
    clipped = max(probability, LOG_LOSS_FLOOR)
    return -math.log(clipped), probability < LOG_LOSS_FLOOR


def _calibration(
    rows: Sequence[Mapping[str, Any]], bins: int
) -> dict[str, Any]:
    by_class: dict[str, list[dict[str, Any]]] = {}
    weighted_error = 0.0
    total_class_predictions = len(rows) * len(OUTCOMES)
    for label in OUTCOMES:
        class_bins = []
        for bin_index in range(bins):
            lower = bin_index / bins
            upper = (bin_index + 1) / bins
            entries = []
            for row in rows:
                probability = row["probabilities"][label]
                in_bin = (
                    lower <= probability < upper
                    or (bin_index == bins - 1 and probability == 1.0)
                )
                if in_bin:
                    entries.append((probability, 1.0 if row["actual_outcome"] == label else 0.0))
            if entries:
                mean_probability = sum(item[0] for item in entries) / len(entries)
                observed_frequency = sum(item[1] for item in entries) / len(entries)
                absolute_error = abs(mean_probability - observed_frequency)
                weighted_error += len(entries) / total_class_predictions * absolute_error
            else:
                mean_probability = None
                observed_frequency = None
                absolute_error = None
            class_bins.append({
                "bin_index": bin_index,
                "lower_inclusive": lower,
                "upper_exclusive": upper if bin_index < bins - 1 else 1.0,
                "count": len(entries),
                "mean_predicted_probability": mean_probability,
                "observed_frequency": observed_frequency,
                "absolute_calibration_error": absolute_error,
            })
        by_class[label] = class_bins
    return {
        "method": "one_vs_rest_equal_width_bins",
        "bin_count": bins,
        "expected_calibration_error": weighted_error if rows else None,
        "classwise_reliability": by_class,
        "sample_unit": "fixture-class probability pairs",
    }


def _metrics(rows: Sequence[Mapping[str, Any]], baseline_probabilities: Mapping[str, float] | None,
             calibration_bins: int) -> dict[str, Any]:
    count = len(rows)
    if count == 0:
        return {
            "sample_size": 0,
            "accuracy": None,
            "brier_score": None,
            "log_loss": None,
            "zero_actual_probability_count": 0,
            "confusion_matrix": {actual: {predicted: 0 for predicted in OUTCOMES} for actual in OUTCOMES},
            "actual_class_counts": {label: 0 for label in OUTCOMES},
            "predicted_class_counts": {label: 0 for label in OUTCOMES},
            "calibration": _calibration([], calibration_bins),
        }

    correct = 0
    brier_total = 0.0
    log_total = 0.0
    zero_actual_probability_count = 0
    confusion = {actual: {predicted: 0 for predicted in OUTCOMES} for actual in OUTCOMES}
    actual_counts = Counter()
    predicted_counts = Counter()
    baseline_brier_total = 0.0
    baseline_correct = 0
    for row in rows:
        actual = row["actual_outcome"]
        predicted = row["predicted_outcome"]
        actual_counts[actual] += 1
        predicted_counts[predicted] += 1
        confusion[actual][predicted] += 1
        correct += predicted == actual
        brier_total += _brier(row["probabilities"], actual)
        log_loss, zero = _log_loss(row["probabilities"], actual)
        log_total += log_loss
        zero_actual_probability_count += zero
        if baseline_probabilities is not None:
            baseline_predicted = max(OUTCOMES, key=lambda label: baseline_probabilities[label])
            baseline_correct += baseline_predicted == actual
            baseline_brier_total += _brier(baseline_probabilities, actual)

    brier_score = brier_total / count
    baseline_brier = baseline_brier_total / count if baseline_probabilities is not None else None
    return {
        "sample_size": count,
        "accuracy": correct / count,
        "brier_score": brier_score,
        "brier_score_convention": "mean sum of squared errors across home/draw/away; range 0 to 2; lower is better",
        "log_loss": log_total / count,
        "log_loss_probability_floor": LOG_LOSS_FLOOR,
        "zero_actual_probability_count": zero_actual_probability_count,
        "confusion_matrix": confusion,
        "actual_class_counts": {label: actual_counts[label] for label in OUTCOMES},
        "predicted_class_counts": {label: predicted_counts[label] for label in OUTCOMES},
        "calibration": _calibration(rows, calibration_bins),
        "baseline": (
            {
                "accuracy": baseline_correct / count,
                "brier_score": baseline_brier,
                "brier_skill_score": (
                    1.0 - brier_score / baseline_brier
                    if baseline_brier and baseline_brier > 0 else None
                ),
            }
            if baseline_probabilities is not None else None
        ),
    }


def build_evaluation_report(
    predictions: Sequence[Mapping[str, Any]],
    baseline_results: Sequence[Mapping[str, Any]],
    *,
    evaluation_start_utc: str,
    evaluation_end_utc: str,
    evaluation_as_of_utc: str,
    calibration_bins: int = 10,
) -> dict[str, Any]:
    start = _utc(evaluation_start_utc, "evaluation_start_utc")
    end = _utc(evaluation_end_utc, "evaluation_end_utc")
    as_of = _utc(evaluation_as_of_utc, "evaluation_as_of_utc")
    if start >= end:
        raise ValueError("Evaluation start must be earlier than evaluation end")
    if as_of < end:
        raise ValueError("Evaluation as-of time must be at/after evaluation end")
    if isinstance(calibration_bins, bool) or not isinstance(calibration_bins, int) or calibration_bins < 2:
        raise ValueError("calibration_bins must be an integer >= 2")

    baseline = [
        _validate_baseline_result(row, evaluation_start=start)
        for row in baseline_results
    ]
    if not baseline:
        raise ValueError("At least one pre-evaluation baseline result is required")
    baseline_ids = [row["fixture_id"] for row in baseline]
    if len(set(baseline_ids)) != len(baseline_ids):
        raise ValueError("Duplicate baseline fixture IDs")
    baseline_counts = Counter(row["actual_outcome"] for row in baseline)
    baseline_total = len(baseline)
    baseline_probabilities = {
        label: (baseline_counts[label] + BASELINE_LAPLACE_ALPHA)
        / (baseline_total + BASELINE_LAPLACE_ALPHA * len(OUTCOMES))
        for label in OUTCOMES
    }

    evaluated = [
        _validate_prediction(
            row,
            evaluation_start=start,
            evaluation_end=end,
            as_of=as_of,
        )
        for row in predictions
    ]
    if not evaluated:
        raise ValueError("No valid stored predictions fall inside the evaluation window")
    prediction_ids = [row["prediction_id"] for row in evaluated]
    fixture_ids = [row["fixture_id"] for row in evaluated]
    if len(set(prediction_ids)) != len(prediction_ids):
        raise ValueError("Duplicate prediction IDs")
    if len(set(fixture_ids)) != len(fixture_ids):
        raise ValueError("Duplicate evaluation fixture IDs")
    if set(fixture_ids).intersection(baseline_ids):
        raise ValueError("Baseline and evaluation windows contain overlapping fixture IDs")

    model_versions = {row["model_version"] for row in evaluated}
    weight_configs = {row["weight_config_id"] for row in evaluated}
    if len(model_versions) != 1 or len(weight_configs) != 1:
        raise ValueError("Do not mix model versions or weight configurations in one evaluation")
    evaluated.sort(key=lambda row: (row["kickoff"], row["fixture_id"]))

    overall = _metrics(evaluated, baseline_probabilities, calibration_bins)
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in evaluated:
        grouped[(row["competition_id"], row["season_id"])].append(row)
    breakdowns = []
    for (competition, season), rows in sorted(grouped.items()):
        breakdowns.append({
            "competition_id": competition,
            "season_id": season,
            "metrics": _metrics(rows, baseline_probabilities, calibration_bins),
        })

    return {
        "schema_version": EVALUATION_VERSION,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "evaluation_window": {
            "start_utc_inclusive": start.isoformat(timespec="seconds").replace("+00:00", "Z"),
            "end_utc_exclusive": end.isoformat(timespec="seconds").replace("+00:00", "Z"),
            "as_of_utc": as_of.isoformat(timespec="seconds").replace("+00:00", "Z"),
            "method": "chronological_holdout",
            "prediction_window_boundary": "[start, end)",
            "predicted_outcome_tie_break_order": list(OUTCOMES),
        },
        "model_version": next(iter(model_versions)),
        "weight_config_id": next(iter(weight_configs)),
        "prediction_count": len(evaluated),
        "data_quality": {
            "invalid_record_count": 0,
            "missing_probability_count": 0,
            "missing_final_result_count": 0,
            "prediction_ready_feature_record_count": len(evaluated),
            "rejected_records_policy": "Fail closed; any invalid or missing record aborts evaluation",
        },
        "baseline_training_match_count": len(baseline),
        "baseline_training_class_counts": {label: baseline_counts[label] for label in OUTCOMES},
        "baseline_probabilities": baseline_probabilities,
        "metrics": overall,
        "competition_season_breakdowns": breakdowns,
        "leakage_checks": {
            "prediction_created_before_kickoff": True,
            "feature_record_generated_before_kickoff": True,
            "final_results_observed_at_or_after_kickoff": True,
            "baseline_results_observed_before_evaluation_start": True,
            "chronological_holdout_only": True,
            "model_versions_mixed": False,
            "weight_configurations_mixed": False,
        },
        "source_provenance": {
            "evaluation_results": [
                {
                    "fixture_id": row["fixture_id"],
                    "source_id": row["result_source_id"],
                    "source_url": row["result_source_url"],
                    "result_observed_at_utc": row["result_observed_at_utc"],
                    "record_hash": row["result_record_hash"],
                }
                for row in evaluated
            ],
            "baseline_results": [
                {
                    "fixture_id": row["fixture_id"],
                    "source_id": row["source_id"],
                    "source_url": row["source_url"],
                    "result_observed_at_utc": row["result_observed_at_utc"],
                    "record_hash": row["record_hash"],
                }
                for row in baseline
            ],
            "feature_record_hashes": sorted({row["feature_record_sha256"] for row in evaluated}),
        },
        "boundaries": {
            "predictions_generated": False,
            "model_trained_or_refitted": False,
            "calibration_parameters_changed": False,
            "model_weights_changed": False,
            "training_rows_emitted": False,
            "missing_values_imputed": False,
        },
        "prediction_rows": evaluated,
    }


def _json_default(value: object) -> str:
    """Serialize datetime objects in the report (e.g. prediction row timestamps)."""
    if isinstance(value, datetime):
        return value.isoformat()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def write_evaluation_report(report: Mapping[str, Any], output_dir: str | Path) -> tuple[Path, Path]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    stamp = (
        str(report["generated_at_utc"])
        .replace("-", "")
        .replace(":", "")
        .replace("T", "_")
        .replace("Z", "")
    )
    json_path = output / f"prediction_evaluation_{stamp}.json"
    md_path = output / f"prediction_evaluation_{stamp}.md"
    if json_path.exists() or md_path.exists():
        raise FileExistsError(f"Refusing to overwrite evaluation report: {stamp}")
    json_path.write_text(
        json.dumps(
            report,
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
            default=_json_default,
        )
        + "\n",
        encoding="utf-8",
    )
    metrics = report["metrics"]
    lines = [
        "# Chronological 1X2 prediction evaluation",
        "",
        f"- Evaluation window: {report['evaluation_window']['start_utc_inclusive']} to {report['evaluation_window']['end_utc_exclusive']}",
        f"- As of: {report['evaluation_window']['as_of_utc']}",
        f"- Model version: {report['model_version']}",
        f"- Weight config: {report['weight_config_id']}",
        f"- Stored predictions evaluated: {report['prediction_count']}",
        f"- Pre-evaluation baseline results: {report['baseline_training_match_count']}",
        "",
        "## Metrics",
        "",
        f"- Accuracy: {metrics['accuracy']}",
        f"- Multiclass Brier score: {metrics['brier_score']}",
        f"- Log loss: {metrics['log_loss']}",
        f"- Expected calibration error: {metrics['calibration']['expected_calibration_error']}",
        f"- Baseline Brier score: {(metrics.get('baseline') or {}).get('brier_score')}",
        f"- Brier skill score: {(metrics.get('baseline') or {}).get('brier_skill_score')}",
        "",
        "No predictions, training, refitting, calibration corrections or model-weight changes were performed.",
        "",
    ]
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return json_path, md_path


def _load_list(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        payload = payload.get("records")
    if not isinstance(payload, list):
        raise ValueError(f"{path} must contain a JSON array or an object with records[]")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--baseline-results", required=True, type=Path)
    parser.add_argument("--evaluation-start", required=True)
    parser.add_argument("--evaluation-end", required=True)
    parser.add_argument("--evaluation-as-of", required=True)
    parser.add_argument("--output-dir", default="diagnostics", type=Path)
    parser.add_argument("--calibration-bins", default=10, type=int)
    args = parser.parse_args()
    report = build_evaluation_report(
        _load_list(args.predictions),
        _load_list(args.baseline_results),
        evaluation_start_utc=args.evaluation_start,
        evaluation_end_utc=args.evaluation_end,
        evaluation_as_of_utc=args.evaluation_as_of,
        calibration_bins=args.calibration_bins,
    )
    write_evaluation_report(report, args.output_dir)
    print(json.dumps({
        "prediction_count": report["prediction_count"],
        "accuracy": report["metrics"]["accuracy"],
        "brier_score": report["metrics"]["brier_score"],
        "log_loss": report["metrics"]["log_loss"],
        "expected_calibration_error": report["metrics"]["calibration"]["expected_calibration_error"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
