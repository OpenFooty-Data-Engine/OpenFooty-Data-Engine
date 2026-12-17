"""Deterministic per-run diagnostics manifest and Markdown summary."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPORT_SCHEMA_VERSION = 2
STEP_STATES = {"success", "failure", "cancelled", "skipped", "unknown"}


def _normalise_state(value: str | None) -> str:
    state = str(value or "unknown").strip().lower()
    return state if state in STEP_STATES else "unknown"


def _run_status(job_status: str, steps: list[dict[str, Any]]) -> str:
    job = _normalise_state(job_status)
    states = [step["status"] for step in steps]
    if not states:
        return "INCOMPLETE"
    if job == "cancelled" or "cancelled" in states:
        return "CANCELLED"
    if job == "failure" or "failure" in states:
        return "FAILED"
    if "unknown" in states:
        return "INCOMPLETE"
    if "skipped" in states:
        return "PARTIAL"
    return "SUCCEEDED"


def _reported_count(item: dict[str, Any], key: str) -> int | None:
    value = item.get(key)
    return None if value is None else max(0, int(value))


def _collection_steps(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Exclude reporting steps and skipped sources from collection totals."""
    return [
        step for step in steps
        if step.get("operation") == "collection"
        and str(step.get("status", "")).lower() != "skipped"
    ]


def _aggregate_count(steps: list[dict[str, Any]], key: str) -> int | None:
    values = [step[key] for step in _collection_steps(steps)]
    return sum(values) if values and all(value is not None for value in values) else None


def _aggregate_reported_count(steps: list[dict[str, Any]], key: str) -> int | None:
    values = [
        step[key] for step in _collection_steps(steps)
        if step[key] is not None
    ]
    return sum(values) if values else None


def _display_count(value: int | None) -> str:
    return str(value) if value is not None else "not reported"


def _evidence_file(path: Path, root: Path) -> dict[str, Any]:
    try:
        relative = path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        relative = path.as_posix()
    if not path.is_file():
        return {"path": relative, "available": False, "size_bytes": None, "sha256": None}
    payload = path.read_bytes()
    return {
        "path": relative,
        "available": True,
        "size_bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }


def build_run_report(
    *,
    metadata: dict[str, Any],
    source_controls: dict[str, Any],
    step_outcomes: list[dict[str, Any]],
    evidence_paths: list[str] | None = None,
    root: str | Path = ".",
) -> dict[str, Any]:
    """Build a deterministic manifest; no provider requests or data mutation occur."""
    root_path = Path(root)
    sources_config = source_controls.get("sources", {})
    sources = []
    for source_id, config in sorted(sources_config.items()):
        permissions = config.get("activity_permissions")
        readiness = config.get("model_readiness")
        if not isinstance(permissions, dict) or not isinstance(readiness, dict):
            raise ValueError(
                f"Source '{source_id}' lacks activity_permissions or model_readiness; "
                "refusing to publish an incomplete permission manifest."
            )
        enabled = bool(source_controls.get("global", {}).get("enabled", True) and config.get("enabled"))
        sources.append({
            "source_id": source_id,
            "enabled": enabled,
            "status": str(config.get("status", "UNSPECIFIED")),
            "rights_status": str(config.get("rights_status", "UNSPECIFIED")),
            "approved_use_scope": str(config.get("approved_use_scope", "")),
            "activity_permissions": {
                key: permissions.get(key) is True
                for key in (
                    "discovery", "technical_evaluation", "quarantine_retention",
                    "collection_retention", "canonical_ingestion", "analytics",
                    "training", "evaluation", "prediction", "redistribution",
                    "commercial_use",
                )
            },
            "model_readiness": {
                "training": readiness.get("training") is True,
                "prediction": readiness.get("prediction") is True,
            },
        })

    steps = []
    for item in step_outcomes:
        state = _normalise_state(item.get("status"))
        steps.append({
            "step_id": str(item.get("step_id", "unnamed")),
            "status": state.upper(),
            "source_id": item.get("source_id"),
            "operation": item.get("operation"),
            "requests_attempted": _reported_count(item, "requests_attempted"),
            "requests_succeeded": _reported_count(item, "requests_succeeded"),
            "requests_failed": _reported_count(item, "requests_failed"),
            "records_observed": _reported_count(item, "records_observed"),
            "records_held": _reported_count(item, "records_held"),
            "records_verified": _reported_count(item, "records_verified"),
            "records_stale": _reported_count(item, "records_stale"),
            "source_files_attempted": _reported_count(item, "source_files_attempted"),
            "source_files_succeeded": _reported_count(item, "source_files_succeeded"),
            "source_files_failed": _reported_count(item, "source_files_failed"),
            "fixture_records_observed": _reported_count(item, "fixture_records_observed"),
            "result_records_observed": _reported_count(item, "result_records_observed"),
            "team_records_observed": _reported_count(item, "team_records_observed"),
            "raw_bytes_observed": _reported_count(item, "raw_bytes_observed"),
        })
    steps.sort(key=lambda item: item["step_id"])

    evidence = [
        _evidence_file(root_path / path, root_path)
        for path in sorted(set(evidence_paths or []))
    ]
    status = _run_status(str(metadata.get("job_status", "unknown")), [
        {"status": step["status"].lower()} for step in steps
    ])
    return {
        "schema_version": REPORT_SCHEMA_VERSION,
        "report_id": str(metadata.get("run_id") or "local-run"),
        "generated_at_utc": str(metadata.get("generated_at_utc") or datetime.now(timezone.utc).isoformat()),
        "run": {
            "run_id": str(metadata.get("run_id") or "local"),
            "run_attempt": int(metadata.get("run_attempt", 1)),
            "workflow": str(metadata.get("workflow", "local")),
            "event": str(metadata.get("event", "local")),
            "commit_sha": str(metadata.get("commit_sha", "unknown")),
            "ref": str(metadata.get("ref", "unknown")),
            "started_at_utc": metadata.get("started_at_utc"),
            "finished_at_utc": metadata.get("finished_at_utc"),
            "job_status": str(metadata.get("job_status", "unknown")).upper(),
        },
        "status": status,
        "parser_version": str(metadata.get("parser_version", "unknown")),
        "sources": sources,
        "steps": steps,
        "evidence": evidence,
        "summary": {
            "steps_total": len(steps),
            "steps_succeeded": sum(step["status"] == "SUCCESS" for step in steps),
            "steps_skipped": sum(step["status"] == "SKIPPED" for step in steps),
            "steps_failed": sum(step["status"] == "FAILURE" for step in steps),
            "steps_cancelled": sum(step["status"] == "CANCELLED" for step in steps),
            "evidence_files_available": sum(item["available"] for item in evidence),
            "evidence_files_missing": sum(not item["available"] for item in evidence),
            "provider_requests_attempted": _aggregate_count(steps, "requests_attempted"),
            "provider_requests_succeeded": _aggregate_count(steps, "requests_succeeded"),
            "provider_requests_failed": _aggregate_count(steps, "requests_failed"),
            "records_observed": _aggregate_count(steps, "records_observed"),
            "records_held": _aggregate_count(steps, "records_held"),
            "records_verified": _aggregate_count(steps, "records_verified"),
            "records_stale": _aggregate_count(steps, "records_stale"),
            "source_files_attempted": _aggregate_reported_count(steps, "source_files_attempted"),
            "source_files_succeeded": _aggregate_reported_count(steps, "source_files_succeeded"),
            "source_files_failed": _aggregate_reported_count(steps, "source_files_failed"),
            "fixture_records_observed": _aggregate_reported_count(steps, "fixture_records_observed"),
            "result_records_observed": _aggregate_reported_count(steps, "result_records_observed"),
            "team_records_observed": _aggregate_reported_count(steps, "team_records_observed"),
            "raw_bytes_observed": _aggregate_reported_count(steps, "raw_bytes_observed"),
        },
        "limitations": [
            "A step marked skipped is not a successful empty collection.",
            "Request and record counts remain null when step-level instrumentation did not report them; missing counts are never converted to zero.",
            "OpenLigaDB request counts represent logical endpoint calls; retries internal to its HTTP fetcher are not counted separately.",
            "Project policy (ADP-08): public accessibility authorizes all intended project uses, including discovery, collection, retention, canonical ingestion, analytics, research, training, evaluation, prediction, public app use, redistribution and commercial use. Publisher terms are provenance metadata, not separate permission gates.",
            "The activity_permissions, rights_status and model_readiness fields are retained as source metadata for compatibility and audit. They are informational and do not gate authorized use; record-level quality, freshness, identity, chronology and feature-readiness checks still apply.",
            "A source switch controls new network retrieval only; it does not block offline use of retained public observations. Never bypass logins, paywalls, CAPTCHAs, anti-bot controls, IP blocks, rate limits or other technical access restrictions.",
            "Historical reports may contain superseded policy wording; use the current project policy and dated source evidence.",
        ],
    }


def render_run_markdown(report: dict[str, Any]) -> str:
    """Render a stable human-readable summary from the machine-readable manifest."""
    run = report["run"]
    summary = report["summary"]
    lines = [
        f"# OpenFooty collection run {run['run_id']}",
        "",
        f"- **Status:** {report['status']}",
        f"- **Workflow:** {run['workflow']}",
        f"- **Trigger:** {run['event']}",
        f"- **Commit:** {run['commit_sha']}",
        f"- **Ref:** {run['ref']}",
        f"- **Generated:** {report['generated_at_utc']}",
        "",
        "## Step outcomes",
        "",
        "| Step | Status | Source | Operation |",
        "|---|---|---|---|",
    ]
    for step in report["steps"]:
        lines.append(
            f"| {step['step_id']} | {step['status']} | "
            f"{step['source_id'] or '—'} | {step['operation'] or '—'} |"
        )
    lines.extend([
        "",
        "## Totals",
        "",
        f"- Steps: {summary['steps_succeeded']} succeeded, "
        f"{summary['steps_skipped']} skipped, {summary['steps_failed']} failed, "
        f"{summary['steps_cancelled']} cancelled (of {summary['steps_total']})",
        f"- Provider requests: {_display_count(summary['provider_requests_attempted'])} attempted, "
        f"{_display_count(summary['provider_requests_succeeded'])} succeeded, "
        f"{_display_count(summary['provider_requests_failed'])} failed",
        f"- Records: {_display_count(summary['records_observed'])} observed, "
        f"{_display_count(summary['records_held'])} held, "
        f"{_display_count(summary['records_verified'])} verified, "
        f"{_display_count(summary['records_stale'])} stale",
        f"- Source files: {_display_count(summary['source_files_succeeded'])} read successfully, "
        f"{_display_count(summary['source_files_failed'])} failed of "
        f"{_display_count(summary['source_files_attempted'])} attempted",
        f"- Observed records: {_display_count(summary['fixture_records_observed'])} fixtures, "
        f"{_display_count(summary['result_records_observed'])} results, "
        f"{_display_count(summary['team_records_observed'])} teams; "
        f"raw bytes: {_display_count(summary['raw_bytes_observed'])}",
        f"- Evidence files: {summary['evidence_files_available']} available, "
        f"{summary['evidence_files_missing']} missing",
        "",
        "## Source operational metadata (informational)",
        "",
        "Retrieval switches and lifecycle labels describe collection operations. Legacy activity-permission flags do not restrict private internal use under the project policy.",
        "",
        "| Source | Retrieval enabled | Lifecycle status | Training readiness | Prediction readiness | Rights/provenance metadata |",
        "|---|---:|---|---:|---:|---|",
    ])
    for source in report["sources"]:
        readiness = source["model_readiness"]
        lines.append(
            f"| {source['source_id']} | {'yes' if source['enabled'] else 'no'} | "
            f"{source['status']} | {'yes' if readiness['training'] else 'no'} | "
            f"{'yes' if readiness['prediction'] else 'no'} | {source['rights_status']} |"
        )
    lines.extend(["", "## Evidence files", ""])
    if report["evidence"]:
        for item in report["evidence"]:
            digest = item["sha256"] or "not available"
            lines.append(
                f"- `{item['path']}` — "
                f"{'available' if item['available'] else 'missing'}; "
                f"SHA-256: `{digest}`"
            )
    else:
        lines.append("- No evidence paths were supplied.")
    lines.extend(["", "## Limitations", ""])
    lines.extend(f"- {item}" for item in report["limitations"])
    return "\n".join(lines) + "\n"


def write_run_report(
    report: dict[str, Any],
    output_dir: str | Path,
) -> tuple[Path, Path]:
    """Write JSON and its deterministic Markdown companion."""
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    stem = report["report_id"]
    json_path = directory / f"run_{stem}.json"
    markdown_path = directory / f"run_{stem}.md"
    json_path.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    markdown_path.write_text(render_run_markdown(report), encoding="utf-8")
    return json_path, markdown_path
