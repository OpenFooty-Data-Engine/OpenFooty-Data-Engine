"""Audit field-level provenance for canonical fixture values.

The audit is read-only. It reports every canonical field that cannot be traced
to one current, hash-matching provenance record, plus provenance rows that no
longer point at a canonical fixture or value. It never repairs data.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from .csv_store import CsvStore
from .field_provenance import PROVISIONAL, VERIFIED, field_value_hash

AUDIT_VERSION = "field-lineage-audit-v1"

AUDITED_FIXTURE_FIELDS = (
    "kickoff_date",
    "kickoff_time_local",
    "kickoff_timezone",
    "status",
    "venue",
    "round",
)

CURRENT_STATUSES = frozenset({VERIFIED, PROVISIONAL})


def _clean(value: Any) -> str:
    return str(value or "").strip()


def _https(value: Any) -> bool:
    text = _clean(value)
    return text.startswith("https://") and len(text) > len("https://")


def _now(value: str | None) -> str:
    if value:
        return value
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def audit_field_lineage(
    store: CsvStore,
    *,
    audited_fields: Iterable[str] = AUDITED_FIXTURE_FIELDS,
    generated_at_utc: str | None = None,
) -> dict[str, Any]:
    """Return a deterministic report of missing, stale and orphaned lineage."""
    fields = tuple(audited_fields)
    fixtures = store.read("fixtures")
    provenance = store.read("fixture_field_provenance")
    fixtures_by_id = {
        _clean(row.get("fixture_id")): row
        for row in fixtures
        if _clean(row.get("fixture_id"))
    }

    current: dict[tuple[str, str], list[Mapping[str, str]]] = defaultdict(list)
    for row in provenance:
        if _clean(row.get("provenance_status")) not in CURRENT_STATUSES:
            continue
        if _clean(row.get("valid_to_utc")):
            continue
        current[(_clean(row.get("fixture_id")), _clean(row.get("field_name")))].append(row)

    findings: list[dict[str, str]] = []
    coverage: dict[str, dict[str, int]] = {
        field: {
            "present": 0,
            "traced": 0,
            "legacy": 0,
            "missing": 0,
            "stale": 0,
            "duplicate": 0,
        }
        for field in fields
    }
    fully_traced = 0
    fully_verified = 0
    for fixture in fixtures:
        fixture_id = _clean(fixture.get("fixture_id"))
        if not fixture_id:
            continue
        fixture_complete = True
        fixture_verified = True
        for field in fields:
            value = _clean(fixture.get(field))
            if not value:
                continue
            coverage[field]["present"] += 1
            rows = current.get((fixture_id, field), [])
            if not rows:
                coverage[field]["missing"] += 1
                fixture_complete = False
                findings.append(
                    {
                        "fixture_id": fixture_id,
                        "field_name": field,
                        "reason": "MISSING_FIELD_PROVENANCE",
                    }
                )
                continue
            if len(rows) > 1:
                coverage[field]["duplicate"] += 1
                fixture_complete = False
                findings.append(
                    {
                        "fixture_id": fixture_id,
                        "field_name": field,
                        "reason": "DUPLICATE_ACTIVE_PROVENANCE",
                    }
                )
                continue
            row = rows[0]
            if _clean(row.get("field_value_hash")) != field_value_hash(value):
                coverage[field]["stale"] += 1
                fixture_complete = False
                findings.append(
                    {
                        "fixture_id": fixture_id,
                        "field_name": field,
                        "reason": "STALE_FIELD_PROVENANCE",
                    }
                )
                continue
            if not _https(row.get("source_url")):
                fixture_complete = False
                findings.append(
                    {
                        "fixture_id": fixture_id,
                        "field_name": field,
                        "reason": "INVALID_SOURCE_URL",
                    }
                )
                continue
            if not _clean(row.get("source_id")):
                fixture_complete = False
                findings.append(
                    {
                        "fixture_id": fixture_id,
                        "field_name": field,
                        "reason": "MISSING_SOURCE_ID",
                    }
                )
                continue
            if not _clean(row.get("source_record_id")) and _clean(
                row.get("authority_class")
            ) != "LEGACY":
                fixture_complete = False
                findings.append(
                    {
                        "fixture_id": fixture_id,
                        "field_name": field,
                        "reason": "MISSING_SOURCE_RECORD_ID",
                    }
                )
                continue
            if not _clean(row.get("evidence_observation_id")) and _clean(
                row.get("authority_class")
            ) != "LEGACY":
                fixture_complete = False
                findings.append(
                    {
                        "fixture_id": fixture_id,
                        "field_name": field,
                        "reason": "MISSING_EVIDENCE_OBSERVATION_ID",
                    }
                )
                continue
            coverage[field]["traced"] += 1
            if _clean(row.get("authority_class")) == "LEGACY":
                coverage[field]["legacy"] += 1
                fixture_verified = False
        if fixture_complete:
            fully_traced += 1
            if fixture_verified:
                fully_verified += 1

    for (fixture_id, field_name), rows in current.items():
        fixture = fixtures_by_id.get(fixture_id)
        if fixture is None:
            findings.append(
                {
                    "fixture_id": fixture_id,
                    "field_name": field_name,
                    "reason": "ORPHAN_PROVENANCE_FIXTURE",
                }
            )
            continue
        if field_name not in fields:
            continue
        if not _clean(fixture.get(field_name)):
            findings.append(
                {
                    "fixture_id": fixture_id,
                    "field_name": field_name,
                    "reason": "ORPHAN_PROVENANCE_FIELD",
                }
            )

    reason_counts = Counter(item["reason"] for item in findings)
    authority_counts = Counter(
        _clean(row.get("authority_class")) or "UNKNOWN"
        for rows in current.values()
        for row in rows
    )
    return {
        "schema_version": AUDIT_VERSION,
        "generated_at_utc": _now(generated_at_utc),
        "summary": {
            "fixtures": len(fixtures),
            "fixtures_fully_traced": fully_traced,
            "fixtures_fully_verified": fully_verified,
            "provenance_rows": len(provenance),
            "current_provenance_rows": sum(len(rows) for rows in current.values()),
            "legacy_fields": sum(counts["legacy"] for counts in coverage.values()),
            "findings": len(findings),
            "by_reason": dict(sorted(reason_counts.items())),
            "by_authority": dict(sorted(authority_counts.items())),
            "coverage": coverage,
        },
        "findings": findings,
    }


def write_lineage_report(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "field_lineage_audit.json"
    path.write_text(
        json.dumps(dict(report), indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (directory / "field_lineage_audit.md").write_text(
        render_lineage_report(report), encoding="utf-8"
    )
    return path


def render_lineage_report(report: Mapping[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Field lineage audit",
        "",
        f"- Fixtures: {summary['fixtures']}",
        f"- Fully traced fixtures: {summary['fixtures_fully_traced']}",
        f"- Fully verified fixtures: {summary.get('fixtures_fully_verified', 0)}",
        f"- Legacy-only fields: {summary.get('legacy_fields', 0)}",
        f"- Findings: {summary['findings']}",
        "",
        "| Field | Present | Traced | Legacy | Missing | Stale | Duplicate |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for field, counts in summary["coverage"].items():
        lines.append(
            f"| {field} | {counts['present']} | {counts['traced']} | "
            f"{counts.get('legacy', 0)} | {counts['missing']} | {counts['stale']} | "
            f"{counts['duplicate']} |"
        )
    if summary["by_reason"]:
        lines.extend(["", "## Findings by reason", ""])
        for reason, count in summary["by_reason"].items():
            lines.append(f"- {reason}: {count}")
    lines.append("")
    return "\n".join(lines)


__all__ = [
    "AUDITED_FIXTURE_FIELDS",
    "audit_field_lineage",
    "render_lineage_report",
    "write_lineage_report",
]
