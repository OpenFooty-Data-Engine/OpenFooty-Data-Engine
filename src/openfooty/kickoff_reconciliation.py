"""Reconcile kickoff backfill outcomes with prediction-readiness blockers.

The backfill report and the readiness report count different things. A fixture
skipped by backfill can still be blocked primarily by its past date, so the
number of skipped fixtures does not have to equal the number of fixtures whose
primary blocker is a missing kickoff clock. This module makes that difference
explicit instead of leaving two dashboards with unexplained counts.
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

SCHEMA_VERSION = "kickoff-readiness-reconciliation-v1"
MISSING_KICKOFF_CLOCK = "MISSING_KICKOFF_CLOCK"


def _fixture_id(row: Mapping[str, Any]) -> str:
    return str(row.get("fixture_id") or "").strip()


def _ids(rows: object) -> set[str]:
    if not isinstance(rows, list):
        return set()
    return {_fixture_id(row) for row in rows if isinstance(row, Mapping) and _fixture_id(row)}


def reconcile_kickoff_reports(
    backfill: Mapping[str, Any],
    readiness: Mapping[str, Any],
    *,
    generated_at_utc: str | None = None,
) -> dict[str, Any]:
    summary = backfill.get("summary") if isinstance(backfill.get("summary"), Mapping) else {}
    missing_local = int(summary.get("missing_local") or 0)
    filled = int(summary.get("filled") or 0)
    skipped = int(summary.get("skipped") or 0)

    skipped_rows = [
        row for row in backfill.get("skipped", []) if isinstance(row, Mapping)
    ]
    skipped_ids = _ids(skipped_rows)
    filled_ids = _ids(backfill.get("filled"))
    readiness_rows = [
        row for row in readiness.get("fixtures", []) if isinstance(row, Mapping)
    ]
    readiness_by_id = {
        fixture_id: row
        for row in readiness_rows
        if (fixture_id := _fixture_id(row))
    }
    missing_clock_ids = {
        fixture_id
        for fixture_id, row in readiness_by_id.items()
        if str(row.get("primary_blocker") or "") == MISSING_KICKOFF_CLOCK
    }

    skipped_missing_clock = skipped_ids & missing_clock_ids
    skipped_other_primary = skipped_ids - missing_clock_ids
    skipped_not_assessed = skipped_ids - set(readiness_by_id)
    missing_clock_not_skipped = missing_clock_ids - skipped_ids
    overlap = filled_ids & skipped_ids
    accounted = filled + skipped
    unaccounted = missing_local - accounted

    other_primary_blockers = Counter(
        str(readiness_by_id[fixture_id].get("primary_blocker") or "UNKNOWN")
        for fixture_id in skipped_other_primary
        if fixture_id in readiness_by_id
    )
    skip_reasons = Counter(
        str(row.get("reason") or "UNKNOWN") for row in skipped_rows
    )

    arithmetic_reconciled = unaccounted == 0 and not overlap
    readiness_reconciled = not skipped_not_assessed and not missing_clock_not_skipped
    status = "RECONCILED" if arithmetic_reconciled and readiness_reconciled else "UNEXPLAINED"

    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at_utc": (
            generated_at_utc
            or datetime.now(timezone.utc).isoformat(timespec="seconds")
        ).replace("+00:00", "Z"),
        "status": status,
        "counts": {
            "missing_local": missing_local,
            "filled": filled,
            "skipped": skipped,
            "accounted": accounted,
            "unaccounted": unaccounted,
            "filled_and_skipped_overlap": len(overlap),
            "readiness_fixtures": len(readiness_rows),
            "readiness_missing_clock_primary": len(missing_clock_ids),
            "skipped_with_missing_clock_primary": len(skipped_missing_clock),
            "skipped_with_other_primary": len(skipped_other_primary),
            "skipped_not_assessed": len(skipped_not_assessed),
            "missing_clock_not_skipped": len(missing_clock_not_skipped),
        },
        "by_skip_reason": dict(sorted(skip_reasons.items())),
        "by_other_primary_blocker": dict(sorted(other_primary_blockers.items())),
        "fixture_ids": {
            "skipped_with_other_primary": sorted(skipped_other_primary),
            "skipped_not_assessed": sorted(skipped_not_assessed),
            "missing_clock_not_skipped": sorted(missing_clock_not_skipped),
            "filled_and_skipped_overlap": sorted(overlap),
        },
    }


def reconcile_kickoff_files(
    backfill_path: str | Path,
    readiness_path: str | Path,
    *,
    generated_at_utc: str | None = None,
) -> dict[str, Any]:
    backfill_file = Path(backfill_path)
    readiness_file = Path(readiness_path)
    missing = [
        str(path)
        for path in (backfill_file, readiness_file)
        if not path.is_file()
    ]
    if missing:
        return {
            "schema_version": SCHEMA_VERSION,
            "generated_at_utc": (
                generated_at_utc
                or datetime.now(timezone.utc).isoformat(timespec="seconds")
            ).replace("+00:00", "Z"),
            "status": "INPUT_MISSING",
            "missing_inputs": missing,
            "counts": {},
            "by_skip_reason": {},
            "by_other_primary_blocker": {},
            "fixture_ids": {},
        }
    return reconcile_kickoff_reports(
        json.loads(backfill_file.read_text(encoding="utf-8")),
        json.loads(readiness_file.read_text(encoding="utf-8")),
        generated_at_utc=generated_at_utc,
    )


def write_kickoff_reconciliation(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "kickoff_reconciliation.json"
    path.write_text(
        json.dumps(dict(report), indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return path
