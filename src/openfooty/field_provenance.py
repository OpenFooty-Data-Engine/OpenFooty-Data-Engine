"""Append-only field-level provenance for canonical fixture values.

A fixture row has one row-level source. This dataset attributes each corrected
field to the evidence that actually supplied it, and preserves superseded
values instead of overwriting their history.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from .csv_store import CsvStore
from .schemas import SCHEMAS

VERIFIED = "VERIFIED"
PROVISIONAL = "PROVISIONAL"
SUPERSEDED = "SUPERSEDED"
LEGACY_UNRESOLVED = "LEGACY_UNRESOLVED"
PROVENANCE_STATUSES = frozenset({VERIFIED, PROVISIONAL, SUPERSEDED, LEGACY_UNRESOLVED})

AUTHORITY_OFFICIAL = "OFFICIAL"
AUTHORITY_QUALIFIED_PROVIDER = "QUALIFIED_PROVIDER"
AUTHORITY_COMPLETION_EVIDENCE = "COMPLETION_EVIDENCE"
AUTHORITY_LEGACY = "LEGACY"

REPORT_VERSION = "field-provenance-report-v1"


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _utc(value: str | None) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamps must be timezone-aware")
    return parsed.astimezone(timezone.utc)


def field_value_hash(value: str) -> str:
    return _sha256(str(value or "").strip())


def _row_key(row: Mapping[str, Any]) -> tuple[str, str, str]:
    return (
        str(row.get("fixture_id") or ""),
        str(row.get("field_name") or ""),
        str(row.get("promotion_id") or ""),
    )


def promotion_provenance_row(
    *,
    fixture_id: str,
    field_name: str,
    value: str,
    source_id: str,
    source_url: str,
    source_record_id: str,
    evidence_observation_id: str,
    promotion_id: str,
    authority_class: str,
    verified_at_utc: str,
) -> dict[str, str]:
    """Build one current provenance row without touching the ledger."""
    now = _iso(_utc(verified_at_utc))
    return {
        "fixture_id": fixture_id,
        "field_name": field_name,
        "field_value_hash": field_value_hash(value),
        "source_id": source_id,
        "source_url": source_url,
        "source_record_id": source_record_id,
        "evidence_observation_id": evidence_observation_id,
        "promotion_id": promotion_id,
        "authority_class": authority_class,
        "verified_at_utc": now,
        "valid_from_utc": now,
        "valid_to_utc": "",
        "provenance_status": VERIFIED,
        "record_hash": "",
    }


def record_promotion_provenance(
    rows: Iterable[Mapping[str, Any]],
    *,
    fixture_id: str,
    field_name: str,
    value: str,
    source_id: str,
    source_url: str,
    source_record_id: str,
    evidence_observation_id: str,
    promotion_id: str,
    authority_class: str,
    verified_at_utc: str,
) -> list[dict[str, str]]:
    """Return the ledger with the new value current and older values superseded."""
    new_row = promotion_provenance_row(
        fixture_id=fixture_id,
        field_name=field_name,
        value=value,
        source_id=source_id,
        source_url=source_url,
        source_record_id=source_record_id,
        evidence_observation_id=evidence_observation_id,
        promotion_id=promotion_id,
        authority_class=authority_class,
        verified_at_utc=verified_at_utc,
    )
    now = new_row["verified_at_utc"]
    updated: list[dict[str, str]] = []
    for row in rows:
        item = {column: str(row.get(column, "") or "") for column in SCHEMAS["fixture_field_provenance"]}
        if (
            item["fixture_id"] == fixture_id
            and item["field_name"] == field_name
            and item["provenance_status"] in {VERIFIED, PROVISIONAL}
            and not item["valid_to_utc"]
        ):
            item["provenance_status"] = SUPERSEDED
            item["valid_to_utc"] = now
            item["record_hash"] = ""
        updated.append(item)
    updated.append(new_row)
    return updated


def supersede_promotion_provenance(
    rows: Iterable[Mapping[str, Any]],
    *,
    promotion_id: str,
    valid_to_utc: str,
) -> list[dict[str, str]]:
    """Mark a rolled-back promotion's provenance as no longer current."""
    now = _iso(_utc(valid_to_utc))
    updated: list[dict[str, str]] = []
    for row in rows:
        item = {column: str(row.get(column, "") or "") for column in SCHEMAS["fixture_field_provenance"]}
        if item["promotion_id"] == promotion_id and item["provenance_status"] in {VERIFIED, PROVISIONAL}:
            item["provenance_status"] = SUPERSEDED
            item["valid_to_utc"] = now
            item["record_hash"] = ""
        updated.append(item)
    return updated


def backfill_from_promotion_audits(
    rows: Iterable[Mapping[str, Any]],
    audits: Iterable[Mapping[str, Any]],
) -> list[dict[str, str]]:
    """Append provenance for promoted audits that predate the provenance table."""
    result = [dict(row) for row in rows]
    existing = {_row_key(row) for row in result}
    ordered = sorted(
        (audit for audit in audits if str(audit.get("status") or "") == "PROMOTED"),
        key=lambda audit: str(audit.get("applied_at_utc") or ""),
    )
    for audit in ordered:
        promotion_id = str(audit.get("promotion_id") or "")
        fixture_id = str(audit.get("entity_key") or "")
        field_name = str(audit.get("field_name") or "")
        if not promotion_id or not fixture_id or not field_name:
            continue
        if (fixture_id, field_name, promotion_id) in existing:
            continue
        evidence = audit.get("evidence") if isinstance(audit.get("evidence"), Mapping) else {}
        result = record_promotion_provenance(
            result,
            fixture_id=fixture_id,
            field_name=field_name,
            value=str(audit.get("after_value") or ""),
            source_id=str(evidence.get("source_id") or "completion-evidence"),
            source_url=str(evidence.get("source_url") or ""),
            source_record_id=str(evidence.get("source_record_id") or promotion_id),
            evidence_observation_id=str(evidence.get("observation_id") or ""),
            promotion_id=promotion_id,
            authority_class=str(evidence.get("authority_class") or AUTHORITY_COMPLETION_EVIDENCE),
            verified_at_utc=str(audit.get("applied_at_utc") or ""),
        )
        existing.add((fixture_id, field_name, promotion_id))
    return result


LEGACY_FIELDS = ("kickoff_date", "kickoff_time_local", "kickoff_timezone", "status", "venue", "round")


def backfill_legacy_field_provenance(
    rows: Iterable[Mapping[str, Any]],
    fixtures: Iterable[Mapping[str, Any]],
    *,
    fields: Iterable[str] = LEGACY_FIELDS,
) -> tuple[list[dict[str, str]], dict[str, int]]:
    """Attach row-level source lineage to fields without field-specific evidence.

    The resulting rows are current but explicitly marked ``LEGACY``. They are
    superseded normally when a stronger source arrives.
    """
    result = [
        {column: str(row.get(column, "") or "") for column in SCHEMAS["fixture_field_provenance"]}
        for row in rows
    ]
    current = {
        (row["fixture_id"], row["field_name"])
        for row in result
        if row["provenance_status"] in {VERIFIED, PROVISIONAL} and not row["valid_to_utc"]
    }
    existing = {_row_key(row) for row in result}
    stats = {"written": 0, "skipped_existing": 0, "skipped_missing_row_source": 0}
    for fixture in fixtures:
        fixture_id = str(fixture.get("fixture_id") or "").strip()
        if not fixture_id:
            continue
        source_id = str(fixture.get("source_id") or "").strip()
        source_url = str(fixture.get("source_url") or "").strip()
        retrieved_at = str(fixture.get("retrieved_at_utc") or "").strip()
        for field_name in fields:
            value = str(fixture.get(field_name) or "").strip()
            if not value:
                continue
            if (fixture_id, field_name) in current:
                stats["skipped_existing"] += 1
                continue
            if not source_id or not source_url.startswith("https://") or not retrieved_at:
                stats["skipped_missing_row_source"] += 1
                continue
            promotion_id = "legacy-row-source:" + _sha256(
                f"{fixture_id}|{field_name}|{value}|{source_id}|{source_url}"
            )[:16]
            if (fixture_id, field_name, promotion_id) in existing:
                stats["skipped_existing"] += 1
                continue
            result.append(
                promotion_provenance_row(
                    fixture_id=fixture_id,
                    field_name=field_name,
                    value=value,
                    source_id=source_id,
                    source_url=source_url,
                    source_record_id=str(fixture.get("source_record_id") or ""),
                    evidence_observation_id="",
                    promotion_id=promotion_id,
                    authority_class=AUTHORITY_LEGACY,
                    verified_at_utc=retrieved_at,
                )
            )
            current.add((fixture_id, field_name))
            existing.add((fixture_id, field_name, promotion_id))
            stats["written"] += 1
    return result, stats


def backfill_field_provenance(
    store: CsvStore,
    *,
    promotion_dir: str | Path,
    output_dir: str | Path | None = None,
    write_legacy: bool = False,
) -> dict[str, Any]:
    """Backfill provenance from promotion audits and report unresolved fields."""
    audits = []
    for path in sorted(Path(promotion_dir).glob("completion_promotion_*.json")):
        if path.name.startswith(("completion_promotion_run_", "completion_promotion_report_")):
            continue
        try:
            audit = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(audit, dict):
            audits.append(audit)
    fixtures = store.read("fixtures")
    updated = backfill_from_promotion_audits(
        store.read("fixture_field_provenance"), audits
    )
    legacy_stats = {"written": 0, "skipped_existing": 0, "skipped_missing_row_source": 0}
    if write_legacy:
        updated, legacy_stats = backfill_legacy_field_provenance(updated, fixtures)
    store.write("fixture_field_provenance", updated)

    covered = {
        (row["fixture_id"], row["field_name"])
        for row in updated
        if row["provenance_status"] in {VERIFIED, PROVISIONAL}
    }
    critical = ("kickoff_time_local", "kickoff_timezone", "status", "venue", "round")
    unresolved = [
        {"fixture_id": fixture["fixture_id"], "field_name": field, "provenance_status": LEGACY_UNRESOLVED}
        for fixture in fixtures
        for field in critical
        if str(fixture.get(field) or "").strip() and (fixture["fixture_id"], field) not in covered
    ]
    report = {
        "schema_version": REPORT_VERSION,
        "promotion_audits": len(audits),
        "provenance_rows": len(updated),
        "current_fields": len(covered),
        "legacy_unresolved_fields": len(unresolved),
        "legacy_rows_written": legacy_stats["written"],
        "legacy_skipped_existing": legacy_stats["skipped_existing"],
        "legacy_skipped_missing_row_source": legacy_stats["skipped_missing_row_source"],
        "unresolved": unresolved[:500],
    }
    if output_dir is not None:
        directory = Path(output_dir)
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "field_provenance_report.json").write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    return report
