"""Authenticated read/write interface for direct ChatGPT data submissions.

The interface writes the existing canonical CSV store. It never exposes a
database URL, accepts SQL, executes submitted code or writes provisional values
to canonical data.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
from datetime import datetime, timezone
from typing import Any, Mapping

from .chatgpt_data_contract import (
    BATCH_ID_PATTERN,
    DATASET_KEYS,
    MAX_BATCH_ID,
    MAX_RECORDS,
    PROVENANCE_COLUMNS,
    ContractError,
    audit_row,
    canonical_record_hash,
    canonical_row,
    clean,
    core_values,
    entity_key,
    evidence_rows,
    iso_utc,
    parse_utc,
    validate_record,
)
from .csv_store import CsvStore
from .schemas import SCHEMAS

INTERFACE_VERSION = "chatgpt-direct-interface-v1"
MIN_TOKEN_LENGTH = 24
TIMESTAMP_FIELDS = {
    "chatgpt_data_batches": "submitted_at_utc",
    "chatgpt_data_audit": "created_at_utc",
    "data_evidence": "retrieved_at_utc",
}


class ChatGptDataError(ValueError):
    """A direct-data operation cannot be completed safely."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


class ChatGptDataInterface:
    def __init__(
        self,
        data_dir: str | os.PathLike[str],
        *,
        token: str | None = None,
        now: datetime | None = None,
    ):
        self.store = CsvStore(data_dir)
        self._token = token if token is not None else os.getenv("OPENFOOTY_CHATGPT_DATA_TOKEN")
        self._now = now

    def _clock(self) -> datetime:
        current = self._now or datetime.now(timezone.utc)
        if current.tzinfo is None:
            current = current.replace(tzinfo=timezone.utc)
        return current.astimezone(timezone.utc)

    def authenticate(self, token: str | None) -> None:
        """Constant-time bearer-token check. A missing configured token fails closed."""
        configured = clean(self._token)
        presented = clean(token)
        if (
            len(configured) < MIN_TOKEN_LENGTH
            or not presented
            or not hmac.compare_digest(configured, presented)
        ):
            raise PermissionError("UNAUTHORIZED")

    @staticmethod
    def _timestamp_field(dataset: str) -> str | None:
        if dataset in TIMESTAMP_FIELDS:
            return TIMESTAMP_FIELDS[dataset]
        columns = SCHEMAS[dataset]
        if "retrieved_at_utc" in columns:
            return "retrieved_at_utc"
        if "created_at_utc" in columns:
            return "created_at_utc"
        return None

    def read(
        self,
        dataset: str,
        *,
        filters: Mapping[str, Any] | None = None,
        as_of_utc: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> dict[str, Any]:
        if dataset not in SCHEMAS:
            raise ChatGptDataError("UNSUPPORTED_DATASET", f"dataset {dataset!r} is not known")
        if limit < 1 or limit > 5000:
            raise ChatGptDataError("INVALID_REQUEST", "limit must be 1-5000")
        if offset < 0:
            raise ChatGptDataError("INVALID_REQUEST", "offset must be non-negative")
        rows = self.store.read(dataset)
        filter_map = {clean(key): clean(value) for key, value in (filters or {}).items()}
        unknown = set(filter_map) - set(SCHEMAS[dataset])
        if unknown:
            raise ChatGptDataError("INVALID_REQUEST", f"unknown filters: {sorted(unknown)}")
        if filter_map:
            rows = [
                row for row in rows
                if all(clean(row.get(key)) == value for key, value in filter_map.items())
            ]
        cutoff = parse_utc(as_of_utc, "as_of_utc") if clean(as_of_utc) else None
        if cutoff is not None:
            field = self._timestamp_field(dataset)
            if field is None:
                raise ChatGptDataError("INVALID_REQUEST", f"{dataset} has no temporal column")
            kept: list[dict[str, str]] = []
            for row in rows:
                try:
                    if parse_utc(row.get(field), field) <= cutoff:
                        kept.append(row)
                except ContractError:
                    continue
            rows = kept
        total = len(rows)
        window = rows[offset: offset + limit]
        return {
            "interface_version": INTERFACE_VERSION,
            "dataset": dataset,
            "count": len(window),
            "total": total,
            "offset": offset,
            "limit": limit,
            "as_of_utc": iso_utc(cutoff) if cutoff else None,
            "records": window,
        }

    def missing(
        self,
        *,
        competition_id: str = "",
        season_id: str = "",
    ) -> dict[str, Any]:
        competition = clean(competition_id)
        season = clean(season_id)
        fixtures = self.store.read("fixtures")
        if competition:
            fixtures = [row for row in fixtures if row.get("competition_id") == competition]
        if season:
            fixtures = [row for row in fixtures if row.get("season_id") == season]
        fixture_ids = [row.get("fixture_id", "") for row in fixtures if row.get("fixture_id")]
        fixture_set = set(fixture_ids)

        def present_fixture_ids(dataset: str) -> set[str]:
            return {
                row.get("fixture_id", "") for row in self.store.read(dataset)
                if row.get("fixture_id") in fixture_set
            }

        result_ids = present_fixture_ids("results")
        statistic_ids = present_fixture_ids("match_statistics")
        availability_ids = present_fixture_ids("availability")
        venue_ids = {
            row.get("fixture_id", "") for row in fixtures
            if clean(row.get("venue_id")) or clean(row.get("venue"))
        }
        players = self.store.read("players")
        if season:
            players = [row for row in players if row.get("season_id") == season]
        if competition:
            competition_teams = {
                row.get("home_team_id") for row in fixtures
            } | {
                row.get("away_team_id") for row in fixtures
            }
            players = [row for row in players if row.get("team_id") in competition_teams]

        def coverage(name: str, total: int, present: int, missing_ids: list[str]) -> dict[str, Any]:
            return {
                "perimeter": name,
                "total": total,
                "present": present,
                "missing": max(0, total - present),
                "coverage_percent": round((present / total * 100) if total else 0.0, 2),
                "missing_entity_ids": missing_ids[:200],
            }

        return {
            "interface_version": INTERFACE_VERSION,
            "competition_id": competition or None,
            "season_id": season or None,
            "fixtures": coverage("fixtures", len(fixture_ids), len(fixture_ids), []),
            "results": coverage(
                "results", len(fixture_ids), len(result_ids),
                sorted(fixture_set - result_ids),
            ),
            "match_statistics": coverage(
                "match_statistics", len(fixture_ids), len(statistic_ids),
                sorted(fixture_set - statistic_ids),
            ),
            "availability": coverage(
                "availability", len(fixture_ids), len(availability_ids),
                sorted(fixture_set - availability_ids),
            ),
            "venues": coverage(
                "venues", len(fixture_ids), len(venue_ids),
                sorted(fixture_set - venue_ids),
            ),
            "players": {
                "perimeter": "players",
                "rows": len(players),
                "present": bool(players),
            },
        }

    def _header(self, envelope: object) -> tuple[str, str, list[Any], datetime]:
        if not isinstance(envelope, Mapping):
            raise ChatGptDataError("INVALID_REQUEST", "submission must be a JSON object")
        batch_id = clean(envelope.get("batch_id"))
        if not BATCH_ID_PATTERN.fullmatch(batch_id) or len(batch_id) > MAX_BATCH_ID:
            raise ChatGptDataError("INVALID_REQUEST", "invalid batch_id")
        records = envelope.get("records")
        if not isinstance(records, list) or not records:
            raise ChatGptDataError("INVALID_REQUEST", "records must be a non-empty array")
        if len(records) > MAX_RECORDS:
            raise ChatGptDataError("PAYLOAD_TOO_LARGE", f"at most {MAX_RECORDS} records")
        submitted_by = clean(envelope.get("submitted_by")) or "chatgpt"
        if len(submitted_by) > 80:
            raise ChatGptDataError("INVALID_REQUEST", "submitted_by is too long")
        return batch_id, submitted_by, records, self._clock()

    @staticmethod
    def _raw_payload_sha256(envelope: Mapping[str, Any]) -> str:
        encoded = json.dumps(
            envelope, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str
        ).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def _find_batch(self, batch_id: str) -> dict[str, str] | None:
        return next(
            (row for row in self.store.read("chatgpt_data_batches") if row.get("batch_id") == batch_id),
            None,
        )

    @staticmethod
    def _key_tuple(dataset: str, values: Mapping[str, Any]) -> tuple[str, ...]:
        return tuple(clean(values.get(field)) for field in DATASET_KEYS[dataset])

    @staticmethod
    def _parse_entity_key(dataset: str, text: str) -> dict[str, str]:
        parts = {}
        for item in clean(text).split("|"):
            if "=" in item:
                key, value = item.split("=", 1)
                parts[key] = value
        return {field: parts.get(field, "") for field in DATASET_KEYS[dataset]}

    def _load_working(self) -> dict[str, dict[tuple[str, ...], dict[str, str]]]:
        return {
            dataset: {
                self._key_tuple(dataset, row): dict(row)
                for row in self.store.read(dataset)
            }
            for dataset in DATASET_KEYS
        }

    def _prepare(
        self,
        envelope: object,
    ) -> tuple[str, str, datetime, list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
        batch_id, submitted_by, raw_records, now = self._header(envelope)
        records: list[dict[str, Any]] = []
        invalid: list[dict[str, Any]] = []
        default_cutoff = envelope.get("prediction_cutoff_utc") if isinstance(envelope, Mapping) else None
        for index, raw in enumerate(raw_records):
            try:
                records.append(
                    validate_record(raw, index=index, now=now, default_cutoff=default_cutoff)
                )
            except ContractError as error:
                invalid.append({
                    "index": index,
                    "dataset": clean(raw.get("dataset")) if isinstance(raw, Mapping) else "",
                    "outcome": "REJECTED",
                    "reason": f"{error.code}: {error}",
                })
        return batch_id, submitted_by, now, records, invalid, raw_records

    def reconcile(self, envelope: object) -> dict[str, Any]:
        batch_id, submitted_by, now, records, invalid, _ = self._prepare(envelope)
        working = self._load_working()
        results = list(invalid)
        for record in records:
            outcome, reason, before, after = self._assess(record, working, batch_id)
            results.append({
                "index": record["index"],
                "dataset": record["dataset"],
                "key": entity_key(record["dataset"], record["values"]),
                "outcome": outcome,
                "reason": reason,
                "record_hash_before": before,
                "record_hash_after": after,
            })
        results.sort(key=lambda item: item["index"])
        return {
            "interface_version": INTERFACE_VERSION,
            "batch_id": batch_id,
            "submitted_by": submitted_by,
            "dry_run": True,
            "generated_at_utc": iso_utc(now),
            "records": results,
        }

    def _assess(
        self,
        record: Mapping[str, Any],
        working: dict[str, dict[tuple[str, ...], dict[str, str]]],
        batch_id: str,
    ) -> tuple[str, str, str, str]:
        dataset = record["dataset"]
        key = self._key_tuple(dataset, record["values"])
        current = working[dataset].get(key)
        before = clean(current.get("record_hash")) if current else ""
        classification = record["evidence"]["classification"]
        if classification != "VERIFIED":
            if classification == "PROVISIONAL":
                return "PROVISIONAL_RECORDED", "provisional evidence is retained but not canonical", before, before
            if classification == "CONFLICTED":
                return "CONFLICT", "conflicting evidence is quarantined", before, before
            return "REJECTED", f"evidence classification {classification} is not accepted", before, before

        proposed = canonical_row(record, batch_id=batch_id)
        proposed["record_hash"] = canonical_record_hash(dataset, proposed)
        if record["operation"] == "insert":
            if current is None:
                working[dataset][key] = proposed
                return "INSERTED", "", "", proposed["record_hash"]
            if core_values(dataset, current) == core_values(dataset, proposed):
                return "UNCHANGED", "identical canonical values already exist", before, before
            return "CONFLICT", "canonical values differ; use update with expected_current", before, before

        if current is None:
            return "NOT_FOUND", "update target does not exist", "", ""
        mismatched = [
            field for field, value in record["expected_current"].items()
            if clean(current.get(field)) != clean(value)
        ]
        if mismatched:
            return "CONFLICT", f"expected_current mismatch: {sorted(mismatched)}", before, before
        erased = [
            field for field, value in record["values"].items()
            if not clean(value) and clean(current.get(field))
        ]
        if erased:
            return "CONFLICT", f"blank values cannot erase existing fields: {sorted(erased)}", before, before
        merged = dict(current)
        for field in record["values"]:
            merged[field] = proposed[field]
        for field in PROVENANCE_COLUMNS:
            if field != "record_hash":
                merged[field] = proposed[field]
        merged["record_hash"] = canonical_record_hash(dataset, merged)
        if merged["record_hash"] == before:
            return "UNCHANGED", "identical canonical values already exist", before, before
        working[dataset][key] = merged
        return "UPDATED", "", before, merged["record_hash"]

    def submit(self, envelope: object) -> dict[str, Any]:
        batch_id, submitted_by, now, records, invalid, raw_records = self._prepare(envelope)
        payload_hash = self._raw_payload_sha256(envelope)  # type: ignore[arg-type]
        existing = self._find_batch(batch_id)
        if existing is not None:
            if existing.get("payload_sha256") != payload_hash:
                raise ChatGptDataError("BATCH_CONFLICT", "batch_id was already used with a different payload")
            stored = json.loads(existing.get("result_json") or "{}")
            stored["idempotent"] = True
            return stored

        working = self._load_working()
        results: list[dict[str, Any]] = list(invalid)
        evidence_new: list[dict[str, str]] = []
        audit_new: list[dict[str, str]] = []
        touched: set[str] = set()
        created_at = iso_utc(now)

        for record in records:
            outcome, reason, before, after = self._assess(record, working, batch_id)
            dataset = record["dataset"]
            rows = evidence_rows(record, batch_id=batch_id, created_at_utc=created_at)
            evidence_id = rows[0]["evidence_id"] if rows else ""
            evidence_new.extend(rows)
            audit_new.append(
                audit_row(
                    record,
                    batch_id=batch_id,
                    outcome=outcome,
                    reason=reason,
                    evidence_id=evidence_id,
                    before=before,
                    after=after,
                    created_at_utc=created_at,
                )
            )
            if outcome in {"INSERTED", "UPDATED"}:
                touched.add(dataset)
            results.append({
                "index": record["index"],
                "dataset": dataset,
                "key": entity_key(dataset, record["values"]),
                "outcome": outcome,
                "reason": reason or None,
                "evidence_id": evidence_id,
                "record_hash": after,
            })

        for item in invalid:
            raw = raw_records[item["index"]] if item["index"] < len(raw_records) else {}
            dataset = clean(raw.get("dataset")) if isinstance(raw, Mapping) else ""
            audit_digest = hashlib.sha256(
                f"{batch_id}|{item['index']}|REJECTED".encode("utf-8")
            ).hexdigest()
            audit_new.append({
                "audit_id": f"AUD-{audit_digest[:24]}",
                "batch_id": batch_id,
                "event": "record_submission",
                "dataset": dataset,
                "entity_key": "",
                "field_name": "*",
                "outcome": "REJECTED",
                "reason": item["reason"],
                "record_hash_before": "",
                "record_hash_after": "",
                "evidence_id": "",
                "created_at_utc": created_at,
                "record_hash": "",
            })

        results.sort(key=lambda item: item["index"])
        counts = {
            "total": len(results),
            "inserted": sum(1 for item in results if item["outcome"] == "INSERTED"),
            "updated": sum(1 for item in results if item["outcome"] == "UPDATED"),
            "unchanged": sum(1 for item in results if item["outcome"] == "UNCHANGED"),
            "provisional": sum(1 for item in results if item["outcome"] == "PROVISIONAL_RECORDED"),
            "conflicts": sum(1 for item in results if item["outcome"] == "CONFLICT"),
            "rejected": sum(1 for item in results if item["outcome"] in {"REJECTED", "NOT_FOUND"}),
        }
        canonical = counts["inserted"] + counts["updated"] + counts["unchanged"]
        if canonical and canonical == counts["total"]:
            status = "ACCEPTED"
        elif canonical:
            status = "PARTIAL"
        else:
            status = "REJECTED"
        response = {
            "interface_version": INTERFACE_VERSION,
            "batch_id": batch_id,
            "submitted_by": submitted_by,
            "status": status,
            "idempotent": False,
            "submitted_at_utc": created_at,
            "payload_sha256": payload_hash,
            "counts": counts,
            "records": results,
        }

        writes: dict[str, list[dict[str, Any]]] = {
            dataset: list(working[dataset].values()) for dataset in touched
        }
        existing_evidence = {row.get("evidence_id"): row for row in self.store.read("data_evidence")}
        for row in evidence_new:
            existing_evidence.setdefault(row["evidence_id"], row)
        writes["data_evidence"] = list(existing_evidence.values())
        writes["chatgpt_data_audit"] = [*self.store.read("chatgpt_data_audit"), *audit_new]
        batch_row = {
            "batch_id": batch_id,
            "submitted_at_utc": created_at,
            "payload_sha256": payload_hash,
            "status": status,
            "records_total": str(counts["total"]),
            "records_inserted": str(counts["inserted"]),
            "records_updated": str(counts["updated"]),
            "records_unchanged": str(counts["unchanged"]),
            "records_provisional": str(counts["provisional"]),
            "records_conflicted": str(counts["conflicts"]),
            "records_rejected": str(counts["rejected"]),
            "result_json": json.dumps(response, sort_keys=True, ensure_ascii=False),
            "record_hash": "",
        }
        writes["chatgpt_data_batches"] = [*self.store.read("chatgpt_data_batches"), batch_row]
        self.store.write_many_atomic(writes)
        return response

    def verify(self, batch_id: str) -> dict[str, Any]:
        batch = self._find_batch(clean(batch_id))
        if batch is None:
            raise ChatGptDataError("BATCH_NOT_FOUND", f"batch {batch_id!r} was not found")
        audits = [
            row for row in self.store.read("chatgpt_data_audit")
            if row.get("batch_id") == clean(batch_id)
        ]
        evidence_ids = {row.get("evidence_id") for row in self.store.read("data_evidence")}
        records: list[dict[str, Any]] = []
        verified = 0
        failed = 0
        for audit in audits:
            dataset = audit.get("dataset", "")
            outcome = audit.get("outcome", "")
            key = self._parse_entity_key(dataset, audit.get("entity_key", "")) if dataset in DATASET_KEYS else {}
            current = None
            if key:
                current = next(
                    (
                        row for row in self.store.read(dataset)
                        if all(clean(row.get(field)) == value for field, value in key.items())
                    ),
                    None,
                )
            current_hash = canonical_record_hash(dataset, current) if current and dataset in SCHEMAS else ""
            evidence_ok = bool(audit.get("evidence_id")) and audit.get("evidence_id") in evidence_ids
            if outcome in {"INSERTED", "UPDATED", "UNCHANGED"}:
                ok = bool(current) and current_hash == clean(audit.get("record_hash_after")) and evidence_ok
            else:
                ok = outcome in {"PROVISIONAL_RECORDED", "CONFLICT", "REJECTED", "NOT_FOUND"}
            if ok:
                verified += 1
            else:
                failed += 1
            records.append({
                "audit_id": audit.get("audit_id"),
                "dataset": dataset,
                "key": key,
                "outcome": outcome,
                "verified": ok,
                "evidence_found": evidence_ok,
                "record_hash_expected": audit.get("record_hash_after"),
                "record_hash_actual": current_hash,
            })
        return {
            "interface_version": INTERFACE_VERSION,
            "batch_id": clean(batch_id),
            "batch_status": batch.get("status"),
            "verified": failed == 0,
            "verified_count": verified,
            "failed_count": failed,
            "records": records,
        }
