"""Compare the T-7 and T-1 corpora without merging them."""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

HORIZON_REPORT_VERSION = "horizon-sensitivity-v1"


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


def _rows_by_fixture(corpus: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    return {
        _text(row.get("fixture_id")): row
        for row in corpus.get("rows") or []
        if _text(row.get("fixture_id"))
    }


def _season_summary(corpus: Mapping[str, Any]) -> dict[str, Any]:
    rows = corpus.get("rows") or []
    by_season: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        by_season[_text(row.get("season_id"))].append(row)
    summary = (corpus.get("summary") or {}).get("by_season") or {}
    output = {}
    for season_id in corpus.get("season_ids") or []:
        season_rows = by_season.get(season_id, [])
        coverage = [row.get("coverage") or {} for row in season_rows]
        output[season_id] = {
            "included_fixtures": len(season_rows),
            "completed_fixtures": (summary.get(season_id) or {}).get("completed_fixtures"),
            "excluded_fixtures": (summary.get(season_id) or {}).get("excluded_fixtures"),
            "exclusion_reason_counts": (summary.get(season_id) or {}).get("exclusion_reason_counts") or {},
            "both_sos_complete": sum(
                bool(row.get("home_sos_complete")) and bool(row.get("away_sos_complete"))
                for row in coverage
            ),
            "temporal_complete": sum(
                bool(((row.get("temporal_features") or {}).get("home_team") or {}).get("history", {}).get("coverage_complete"))
                and bool(((row.get("temporal_features") or {}).get("away_team") or {}).get("history", {}).get("coverage_complete"))
                for row in season_rows
            ),
            "statistics_rows": sum(int(row.get("statistics_rows") or 0) for row in coverage),
            "mean_home_used_matches": (
                sum(int(row.get("home_used_matches") or 0) for row in coverage) / len(coverage)
                if coverage else 0
            ),
            "mean_away_used_matches": (
                sum(int(row.get("away_used_matches") or 0) for row in coverage) / len(coverage)
                if coverage else 0
            ),
        }
    return output


def build_horizon_sensitivity(
    t7: Mapping[str, Any],
    t1: Mapping[str, Any],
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
    h7 = t7.get("horizon_days")
    h1 = t1.get("horizon_days")
    if h7 == h1:
        raise ValueError("The two corpora must use different horizons.")
    if t7.get("corpus_sha256") == t1.get("corpus_sha256"):
        raise ValueError("The two corpora must have different content hashes.")
    rows7 = _rows_by_fixture(t7)
    rows1 = _rows_by_fixture(t1)
    shared = sorted(set(rows7) & set(rows1))
    changed = [
        fixture_id for fixture_id in shared
        if rows7[fixture_id].get("row_sha256") != rows1[fixture_id].get("row_sha256")
    ]
    only7 = sorted(set(rows7) - set(rows1))
    only1 = sorted(set(rows1) - set(rows7))
    outcomes = Counter(
        _text((row.get("outcome") or {}).get("result"))
        for corpus in (t7, t1)
        for row in corpus.get("rows") or []
    )
    status = "COMPARABLE" if t7.get("rows") and t1.get("rows") else "BLOCKED_EMPTY_CORPUS"
    report = {
        "schema_version": 1,
        "report_type": "horizon_sensitivity",
        "horizon_sensitivity_version": HORIZON_REPORT_VERSION,
        "status": status,
        "generated_at_utc": _stamp(generated),
        "competition_id": t7.get("competition_id"),
        "horizons": {
            "t7": {
                "horizon_days": h7,
                "corpus_sha256": t7.get("corpus_sha256"),
                "generated_at_utc": t7.get("generated_at_utc"),
                "rows": len(t7.get("rows") or []),
            },
            "t1": {
                "horizon_days": h1,
                "corpus_sha256": t1.get("corpus_sha256"),
                "generated_at_utc": t1.get("generated_at_utc"),
                "rows": len(t1.get("rows") or []),
            },
        },
        "coverage": {
            "t7_by_season": _season_summary(t7),
            "t1_by_season": _season_summary(t1),
        },
        "row_comparison": {
            "shared_fixtures": len(shared),
            "changed_feature_rows": len(changed),
            "unchanged_feature_rows": len(shared) - len(changed),
            "t7_only_fixtures": only7,
            "t1_only_fixtures": only1,
        },
        "outcome_counts": dict(sorted(outcomes.items())),
        "model_predictions": "NO_MODEL_PREDICTIONS",
        "model_skill_claim": False,
        "boundaries": {
            "corpora_merged": False,
            "provider_requests": 0,
            "canonical_writes": 0,
            "model_predictions": 0,
        },
    }
    report["report_sha256"] = _sha256(report)
    return report


def write_horizon_report(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    digest = _text(report.get("report_sha256"))
    if len(digest) != 64:
        raise ValueError("report_sha256 must be a 64-character digest")
    path = output / f"horizon_sensitivity_{digest[:16]}.json"
    text = json.dumps(dict(report), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") != text:
        raise FileExistsError(f"Refusing to overwrite a different horizon report: {path}")
    path.write_text(text, encoding="utf-8")
    return path


def render_horizon_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        "# Horizon sensitivity (BT-08)",
        "",
        f"- Status: `{report['status']}`",
        f"- Competition: `{report['competition_id']}`",
        f"- T-7 corpus: `{report['horizons']['t7']['corpus_sha256']}`",
        f"- T-1 corpus: `{report['horizons']['t1']['corpus_sha256']}`",
        f"- Shared fixtures: {report['row_comparison']['shared_fixtures']}",
        f"- Changed feature rows: {report['row_comparison']['changed_feature_rows']}",
        "",
        "## Coverage",
        "",
        "| Horizon | Season | Included | Both SOS complete | Temporal complete | Statistics rows |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for label, key in (("T-7", "t7_by_season"), ("T-1", "t1_by_season")):
        for season, item in report["coverage"][key].items():
            lines.append(
                f"| {label} | {season} | {item['included_fixtures']} | "
                f"{item['both_sos_complete']} | {item['temporal_complete']} | "
                f"{item['statistics_rows']} |"
            )
    lines.extend(
        [
            "",
            "The corpora are never merged. No model prediction, accuracy, Brier score,",
            "log loss or calibration is reported.",
            "",
        ]
    )
    return "\n".join(lines)
