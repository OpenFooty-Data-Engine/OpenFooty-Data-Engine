"""Fail closed when an approved source has no canonical rows."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any, Mapping

from .data_pipeline_consistency import canonical_counts

GATE_VERSION = "canonical-source-gate-v1"


def _approved(control: Mapping[str, Any]) -> bool:
    return bool(control.get("enabled")) and control.get("status") == "DOWNSTREAM_USE_APPROVED"


def find_ingestion_reports(data_dir: Path) -> dict[str, dict[str, Any]]:
    """Return the newest non-dry-run ingestion report per source."""
    reports: dict[str, dict[str, Any]] = {}
    paths = sorted(
        path
        for pattern in ("*_statistics_ingestion_*.json", "*_fixture_ingestion_*.json")
        for path in data_dir.glob(pattern)
    )
    for path in paths:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        source_id = str(payload.get("source_id") or "").strip()
        if not source_id or payload.get("dry_run"):
            continue
        reports[source_id] = payload
    return reports


def evaluate_gate(
    *,
    controls: Mapping[str, Any],
    counts: Mapping[str, Counter[str]],
    reports: Mapping[str, Mapping[str, Any]],
    required_sources: tuple[str, ...] = (),
) -> dict[str, Any]:
    rows_by_source = {
        source_id: sum(counter.get(source_id, 0) for counter in counts.values())
        for source_id in set(controls) | set(reports) | set(required_sources)
    }
    failures: list[dict[str, str]] = []
    checked: list[str] = []

    for source_id, report in reports.items():
        control = controls.get(source_id)
        if not isinstance(control, dict) or not _approved(control):
            continue
        checked.append(source_id)
        if rows_by_source.get(source_id, 0) == 0:
            failures.append({
                "source_id": source_id,
                "reason": "SUCCESSFUL_INGESTION_WITH_ZERO_CANONICAL_ROWS",
                "rows_written": str(report.get("rows_written")),
            })

    for source_id in required_sources:
        control = controls.get(source_id)
        if not isinstance(control, dict) or not _approved(control):
            continue
        if source_id not in checked:
            checked.append(source_id)
        if rows_by_source.get(source_id, 0) == 0:
            failures.append({
                "source_id": source_id,
                "reason": "REQUIRED_APPROVED_SOURCE_WITH_ZERO_CANONICAL_ROWS",
                "rows_written": str((reports.get(source_id) or {}).get("rows_written", "")),
            })

    return {
        "gate_version": GATE_VERSION,
        "checked_sources": sorted(set(checked)),
        "canonical_rows": {source: rows_by_source.get(source, 0) for source in sorted(checked)},
        "failures": failures,
        "status": "PASS" if not failures else "FAIL",
    }
