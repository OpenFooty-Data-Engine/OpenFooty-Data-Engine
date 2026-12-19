"""Report a class-frequency reference point without claiming model skill.

The report uses the same Laplace add-one smoothing as `evaluation.py`. It
reports baseline support and holdout class counts only. It does not produce
probabilities for fixtures, fit a model, or report accuracy, Brier, log loss or
calibration as model results.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping

from .availability_reconstruction import (
    EVALUATION_PATH,
    RECONSTRUCTED_KICKOFF_PLUS_LAG,
    load_policy as load_availability_policy,
    resolve_availability,
)
from .evaluation import BASELINE_LAPLACE_ALPHA, OUTCOMES
from .prediction_data_adapter import _kickoff_utc, _read_csv

BASELINE_VERSION = "class-frequency-baseline-v1"
COMPLETED_STATUSES = frozenset({"completed", "finished", "played", "ft", "final"})
RESULT_STATUSES = frozenset({"final", "completed", "finished", "ft"})
MINIMUM_BASELINE_MATCHES = 30


def _text(value: object) -> str:
    return str(value or "").strip()


def _utc(value: object) -> datetime | None:
    text = _text(value)
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _sha256(payload: object) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
            "utf-8"
        )
    ).hexdigest()


def _outcome(home_goals: int, away_goals: int) -> str:
    if home_goals > away_goals:
        return "home"
    if home_goals < away_goals:
        return "away"
    return "draw"


def _laplace(counts: Mapping[str, int], total: int) -> dict[str, float]:
    return {
        label: (int(counts.get(label, 0)) + BASELINE_LAPLACE_ALPHA)
        / (total + BASELINE_LAPLACE_ALPHA * len(OUTCOMES))
        for label in OUTCOMES
    }


def _baseline_results(
    *,
    data_dir: Path,
    competition_id: str,
    season_id: str,
    holdout_start: datetime,
    generated_at: datetime,
    policy: Mapping[str, Any],
) -> tuple[list[dict[str, Any]], list[str]]:
    fixtures = _read_csv(data_dir, "fixtures")
    results = _read_csv(data_dir, "results")
    results_by_fixture = {_text(row.get("fixture_id")): row for row in results}
    rows: list[dict[str, Any]] = []
    diagnostics: list[str] = []
    for fixture in fixtures:
        if (
            _text(fixture.get("competition_id")) != competition_id
            or _text(fixture.get("season_id")) != season_id
            or _text(fixture.get("status")).casefold() not in COMPLETED_STATUSES
        ):
            continue
        fixture_id = _text(fixture.get("fixture_id"))
        kickoff_text, kickoff_error = _kickoff_utc(dict(fixture))
        if kickoff_error or not kickoff_text:
            diagnostics.append(f"{fixture_id}:kickoff_{kickoff_error or 'unresolved'}")
            continue
        kickoff = _utc(kickoff_text)
        if kickoff is None or kickoff >= holdout_start:
            continue
        result = results_by_fixture.get(fixture_id)
        if not result:
            diagnostics.append(f"{fixture_id}:result_missing")
            continue
        if _text(result.get("result_status")).casefold() not in RESULT_STATUSES:
            diagnostics.append(f"{fixture_id}:result_not_final")
            continue
        home_text = _text(result.get("home_score"))
        away_text = _text(result.get("away_score"))
        if not home_text.isdigit() or not away_text.isdigit():
            diagnostics.append(f"{fixture_id}:result_score_invalid")
            continue
        try:
            availability = resolve_availability(
                source_id=_text(result.get("source_id")),
                dataset="results",
                kickoff_utc=kickoff_text,
                retrieved_at_utc=_text(result.get("retrieved_at_utc")),
                mode=RECONSTRUCTED_KICKOFF_PLUS_LAG,
                path=EVALUATION_PATH,
                policy=policy,
                reconstructed_at_utc=_stamp(generated_at),
            )
        except ValueError as error:
            diagnostics.append(f"{fixture_id}:availability_{error}")
            continue
        observed = _utc(availability["availability_utc"])
        if observed is None or observed >= holdout_start:
            diagnostics.append(f"{fixture_id}:available_at_or_after_holdout_start")
            continue
        home_goals = int(home_text)
        away_goals = int(away_text)
        rows.append(
            {
                "fixture_id": fixture_id,
                "kickoff_utc": _stamp(kickoff),
                "result_observed_at_utc": _stamp(observed),
                "availability_basis": RECONSTRUCTED_KICKOFF_PLUS_LAG,
                "original_retrieved_at_utc": _text(result.get("retrieved_at_utc")),
                "home_goals": home_goals,
                "away_goals": away_goals,
                "actual_outcome": _outcome(home_goals, away_goals),
                "source_id": _text(result.get("source_id")),
                "source_url": _text(result.get("source_url")),
                "record_hash": _text(result.get("record_hash")).lower(),
            }
        )
    rows.sort(key=lambda row: (row["kickoff_utc"], row["fixture_id"]))
    return rows, sorted(set(diagnostics))


def build_class_frequency_baseline(
    corpus_report: Mapping[str, Any],
    *,
    data_dir: str | Path,
    generated_at_utc: str | None = None,
    minimum_baseline_matches: int = MINIMUM_BASELINE_MATCHES,
) -> dict[str, Any]:
    generated = _utc(generated_at_utc) if generated_at_utc else datetime.now(timezone.utc)
    if generated is None:
        raise ValueError("generated_at_utc must be timezone-aware")
    competition_id = _text(corpus_report.get("competition_id"))
    if not competition_id:
        raise ValueError("corpus report is missing competition_id")
    season_ids = [str(item) for item in corpus_report.get("season_ids") or []]
    if not season_ids:
        raise ValueError("corpus report is missing season_ids")
    rows = corpus_report.get("rows") or []
    by_season_summary = (corpus_report.get("summary") or {}).get("by_season") or {}
    policy = load_availability_policy()

    baselines = []
    for index, season_id in enumerate(season_ids):
        holdout_rows = [row for row in rows if _text(row.get("season_id")) == season_id]
        if not holdout_rows:
            baselines.append(
                {
                    "season_id": season_id,
                    "status": "BLOCKED_NO_CORPUS_ROWS",
                    "baseline_probabilities": None,
                    "baseline_training_match_count": 0,
                }
            )
            continue
        holdout_start = min(
            _utc(row.get("kickoff_utc"))
            for row in holdout_rows
            if _utc(row.get("kickoff_utc"))
        )
        holdout_end = max(
            _utc(row.get("kickoff_utc"))
            for row in holdout_rows
            if _utc(row.get("kickoff_utc"))
        ) + timedelta(seconds=1)
        baseline_season = season_ids[index - 1] if index > 0 else season_id
        baseline_rows, diagnostics = _baseline_results(
            data_dir=Path(data_dir),
            competition_id=competition_id,
            season_id=baseline_season,
            holdout_start=holdout_start,
            generated_at=generated,
            policy=policy,
        )
        counts = Counter(row["actual_outcome"] for row in baseline_rows)
        total = len(baseline_rows)
        probabilities = _laplace(counts, total) if total else None
        if total == 0:
            status = "BLOCKED_NO_BASELINE_SUPPORT"
        elif total < minimum_baseline_matches:
            status = "LIMITED_BASELINE_SUPPORT"
        else:
            status = "REFERENCE_ONLY"
        holdout_counts = Counter(row["outcome"]["result"] for row in holdout_rows)
        summary = by_season_summary.get(season_id) or {}
        baselines.append(
            {
                "season_id": season_id,
                "status": status,
                "holdout_window": {
                    "start_utc_inclusive": _stamp(holdout_start),
                    "end_utc_exclusive": _stamp(holdout_end),
                },
                "holdout_fixture_count": len(holdout_rows),
                "holdout_class_counts": {
                    label: holdout_counts.get(label, 0)
                    for label in ("home_win", "draw", "away_win")
                },
                "baseline_source_season": baseline_season,
                "baseline_training_match_count": total,
                "minimum_baseline_matches": minimum_baseline_matches,
                "baseline_training_class_counts": {
                    label: counts.get(label, 0) for label in OUTCOMES
                },
                "baseline_probabilities": probabilities,
                "laplace_alpha": BASELINE_LAPLACE_ALPHA,
                "baseline_timing_basis": RECONSTRUCTED_KICKOFF_PLUS_LAG,
                "coverage_denominators": {
                    "completed_fixtures": summary.get("completed_fixtures"),
                    "included_fixtures": summary.get("included_fixtures"),
                    "excluded_fixtures": summary.get("excluded_fixtures"),
                    "exclusion_reason_counts": summary.get("exclusion_reason_counts") or {},
                    "statistics_rows": sum(
                        int((row.get("coverage") or {}).get("statistics_rows") or 0)
                        for row in holdout_rows
                    ),
                    "fixtures_with_statistics": sum(
                        bool((row.get("coverage") or {}).get("statistics_rows"))
                        for row in holdout_rows
                    ),
                    "fixtures_with_both_sos_complete": sum(
                        bool((row.get("coverage") or {}).get("home_sos_complete"))
                        and bool((row.get("coverage") or {}).get("away_sos_complete"))
                        for row in holdout_rows
                    ),
                },
                "baseline_diagnostics": diagnostics,
                "baseline_results_sha256": _sha256(baseline_rows),
            }
        )

    statuses = {item["status"] for item in baselines}
    if statuses == {"REFERENCE_ONLY"}:
        status = "REPORTED"
    elif "BLOCKED_NO_BASELINE_SUPPORT" in statuses and len(statuses) == 1:
        status = "BLOCKED_NO_BASELINE_SUPPORT"
    else:
        status = "PARTIAL"
    report = {
        "schema_version": 1,
        "report_type": "class_frequency_baseline",
        "baseline_version": BASELINE_VERSION,
        "status": status,
        "generated_at_utc": _stamp(generated),
        "competition_id": competition_id,
        "season_ids": season_ids,
        "baseline_method": "laplace_add_one_historical_class_frequency",
        "laplace_alpha": BASELINE_LAPLACE_ALPHA,
        "model_predictions": "NO_MODEL_PREDICTIONS",
        "model_metrics": None,
        "model_skill_claim": False,
        "not_reported_reason": (
            "No stored model predictions exist. Accuracy, Brier, log loss and "
            "calibration are not reported because they would describe a model "
            "that has not produced predictions."
        ),
        "baselines": baselines,
        "corpus_sha256": corpus_report.get("corpus_sha256"),
        "corpus_version": corpus_report.get("corpus_version"),
    }
    report["report_sha256"] = _sha256(report)
    return report


def write_baseline_report(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    digest = _text(report.get("report_sha256"))
    if len(digest) != 64:
        raise ValueError("report_sha256 must be a 64-character digest")
    path = output / f"class_frequency_baseline_{digest[:16]}.json"
    payload = json.dumps(dict(report), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") != payload:
        raise FileExistsError(f"Refusing to overwrite a different baseline report: {path}")
    path.write_text(payload, encoding="utf-8")
    return path


def render_baseline_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        "# Class-frequency baseline (BT-06)",
        "",
        f"- Status: `{report['status']}`",
        f"- Competition: `{report['competition_id']}`",
        f"- Method: `{report['baseline_method']}` (Laplace alpha {report['laplace_alpha']})",
        f"- Model predictions: `{report['model_predictions']}`",
        f"- Model skill claim: `{report['model_skill_claim']}`",
        f"- Corpus SHA-256: `{report['corpus_sha256']}`",
        "",
        "This is a reference point, not evidence that any prediction model has predictive skill.",
        "",
        "| Season | Baseline season | Training matches | Holdout fixtures | Status |",
        "|---|---|---:|---:|---|",
    ]
    for item in report["baselines"]:
        lines.append(
            f"| {item['season_id']} | {item.get('baseline_source_season')} | "
            f"{item['baseline_training_match_count']} | {item.get('holdout_fixture_count', 0)} | "
            f"{item['status']} |"
        )
    lines.extend(["", "## Baseline probabilities", ""])
    for item in report["baselines"]:
        probabilities = item.get("baseline_probabilities")
        if probabilities:
            lines.append(
                f"- {item['season_id']}: home {probabilities['home']:.6f}, "
                f"draw {probabilities['draw']:.6f}, away {probabilities['away']:.6f}"
            )
        else:
            lines.append(f"- {item['season_id']}: no baseline support")
    lines.extend(
        [
            "",
            "## Coverage denominators",
            "",
            "| Season | Completed | Included | Excluded | Stats rows | Both SOS complete |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for item in report["baselines"]:
        coverage = item.get("coverage_denominators") or {}
        lines.append(
            f"| {item['season_id']} | {coverage.get('completed_fixtures')} | "
            f"{coverage.get('included_fixtures')} | {coverage.get('excluded_fixtures')} | "
            f"{coverage.get('statistics_rows')} | {coverage.get('fixtures_with_both_sos_complete')} |"
        )
    lines.extend(
        [
            "",
            "No accuracy, Brier score, log loss or calibration is reported. Those",
            "metrics require stored model predictions, and none exist.",
            "",
        ]
    )
    return "\n".join(lines)
