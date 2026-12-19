"""Reconcile source permission, advertised capability and canonical output.

The capability matrix and source controls describe intent. The canonical CSVs
describe what the pipeline actually produced. This audit compares the three and
reports disagreements instead of choosing one silently.
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any, Mapping

REPORT_VERSION = "data-pipeline-consistency-v1"
DATASETS = (
    "fixtures",
    "results",
    "match_statistics",
    "source_observations",
    "teams",
    "standings",
    "lineups",
    "player_availability",
    "team_availability",
)
REPORT_SOURCES = (
    "espn",
    "pitchapi",
    "cornerflick",
    "openfootball",
    "football-data-org",
    "statsbomb",
    "thesportsdb",
    "highlightly",
    "api-ninjas",
    "goal-api",
    "football-charts-free-api",
    "sportsapipro",
    "fpl",
    "football-data-co-uk",
    "premier-league-pulselive",
)
CANONICAL_DATASET_FILES = {
    "player_availability": "availability.csv",
    "team_availability": "team_availability.csv",
}
CANONICAL_SOURCE_ALIASES = {
    "openfootball": ("openfootball_football_json",),
}
VERDICTS = (
    "CONSISTENT",
    "CONSISTENT_BLOCKED",
    "MATRIX_STALE_CANONICAL_FLAG",
    "MATRIX_CONTROL_DISAGREEMENT",
    "APPROVED_NO_CANONICAL_ROWS",
    "CANONICAL_ROWS_WITHOUT_CONTROL_APPROVAL",
    "SOURCE_NOT_IN_MATRIX",
)


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def canonical_counts(data_dir: Path) -> dict[str, Counter[str]]:
    """Return canonical row counts keyed by dataset and source ID."""
    counts: dict[str, Counter[str]] = {}
    for dataset in DATASETS:
        path = data_dir / CANONICAL_DATASET_FILES.get(dataset, f"{dataset}.csv")
        counter: Counter[str] = Counter()
        if path.exists():
            with path.open(newline="", encoding="utf-8") as handle:
                for row in csv.DictReader(handle):
                    counter[str(row.get("source_id") or "").strip()] += 1
        counts[dataset] = counter
    return counts


def _matrix_sources(matrix: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    return {
        str(row.get("source_id") or ""): row
        for row in matrix.get("sources", [])
        if row.get("source_id")
    }


def _canonical_rows_for(
    source_id: str, counts: Mapping[str, Counter[str]]
) -> dict[str, int]:
    names = (source_id, *CANONICAL_SOURCE_ALIASES.get(source_id, ()))
    rows = {
        dataset: sum(counter.get(name, 0) for name in names)
        for dataset, counter in counts.items()
    }
    return {dataset: value for dataset, value in rows.items() if value}


def evaluate_source(
    source_id: str,
    *,
    control: Mapping[str, Any] | None,
    matrix: Mapping[str, Any] | None,
    canonical: Mapping[str, int],
) -> dict[str, Any]:
    """Classify one source without repairing or promoting anything."""
    control = control or {}
    matrix_present = matrix is not None
    matrix = matrix or {}
    status = str(control.get("status") or "").strip()
    enabled = bool(control.get("enabled"))
    matrix_control = matrix.get("control") or {}
    matrix_status = str(matrix_control.get("status") or "").strip()
    implementation = matrix.get("implementation") or {}
    matrix_canonical = bool(implementation.get("canonical_ingestion"))
    total_rows = sum(canonical.values())
    approved = status == "DOWNSTREAM_USE_APPROVED" and enabled

    if not matrix_present:
        verdict = "SOURCE_NOT_IN_MATRIX"
    elif approved and total_rows and not matrix_canonical:
        verdict = "MATRIX_STALE_CANONICAL_FLAG"
    elif approved and not total_rows:
        verdict = "APPROVED_NO_CANONICAL_ROWS"
    elif approved and matrix_canonical and total_rows:
        verdict = "CONSISTENT"
    elif not approved and total_rows:
        verdict = "CANONICAL_ROWS_WITHOUT_CONTROL_APPROVAL"
    elif not approved and matrix_canonical:
        verdict = "MATRIX_CONTROL_DISAGREEMENT"
    elif not approved and not total_rows:
        verdict = "CONSISTENT_BLOCKED"
    else:
        verdict = "CONSISTENT"

    return {
        "source_id": source_id,
        "control_enabled": enabled,
        "control_status": status or "UNREGISTERED",
        "matrix_status": matrix_status or "NOT_IN_MATRIX",
        "matrix_canonical_ingestion": matrix_canonical,
        "canonical_rows": dict(sorted(canonical.items())),
        "canonical_row_count": total_rows,
        "verdict": verdict,
    }


def build_report(
    *,
    source_controls_path: Path,
    capability_matrix_path: Path,
    data_dir: Path,
    generated_at_utc: str,
    source_ids: tuple[str, ...] = REPORT_SOURCES,
) -> dict[str, Any]:
    controls = _read_json(source_controls_path).get("sources", {})
    matrix = _matrix_sources(_read_json(capability_matrix_path))
    counts = canonical_counts(data_dir)
    rows = []
    for source_id in source_ids:
        rows.append(
            evaluate_source(
                source_id,
                control=controls.get(source_id),
                matrix=matrix.get(source_id),
                canonical=_canonical_rows_for(source_id, counts),
            )
        )
    verdict_counts = Counter(row["verdict"] for row in rows)
    return {
        "report_version": REPORT_VERSION,
        "generated_at_utc": generated_at_utc,
        "source_controls": str(source_controls_path),
        "capability_matrix": str(capability_matrix_path),
        "data_dir": str(data_dir),
        "summary": {
            "sources": len(rows),
            "verdict_counts": dict(sorted(verdict_counts.items())),
            "canonical_statistics_rows": sum(
                row["canonical_rows"].get("match_statistics", 0) for row in rows
            ),
        },
        "sources": rows,
    }


def render_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        "# Data pipeline consistency audit",
        "",
        f"Generated: `{report['generated_at_utc']}`",
        "",
        "This report compares source permission, advertised capability and actual canonical rows.",
        "It does not promote, repair or delete any record.",
        "",
        "| Source | Control | Matrix canonical | Canonical rows | Verdict |",
        "|---|---|---:|---:|---|",
    ]
    for row in report["sources"]:
        rows = ", ".join(
            f"{dataset}={count}" for dataset, count in row["canonical_rows"].items()
        ) or "none"
        lines.append(
            f"| {row['source_id']} | {row['control_status']} | "
            f"{row['matrix_canonical_ingestion']} | {rows} | `{row['verdict']}` |"
        )
    lines += ["", "## Findings", ""]
    for row in report["sources"]:
        if row["verdict"] != "CONSISTENT" and row["verdict"] != "CONSISTENT_BLOCKED":
            lines.append(f"- `{row['source_id']}`: `{row['verdict']}`")
    lines += [
        "",
        "## Rule",
        "",
        "A source is only consistent when its control status, capability-matrix",
        "canonical flag and canonical rows agree. Any disagreement is a finding,",
        "not an instruction to promote or backfill data.",
    ]
    return "\n".join(lines) + "\n"
