"""Before/after completeness report for the completion overlay.

The report measures what the AI proposed and what deterministic validation
accepted. It never claims that a candidate was promoted or that canonical data
changed.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from .completion_queue import canonical_sha256

REPORT_VERSION = "completion-report-v1"


def _clean(value: object) -> str:
    return str(value or "").strip()


def _group_key(item: Mapping[str, Any]) -> tuple[str, str, str, str]:
    provider = _clean(item.get("source_id")) or "canonical"
    return (
        _clean(item.get("competition_id")) or "unknown",
        _clean(item.get("dataset")) or "unknown",
        _clean(item.get("field_name")) or "unknown",
        provider,
    )


def build_completion_report(
    queue: Mapping[str, Any],
    candidates: Iterable[Mapping[str, Any]],
    *,
    generated_at_utc: str | None = None,
    investigated_items: int | None = None,
) -> dict[str, Any]:
    """Group the queue and candidate verdicts by competition, field and provider."""
    queue_items = [
        item for item in (queue.get("items", []) or []) if isinstance(item, Mapping)
    ]
    before: Counter[tuple[str, str, str, str]] = Counter()
    queue_index: dict[tuple[str, str, str], Mapping[str, Any]] = {}
    for item in queue_items:
        before[_group_key(item)] += 1
        identity = (
            _clean(item.get("dataset")),
            _clean(item.get("entity_key")),
            _clean(item.get("field_name")),
        )
        queue_index.setdefault(identity, item)

    proposed: Counter[tuple[str, str, str, str]] = Counter()
    outcomes: dict[tuple[str, str, str, str], Counter[str]] = defaultdict(Counter)
    abstain_reasons: dict[tuple[str, str, str, str], Counter[str]] = defaultdict(Counter)
    reject_reasons: dict[tuple[str, str, str, str], Counter[str]] = defaultdict(Counter)
    for candidate in candidates:
        if not isinstance(candidate, Mapping):
            continue
        # Candidate rows intentionally omit competition/source provenance. Join
        # them back to the queue item that authorised the investigation.
        identity = (
            _clean(candidate.get("dataset")),
            _clean(candidate.get("entity_key")),
            _clean(candidate.get("field_name")),
        )
        key = _group_key(queue_index.get(identity, candidate))
        proposed[key] += 1
        outcome = _clean(candidate.get("validator_outcome")) or "UNKNOWN"
        outcomes[key][outcome] += 1
        reason = _clean(candidate.get("validator_reason"))
        if outcome == "ABSTAIN" and reason:
            abstain_reasons[key][reason] += 1
        elif outcome == "REJECT" and reason:
            reject_reasons[key][reason] += 1

    rows = []
    for key in sorted(set(before) | set(proposed)):
        competition_id, dataset, field_name, provider = key
        counts = outcomes.get(key, Counter())
        queued = before.get(key, 0)
        accepted = counts.get("ACCEPT", 0)
        rows.append({
            "competition_id": competition_id,
            "dataset": dataset,
            "field_name": field_name,
            "provider": provider,
            "queued_incomplete": queued,
            "proposed": proposed.get(key, 0),
            "accepted": accepted,
            "rejected": counts.get("REJECT", 0),
            "abstained": counts.get("ABSTAIN", 0),
            "abstain_reasons": dict(sorted(abstain_reasons.get(key, Counter()).items())),
            "reject_reasons": dict(sorted(reject_reasons.get(key, Counter()).items())),
            "accepted_share_of_queued": (
                round(accepted / queued, 4) if queued else 0.0
            ),
            "verified_completeness_after_if_promoted": accepted,
        })

    totals = {
        "queued_incomplete": sum(row["queued_incomplete"] for row in rows),
        "proposed": sum(row["proposed"] for row in rows),
        "accepted": sum(row["accepted"] for row in rows),
        "rejected": sum(row["rejected"] for row in rows),
        "abstained": sum(row["abstained"] for row in rows),
    }
    total_abstain_reasons: Counter[str] = Counter()
    total_reject_reasons: Counter[str] = Counter()
    for row in rows:
        total_abstain_reasons.update(row["abstain_reasons"])
        total_reject_reasons.update(row["reject_reasons"])
    totals["abstain_reasons"] = dict(sorted(total_abstain_reasons.items()))
    totals["reject_reasons"] = dict(sorted(total_reject_reasons.items()))
    queue_summary = queue.get("summary") if isinstance(queue.get("summary"), Mapping) else {}
    total_queued = int(queue_summary.get("total_items") or len(queue_items))
    investigated = (
        len(queue_items) if investigated_items is None else int(investigated_items)
    )
    investigated = max(0, min(investigated, total_queued))
    coverage = {
        "queue_items_total": total_queued,
        "investigated_items": investigated,
        "deferred_items": max(total_queued - investigated, 0),
        "investigated_share": round(investigated / total_queued, 4) if total_queued else 0.0,
    }
    generated = (generated_at_utc or datetime.now(timezone.utc).isoformat()).replace("+00:00", "Z")
    payload = {
        "report_version": REPORT_VERSION,
        "generated_at_utc": generated,
        "current_season": queue.get("current_season"),
        "queue_sha256": queue.get("queue_sha256"),
        "summary": {
            **totals,
            "important_limit": (
                "verified_completeness_after_if_promoted counts accepted candidates "
                "only. No candidate is promoted by this report; canonical fixtures "
                "and results are unchanged."
            ),
        },
        "coverage": coverage,
        "queue_summary": dict(queue_summary),
        "groups": rows,
    }
    payload["report_sha256"] = canonical_sha256({
        "report_version": REPORT_VERSION,
        "current_season": payload["current_season"],
        "queue_sha256": payload["queue_sha256"],
        "coverage": coverage,
        "queue_summary": dict(queue_summary),
        "groups": rows,
    })
    return payload


def render_completion_report_markdown(report: Mapping[str, Any]) -> str:
    """Render a compact operator summary; it never claims a promotion."""
    summary = report.get("summary", {})
    coverage = report.get("coverage", {})
    lines = [
        "# AI data completion report",
        "",
        f"- Queue: `{report.get('queue_sha256', '')}`",
        f"- Season: `{report.get('current_season', '')}`",
        f"- Queue items total: {coverage.get('queue_items_total', 0)}",
        f"- Investigated this run: {coverage.get('investigated_items', 0)}",
        f"- Deferred to later runs: {coverage.get('deferred_items', 0)}",
        f"- Queued incomplete: {summary.get('queued_incomplete', 0)}",
        f"- Proposed: {summary.get('proposed', 0)}",
        f"- Accepted: {summary.get('accepted', 0)}",
        f"- Rejected: {summary.get('rejected', 0)}",
        f"- Abstained: {summary.get('abstained', 0)}",
        "",
    ]
    for label, key in (("Abstain", "abstain_reasons"), ("Reject", "reject_reasons")):
        reasons = summary.get(key) or {}
        if reasons:
            lines.append(f"{label} reasons: " + ", ".join(
                f"`{reason}` {count}" for reason, count in reasons.items()
            ))
    lines.extend([
        "",
        "| Competition | Dataset | Field | Provider | Queued | Proposed | Accepted | Rejected | Abstained |",
        "|---|---|---|---|---:|---:|---:|---:|---:|",
    ])
    for row in report.get("groups", []):
        lines.append(
            "| {competition_id} | {dataset} | {field_name} | {provider} | "
            "{queued_incomplete} | {proposed} | {accepted} | {rejected} | {abstained} |".format(**row)
        )
    lines.extend(["", f"> {summary.get('important_limit', '')}", ""])
    return "\n".join(lines)


def write_completion_report_markdown(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    """Write the Markdown summary next to the content-addressed JSON report."""
    digest = str(report.get("report_sha256") or "")
    if len(digest) != 64:
        raise ValueError("Completion report is missing its SHA-256 digest")
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"completion_report_{digest[:16]}.md"
    payload = render_completion_report_markdown(report)
    if path.exists() and path.read_text(encoding="utf-8") != payload:
        raise FileExistsError(f"Refusing to overwrite a different completion report: {path}")
    path.write_text(payload, encoding="utf-8")
    return path


def write_completion_report(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    """Write a content-addressed report; never overwrite different content."""
    digest = str(report.get("report_sha256") or "")
    if len(digest) != 64:
        raise ValueError("Completion report is missing its SHA-256 digest")
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"completion_report_{digest[:16]}.json"
    payload = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists():
        existing = json.loads(path.read_text(encoding="utf-8"))
        if existing.get("report_sha256") != digest:
            raise FileExistsError(f"Refusing to overwrite a different completion report: {path}")
        return path
    path.write_text(payload, encoding="utf-8")
    return path
