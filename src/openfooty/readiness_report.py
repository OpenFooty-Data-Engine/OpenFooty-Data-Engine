"""Publish one operator-readable readiness table for backtest and forward paths."""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

READINESS_REPORT_VERSION = "prediction-readiness-report-v1"


def _text(value: object) -> str:
    return str(value or "").strip()


def _sha256(payload: object) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
            "utf-8"
        )
    ).hexdigest()


def _stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _backtest_rows(corpus: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows = corpus.get("rows") or []
    summary = (corpus.get("summary") or {}).get("by_season") or {}
    grouped: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[_text(row.get("season_id"))].append(row)
    output = []
    for season_id in corpus.get("season_ids") or []:
        season_rows = grouped.get(season_id, [])
        coverage = [row.get("coverage") or {} for row in season_rows]
        kickoffs = sorted(_text(row.get("kickoff_utc")) for row in season_rows)
        item = summary.get(season_id) or {}
        output.append({
            "season_id": season_id,
            "evaluable_fixtures": len(season_rows),
            "completed_fixtures": item.get("completed_fixtures"),
            "included_fixtures": item.get("included_fixtures"),
            "excluded_fixtures": item.get("excluded_fixtures"),
            "exclusion_reason_counts": item.get("exclusion_reason_counts") or {},
            "date_range": {
                "first_kickoff_utc": kickoffs[0] if kickoffs else None,
                "last_kickoff_utc": kickoffs[-1] if kickoffs else None,
            },
            "feature_coverage": {
                "fixtures_with_both_sos_complete": sum(
                    bool(row.get("home_sos_complete")) and bool(row.get("away_sos_complete"))
                    for row in coverage
                ),
                "fixtures_with_temporal_history_complete": sum(
                    bool(((row.get("temporal_features") or {}).get("home_team") or {}).get("history", {}).get("coverage_complete"))
                    and bool(((row.get("temporal_features") or {}).get("away_team") or {}).get("history", {}).get("coverage_complete"))
                    for row in season_rows
                ),
            },
            "statistics_coverage": {
                "fixtures_with_statistics": sum(bool(row.get("statistics_rows")) for row in coverage),
                "statistics_rows": sum(int(row.get("statistics_rows") or 0) for row in coverage),
            },
        })
    return output


def _forward_rows(forward: Mapping[str, Any]) -> dict[str, Any]:
    records = forward.get("records") or []
    by_competition: dict[str, dict[str, int]] = defaultdict(
        lambda: {"fixtures": 0, "ready": 0, "blocked": 0}
    )
    for record in records:
        bucket = by_competition[_text(record.get("competition_id")) or "unknown"]
        bucket["fixtures"] += 1
        if record.get("readiness_status") in {"FULL", "LIMITED"} and not record.get("block_reasons"):
            bucket["ready"] += 1
        else:
            bucket["blocked"] += 1
    return {
        "status": forward.get("status"),
        "run_date_utc": forward.get("run_date_utc"),
        "window": forward.get("window"),
        "fixtures_in_horizon": forward.get("fixtures_in_horizon", 0),
        "ready_packages": forward.get("ready_packages", 0),
        "blocked_packages": forward.get("blocked_packages", 0),
        "block_reason_counts": forward.get("block_reason_counts") or {},
        "by_competition": dict(sorted(by_competition.items())),
    }


def build_readiness_report(
    corpus: Mapping[str, Any],
    forward: Mapping[str, Any],
    *,
    generated_at_utc: str | None = None,
) -> dict[str, Any]:
    generated = (
        datetime.fromisoformat(generated_at_utc.replace("Z", "+00:00"))
        if generated_at_utc
        else datetime.now(timezone.utc)
    )
    if generated.tzinfo is None or generated.utcoffset() is None:
        raise ValueError("generated_at_utc must be timezone-aware")
    backtest = _backtest_rows(corpus)
    forward_rows = _forward_rows(forward)
    identity_blocked = sorted({
        _text(record.get("competition_id"))
        for record in forward.get("records") or []
        if "FIXTURE_IDENTITY_UNRESOLVED" in (record.get("block_reasons") or [])
    })
    history_limited = sorted({
        _text(record.get("competition_id"))
        for record in forward.get("records") or []
        if "INSUFFICIENT_HISTORY" in (record.get("block_reasons") or [])
    })
    statistics_missing = all(
        item["statistics_coverage"]["statistics_rows"] == 0 for item in backtest
    )
    report = {
        "schema_version": 1,
        "report_type": "prediction_readiness_report",
        "readiness_report_version": READINESS_REPORT_VERSION,
        "generated_at_utc": _stamp(generated),
        "backtest_competition_id": corpus.get("competition_id"),
        "forward_competitions": sorted(
            {_text(record.get("competition_id")) for record in forward.get("records") or []}
        ),
        "backtest": {
            "corpus_sha256": corpus.get("corpus_sha256"),
            "corpus_version": corpus.get("corpus_version"),
            "by_season": backtest,
        },
        "forward": forward_rows,
        "gaps": {
            "identity_blocked_competitions": identity_blocked,
            "history_limited_competitions": history_limited,
            "statistics_missing": statistics_missing,
        },
        "model_predictions": "NO_MODEL_PREDICTIONS",
        "model_skill_claim": False,
        "boundaries": {
            "provider_requests": 0,
            "canonical_writes": 0,
            "model_predictions": 0,
        },
    }
    report["report_sha256"] = _sha256(report)
    return report


def write_readiness_report(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    digest = _text(report.get("report_sha256"))
    if len(digest) != 64:
        raise ValueError("report_sha256 must be a 64-character digest")
    path = output / f"prediction_readiness_{digest[:16]}.json"
    text = json.dumps(dict(report), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") != text:
        raise FileExistsError(f"Refusing to overwrite a different readiness report: {path}")
    path.write_text(text, encoding="utf-8")
    return path


def render_readiness_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        "# Prediction readiness (BT-07)",
        "",
        f"- Backtest competition: `{report['backtest_competition_id']}`",
        f"- Forward competitions: {', '.join(f'`{item}`' for item in report['forward_competitions']) or 'none'}",
        f"- Backtest corpus: `{report['backtest']['corpus_sha256']}`",
        f"- Forward status: `{report['forward']['status']}`",
        f"- Forward run date: `{report['forward']['run_date_utc']}`",
        "",
        "## Backtest",
        "",
        "| Season | Evaluable | Completed | Excluded | Both SOS complete | Temporal complete | Statistics rows |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for item in report["backtest"]["by_season"]:
        lines.append(
            f"| {item['season_id']} | {item['evaluable_fixtures']} | {item['completed_fixtures']} | "
            f"{item['excluded_fixtures']} | {item['feature_coverage']['fixtures_with_both_sos_complete']} | "
            f"{item['feature_coverage']['fixtures_with_temporal_history_complete']} | "
            f"{item['statistics_coverage']['statistics_rows']} |"
        )
    lines.extend(
        [
            "",
            "## Forward",
            "",
            f"- Fixtures in horizon: {report['forward']['fixtures_in_horizon']}",
            f"- Ready packages: {report['forward']['ready_packages']}",
            f"- Blocked packages: {report['forward']['blocked_packages']}",
            "",
            "| Reason | Count |",
            "|---|---:|",
        ]
    )
    for reason, count in report["forward"]["block_reason_counts"].items():
        lines.append(f"| `{reason}` | {count} |")
    lines.extend(
        [
            "",
            "## Gaps",
            "",
            f"- Identity blocked competitions: {', '.join(report['gaps']['identity_blocked_competitions']) or 'none'}",
            f"- History limited competitions: {', '.join(report['gaps']['history_limited_competitions']) or 'none'}",
            f"- Statistics missing: {report['gaps']['statistics_missing']}",
            "",
            "No model predictions exist. No accuracy, Brier score, log loss or calibration is reported.",
            "",
        ]
    )
    return "\n".join(lines)
