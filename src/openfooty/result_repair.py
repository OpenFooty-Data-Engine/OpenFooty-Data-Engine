"""Repair canonical result-status gaps from explicit retained evidence."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from .csv_store import CsvStore
from .field_provenance import (
    AUTHORITY_COMPLETION_EVIDENCE,
    AUTHORITY_QUALIFIED_PROVIDER,
    record_promotion_provenance,
)
from .schemas import SCHEMAS

REPAIR_VERSION = "openfooty-result-repair-v1"
_RESULT_FIELDS = ("home_score", "away_score", "result_status")


def _sha256(value: object) -> str:
    return hashlib.sha256(str(value).encode("utf-8")).hexdigest()


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _utc(value: object) -> datetime:
    parsed = datetime.fromisoformat(str(value or "").replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamps must be timezone-aware")
    return parsed.astimezone(timezone.utc)


def _clean(value: object) -> str:
    return str(value or "").strip()


def _evidence_rows(evidence: Mapping[str, Any]) -> list[dict[str, str]]:
    rows = evidence.get("results")
    if not isinstance(rows, list):
        raise ValueError("evidence.results must be a list")
    return [dict(row) for row in rows if isinstance(row, Mapping)]


def repair_results(
    store: CsvStore,
    evidence: Mapping[str, Any],
    *,
    now_utc: str,
    output_dir: str | Path,
) -> dict[str, Any]:
    """Apply only explicit result evidence; stop on any conflicting canonical value."""
    now = _utc(now_utc)
    fixtures = {_clean(row.get("fixture_id")): row for row in store.read("fixtures")}
    results = {_clean(row.get("fixture_id")): dict(row) for row in store.read("results")}
    observations = store.read("source_observations")
    provenance = store.read("fixture_field_provenance")
    report: dict[str, Any] = {
        "schema_version": 1,
        "report_type": "result_repair",
        "repair_version": REPAIR_VERSION,
        "generated_at_utc": _iso(now),
        "updated": [],
        "inserted": [],
        "skipped": [],
        "conflicts": [],
        "boundaries": {"provider_requests": 0, "raw_writes": 0, "threshold_changes": 0},
    }

    for item in _evidence_rows(evidence):
        fixture_id = _clean(item.get("fixture_id"))
        fixture = fixtures.get(fixture_id)
        if fixture is None:
            report["skipped"].append({"fixture_id": fixture_id, "reason": "fixture_not_found"})
            continue
        if _clean(fixture.get("status")).casefold() not in {"completed", "finished", "ft"}:
            report["skipped"].append({"fixture_id": fixture_id, "reason": "fixture_not_completed"})
            continue
        source_id = _clean(item.get("source_id"))
        source_url = _clean(item.get("source_url"))
        retrieved_at = _clean(item.get("retrieved_at_utc"))
        source_record_id = _clean(item.get("source_record_id"))
        authority = _clean(item.get("authority_class")) or AUTHORITY_COMPLETION_EVIDENCE
        if authority not in {AUTHORITY_COMPLETION_EVIDENCE, AUTHORITY_QUALIFIED_PROVIDER}:
            report["conflicts"].append({"fixture_id": fixture_id, "reason": "authority_not_allowed"})
            continue
        if not source_id or not source_url.startswith("https://") or not retrieved_at:
            report["conflicts"].append({"fixture_id": fixture_id, "reason": "incomplete_evidence"})
            continue
        _utc(retrieved_at)

        existing = results.get(fixture_id)
        proposed: dict[str, str] = {}
        if existing is None:
            for field in _RESULT_FIELDS:
                value = _clean(item.get(field))
                if not value:
                    report["conflicts"].append({
                        "fixture_id": fixture_id,
                        "reason": f"missing_{field}",
                    })
                    break
                proposed[field] = value
            else:
                proposed["home_score"] = str(int(proposed["home_score"]))
                proposed["away_score"] = str(int(proposed["away_score"]))
                proposed["result_status"] = "final"
        else:
            for field in _RESULT_FIELDS:
                value = _clean(item.get(field))
                if not value:
                    continue
                current = _clean(existing.get(field))
                if current and current != value:
                    report["conflicts"].append({
                        "fixture_id": fixture_id,
                        "field": field,
                        "current": current,
                        "proposed": value,
                    })
                    break
                if not current:
                    proposed[field] = value
            else:
                if "result_status" not in proposed:
                    report["skipped"].append({"fixture_id": fixture_id, "reason": "already_repaired"})
                    continue

        if not proposed:
            report["skipped"].append({"fixture_id": fixture_id, "reason": "nothing_to_change"})
            continue

        row = dict(existing) if existing else {column: "" for column in SCHEMAS["results"]}
        row["fixture_id"] = fixture_id
        row.update(proposed)
        if not existing:
            row.update({
                "source_id": source_id,
                "source_url": source_url,
                "retrieved_at_utc": retrieved_at,
                "parser_version": REPAIR_VERSION,
                "source_record_id": source_record_id,
            })
        row["record_hash"] = CsvStore.record_hash(row, SCHEMAS["results"])
        results[fixture_id] = row

        for field, value in proposed.items():
            promotion_id = "result-repair:" + _sha256(
                f"{fixture_id}|{field}|{value}|{source_id}|{source_url}"
            )[:24]
            observation_id = _sha256(f"{promotion_id}|{field}|{value}")
            observation = {
                "observation_id": observation_id,
                "dataset": "results",
                "entity_key": fixture_id,
                "field_name": field,
                "observed_value": value,
                "observed_at_utc": _iso(now),
                "source_id": source_id,
                "source_url": source_url,
                "retrieved_at_utc": retrieved_at,
                "parser_version": REPAIR_VERSION,
                "source_record_id": source_record_id or promotion_id,
                "record_hash": _sha256(f"{observation_id}|{field}|{value}"),
            }
            observations = [
                existing_observation for existing_observation in observations
                if _clean(existing_observation.get("observation_id")) != observation_id
            ]
            observations.append(observation)
            provenance = record_promotion_provenance(
                provenance,
                fixture_id=fixture_id,
                field_name=field,
                value=value,
                source_id=source_id,
                source_url=source_url,
                source_record_id=source_record_id or promotion_id,
                evidence_observation_id=observation_id,
                promotion_id=promotion_id,
                authority_class=authority,
                verified_at_utc=_iso(now),
            )

        entry = {
            "fixture_id": fixture_id,
            "fields": proposed,
            "source_id": source_id,
            "source_url": source_url,
            "retrieved_at_utc": retrieved_at,
        }
        report["inserted" if existing is None else "updated"].append(entry)

    if report["updated"] or report["inserted"]:
        store.write_many_atomic({
            "results": list(results.values()),
            "source_observations": observations,
            "fixture_field_provenance": provenance,
        })
    report["status"] = "REPAIRED" if report["updated"] or report["inserted"] else "NO_CHANGES"
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    json_path = output / f"result_repair_{now.strftime('%Y%m%dT%H%M%SZ')}.json"
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    report["report_path"] = str(json_path)
    return report


def repair_evidence_template(
    rows: Iterable[Mapping[str, Any]],
) -> dict[str, Any]:
    """Normalize an evidence list without changing any canonical dataset."""
    return {
        "schema_version": 1,
        "repair_version": REPAIR_VERSION,
        "results": [dict(row) for row in rows],
    }
