"""Synchronise published GitHub Actions run reports to PostgreSQL metadata."""

from __future__ import annotations

import argparse
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from . import metadata_db


def _timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"Run-report timestamp must include a timezone: {value!r}")
    return parsed


def sync_run_report(report: dict[str, Any], *, storage_uri: str | None = None) -> dict[str, str]:
    """Persist a collection-run summary and its report without copying CSV data."""
    run = report.get("run")
    summary = report.get("summary")
    if not isinstance(run, dict) or not isinstance(summary, dict):
        raise ValueError("Run report must contain run and summary objects.")

    source_run_id = str(run.get("run_id", "")).strip()
    if not source_run_id:
        raise ValueError("Run report is missing run.run_id.")
    attempt = int(run.get("run_attempt", 1))
    run_uuid = str(
        uuid.uuid5(uuid.NAMESPACE_URL, f"openfooty:github-actions:{source_run_id}:{attempt}")
    )

    status_map = {
        "SUCCEEDED": "succeeded",
        "PARTIAL": "partial",
        "FAILED": "failed",
        "CANCELLED": "failed",
        "INCOMPLETE": "partial",
    }
    status = status_map.get(str(report.get("status", "INCOMPLETE")).upper())
    if status is None:
        raise ValueError(f"Unsupported run report status: {report.get('status')!r}")

    generated_at = report.get("generated_at_utc")
    reported_started_at = run.get("started_at_utc")
    reported_finished_at = run.get("finished_at_utc") or generated_at
    started_at = reported_started_at or reported_finished_at or generated_at
    finished_at = reported_finished_at
    timestamp_quality = "reported"
    if not reported_started_at and reported_finished_at:
        # Some collectors omit started_at_utc. Use the known finish boundary for
        # both database endpoints rather than inventing an earlier start or
        # falling back to generated_at (which can be a few microseconds later).
        started_at = reported_finished_at
        timestamp_quality = "start_missing_started_at_uses_finish_boundary"
    elif started_at and finished_at and _timestamp(finished_at) < _timestamp(started_at):
        # Keep the raw values in metrics/report payload, but do not insert an
        # invalid interval into the database. A missing finish is safer than
        # silently reversing the reported start and finish semantics.
        finished_at = None
        timestamp_quality = "reported_finish_precedes_start_finish_not_persisted"

    sources = {
        str(item.get("source_id")): {
            "enabled": bool(item.get("enabled")),
            "status": str(item.get("status", "UNSPECIFIED")),
            "rights_status": str(item.get("rights_status", "UNSPECIFIED")),
            "approved_use_scope": str(item.get("approved_use_scope", "")),
            "activity_permissions": dict(item.get("activity_permissions", {})),
            "model_readiness": dict(item.get("model_readiness", {})),
        }
        for item in report.get("sources", [])
        if isinstance(item, dict) and item.get("source_id")
    }
    metrics = {
        **summary,
        "github_run_id": source_run_id,
        "github_run_attempt": attempt,
        "workflow": run.get("workflow"),
        "event": run.get("event"),
        "commit_sha": run.get("commit_sha"),
        "ref": run.get("ref"),
        "reported_started_at_utc": reported_started_at,
        "reported_finished_at_utc": reported_finished_at,
        "timestamp_quality": timestamp_quality,
    }

    metadata_db.record_collection_run(
        run_id=run_uuid,
        status=status,
        started_at=started_at,
        finished_at=finished_at,
        sources=sources,
        metrics=metrics,
        error_summary=None if status == "succeeded" else f"Collection report status: {report.get('status')}",
    )
    report_id = metadata_db.record_diagnostic_report(
        report_type="collection_run",
        payload=report,
        run_id=run_uuid,
        storage_uri=storage_uri,
    )
    return {"run_id": run_uuid, "report_id": report_id}


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync one published OpenFooty run report to PostgreSQL.")
    parser.add_argument("--report", required=True, help="Path to the published JSON run report.")
    parser.add_argument("--storage-uri", help="Optional durable URI for the source report.")
    args = parser.parse_args()
    report = json.loads(Path(args.report).read_text(encoding="utf-8"))
    stored = sync_run_report(report, storage_uri=args.storage_uri)
    print(
        "Operational metadata stored: "
        f"run_id={stored['run_id']} report_id={stored['report_id']}"
    )


if __name__ == "__main__":
    main()
