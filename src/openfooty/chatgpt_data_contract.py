"""Validation contract for direct ChatGPT canonical-data submissions.

The contract is deliberately narrow: only existing canonical datasets are
accepted, every record needs HTTPS evidence, and only VERIFIED evidence may
reach canonical data. This module does not read or write storage.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime, timezone
from typing import Any, Mapping
from urllib.parse import urlparse

from .csv_store import CsvStore
from .schemas import SCHEMAS

CONTRACT_VERSION = "chatgpt-direct-data-v1"
PARSER_VERSION = "chatgpt-direct-v1"
DEFAULT_SOURCE_ID = "chatgpt"

DATASET_KEYS: dict[str, tuple[str, ...]] = {
    "competitions": ("competition_id",),
    "seasons": ("season_id",),
    "teams": ("team_id",),
    "team_aliases": ("team_id", "source_team_id", "alias"),
    "players": ("player_id",),
    "team_home_venues": ("team_home_venue_id",),
    "fixtures": ("fixture_id",),
    "results": ("fixture_id",),
    "standings": ("competition_id", "season_id", "team_id"),
    "team_performance": ("competition_id", "season_id", "team_id"),
    "match_statistics": ("fixture_id", "team_id", "statistic"),
    "availability": ("fixture_id", "player_id"),
}
WRITABLE_DATASETS = frozenset(DATASET_KEYS)

CLASSIFICATIONS = frozenset({"VERIFIED", "PROVISIONAL", "CONFLICTED", "REJECTED", "UNKNOWN"})
CONFIDENCES = frozenset({"high", "medium", "low", ""})
PROVENANCE_COLUMNS = frozenset({
    "source_id", "source_url", "retrieved_at_utc", "parser_version",
    "source_record_id", "record_hash",
})
MAX_RECORDS = 1000
MAX_BATCH_ID = 128
BATCH_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


class ContractError(ValueError):
    """A submission cannot be accepted under the direct-data contract."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def clean(value: object) -> str:
    return str(value or "").strip()


def parse_utc(value: object, field: str) -> datetime:
    text = clean(value)
    if not text:
        raise ContractError("INVALID_REQUEST", f"{field} is required")
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as error:
        raise ContractError("INVALID_REQUEST", f"{field} must be an ISO-8601 timestamp") from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ContractError("INVALID_REQUEST", f"{field} must be timezone-aware")
    return parsed.astimezone(timezone.utc)


def iso_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _require_text(value: object, field: str, *, limit: int) -> str:
    text = clean(value)
    if not text or len(text) > limit:
        raise ContractError("INVALID_REQUEST", f"{field} must be 1-{limit} characters")
    return text


def _require_https(value: object) -> str:
    text = _require_text(value, "evidence.source_url", limit=2000)
    parsed = urlparse(text)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ContractError("EVIDENCE_REQUIRED", "evidence.source_url must be HTTPS")
    return text


def _validate_evidence(raw: object) -> dict[str, str]:
    if not isinstance(raw, Mapping):
        raise ContractError("EVIDENCE_REQUIRED", "evidence must be an object")
    source_name = _require_text(raw.get("source_name"), "evidence.source_name", limit=200)
    source_url = _require_https(raw.get("source_url"))
    retrieved = parse_utc(raw.get("retrieved_at_utc"), "evidence.retrieved_at_utc")
    quoted = _require_text(raw.get("quoted_evidence"), "evidence.quoted_evidence", limit=4000)
    classification = clean(raw.get("classification")).upper()
    if classification not in CLASSIFICATIONS:
        raise ContractError(
            "EVIDENCE_REQUIRED",
            "evidence.classification must be VERIFIED, PROVISIONAL, CONFLICTED, REJECTED or UNKNOWN",
        )
    confidence = clean(raw.get("confidence")).lower()
    if confidence not in CONFIDENCES:
        raise ContractError("INVALID_REQUEST", "evidence.confidence must be high, medium or low")
    observed = (
        parse_utc(raw.get("observed_at_utc"), "evidence.observed_at_utc")
        if clean(raw.get("observed_at_utc")) else retrieved
    )
    publication = clean(raw.get("source_publication_date"))
    if publication:
        try:
            date.fromisoformat(publication)
        except ValueError as error:
            raise ContractError(
                "INVALID_REQUEST", "evidence.source_publication_date must use YYYY-MM-DD"
            ) from error
    return {
        "source_id": clean(raw.get("source_id")) or DEFAULT_SOURCE_ID,
        "source_name": source_name,
        "source_url": source_url,
        "source_publication_date": publication,
        "retrieved_at_utc": iso_utc(retrieved),
        "observed_at_utc": iso_utc(observed),
        "quoted_evidence": quoted,
        "classification": classification,
        "confidence": confidence,
        "source_record_id": clean(raw.get("source_record_id")),
    }


def _validate_values(dataset: str, raw: object) -> dict[str, str]:
    if not isinstance(raw, Mapping):
        raise ContractError("INVALID_REQUEST", "values must be an object")
    allowed = set(SCHEMAS[dataset])
    values: dict[str, str] = {}
    for field, value in raw.items():
        name = clean(field)
        if name not in allowed:
            raise ContractError("INVALID_REQUEST", f"unsupported field {name!r} for {dataset}")
        if name in PROVENANCE_COLUMNS:
            continue
        if value is None:
            values[name] = ""
        elif isinstance(value, (dict, list)):
            raise ContractError("INVALID_REQUEST", f"{name} must be a scalar value")
        else:
            values[name] = str(value).strip()
    for key in DATASET_KEYS[dataset]:
        if not values.get(key):
            raise ContractError("INVALID_REQUEST", f"{dataset} record is missing key field {key}")
    return values


def _validate_cutoff(raw: object, evidence: Mapping[str, str]) -> str:
    if not clean(raw):
        return ""
    cutoff = parse_utc(raw, "prediction_cutoff_utc")
    retrieved = parse_utc(evidence["retrieved_at_utc"], "evidence.retrieved_at_utc")
    observed = parse_utc(evidence["observed_at_utc"], "evidence.observed_at_utc")
    if retrieved > cutoff:
        raise ContractError("EVIDENCE_AFTER_CUTOFF", "evidence was retrieved after the prediction cutoff")
    if observed > cutoff:
        raise ContractError("EVIDENCE_AFTER_CUTOFF", "observation is later than the prediction cutoff")
    return iso_utc(cutoff)


def validate_record(
    raw: object,
    *,
    index: int,
    now: datetime,
    default_cutoff: object = None,
) -> dict[str, Any]:
    """Validate one record. Raises ContractError with a stable code."""
    if not isinstance(raw, Mapping):
        raise ContractError("INVALID_REQUEST", f"record {index} must be an object")
    dataset = clean(raw.get("dataset"))
    if dataset not in WRITABLE_DATASETS:
        raise ContractError("UNSUPPORTED_DATASET", f"dataset {dataset!r} is not writable")
    operation = clean(raw.get("operation")).lower()
    if operation not in {"insert", "update"}:
        raise ContractError("INVALID_REQUEST", f"record {index} operation must be insert or update")
    values = _validate_values(dataset, raw.get("values"))
    expected_current: dict[str, str] = {}
    if operation == "update":
        raw_expected = raw.get("expected_current")
        if not isinstance(raw_expected, Mapping) or not raw_expected:
            raise ContractError(
                "EXPECTED_CURRENT_REQUIRED",
                f"record {index} update requires expected_current",
            )
        allowed = set(SCHEMAS[dataset])
        for field, value in raw_expected.items():
            name = clean(field)
            if name not in allowed or name in PROVENANCE_COLUMNS:
                raise ContractError("INVALID_REQUEST", f"unsupported expected_current field {name!r}")
            expected_current[name] = clean(value)
        for key in DATASET_KEYS[dataset]:
            if key in expected_current and expected_current[key] != values[key]:
                raise ContractError(
                    "INVALID_REQUEST",
                    f"expected_current.{key} must match values.{key}",
                )
    evidence = _validate_evidence(raw.get("evidence"))
    retrieved = parse_utc(evidence["retrieved_at_utc"], "evidence.retrieved_at_utc")
    if retrieved > now:
        raise ContractError("INVALID_REQUEST", "evidence.retrieved_at_utc is in the future")
    cutoff = _validate_cutoff(
        raw.get("prediction_cutoff_utc") or default_cutoff,
        evidence,
    )
    return {
        "index": index,
        "dataset": dataset,
        "operation": operation,
        "values": values,
        "expected_current": expected_current,
        "evidence": evidence,
        "prediction_cutoff_utc": cutoff,
    }


def validate_batch(envelope: object, *, now: datetime | None = None) -> dict[str, Any]:
    """Return a normalized batch or raise ContractError."""
    if not isinstance(envelope, Mapping):
        raise ContractError("INVALID_REQUEST", "submission must be a JSON object")
    batch_id = clean(envelope.get("batch_id"))
    if not BATCH_ID_PATTERN.fullmatch(batch_id):
        raise ContractError(
            "INVALID_REQUEST",
            f"batch_id must match {BATCH_ID_PATTERN.pattern} and be at most {MAX_BATCH_ID} characters",
        )
    records_raw = envelope.get("records")
    if not isinstance(records_raw, list) or not records_raw:
        raise ContractError("INVALID_REQUEST", "records must be a non-empty array")
    if len(records_raw) > MAX_RECORDS:
        raise ContractError("PAYLOAD_TOO_LARGE", f"records must contain at most {MAX_RECORDS} items")
    submitted_by = clean(envelope.get("submitted_by")) or "chatgpt"
    if len(submitted_by) > 80:
        raise ContractError("INVALID_REQUEST", "submitted_by must be at most 80 characters")
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    current = current.astimezone(timezone.utc)

    records = [
        validate_record(
            raw,
            index=index,
            now=current,
            default_cutoff=envelope.get("prediction_cutoff_utc"),
        )
        for index, raw in enumerate(records_raw)
    ]
    return {
        "contract_version": CONTRACT_VERSION,
        "batch_id": batch_id,
        "submitted_by": submitted_by,
        "records": records,
    }


def payload_sha256(batch: Mapping[str, Any]) -> str:
    body = {
        "batch_id": batch["batch_id"],
        "submitted_by": batch["submitted_by"],
        "records": batch["records"],
    }
    encoded = json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def entity_key(dataset: str, values: Mapping[str, Any]) -> dict[str, str]:
    return {field: clean(values.get(field)) for field in DATASET_KEYS[dataset]}


def entity_key_text(dataset: str, values: Mapping[str, Any]) -> str:
    return "|".join(f"{field}={clean(values.get(field))}" for field in DATASET_KEYS[dataset])


def core_columns(dataset: str) -> tuple[str, ...]:
    return tuple(
        column for column in SCHEMAS[dataset]
        if column not in PROVENANCE_COLUMNS
    )


def core_values(dataset: str, row: Mapping[str, Any]) -> dict[str, str]:
    return {column: clean(row.get(column)) for column in core_columns(dataset)}


def canonical_row(
    record: Mapping[str, Any],
    *,
    batch_id: str,
) -> dict[str, str]:
    dataset = str(record["dataset"])
    evidence = record["evidence"]
    row = {column: "" for column in SCHEMAS[dataset]}
    for field, value in record["values"].items():
        row[field] = str(value)
    row["source_id"] = evidence["source_id"]
    row["source_url"] = evidence["source_url"]
    row["retrieved_at_utc"] = evidence["retrieved_at_utc"]
    row["parser_version"] = PARSER_VERSION
    row["source_record_id"] = (
        evidence["source_record_id"] or f"{batch_id}:{record['index']}"
    )
    row["record_hash"] = ""
    return row


def canonical_record_hash(dataset: str, row: Mapping[str, Any]) -> str:
    columns = tuple(column for column in SCHEMAS[dataset] if column != "record_hash")
    return CsvStore.record_hash(row, columns)


def evidence_rows(
    record: Mapping[str, Any],
    *,
    batch_id: str,
    created_at_utc: str,
) -> list[dict[str, str]]:
    dataset = str(record["dataset"])
    evidence = record["evidence"]
    key = entity_key_text(dataset, record["values"])
    rows: list[dict[str, str]] = []
    for field_name, value in record["values"].items():
        digest = hashlib.sha256(
            "|".join((
                dataset, key, field_name, evidence["source_url"],
                evidence["quoted_evidence"], str(value),
                evidence["classification"], evidence["confidence"],
            )).encode("utf-8")
        ).hexdigest()
        rows.append({
            "evidence_id": f"EVID-{digest[:24]}",
            "batch_id": batch_id,
            "dataset": dataset,
            "entity_key": key,
            "field_name": field_name,
            "observed_value": str(value),
            "source_name": evidence["source_name"],
            "source_url": evidence["source_url"],
            "source_publication_date": evidence["source_publication_date"],
            "retrieved_at_utc": evidence["retrieved_at_utc"],
            "observed_at_utc": evidence["observed_at_utc"],
            "quoted_evidence": evidence["quoted_evidence"],
            "evidence_sha256": hashlib.sha256(
                evidence["quoted_evidence"].encode("utf-8")
            ).hexdigest(),
            "classification": evidence["classification"],
            "confidence": evidence["confidence"],
            "prediction_cutoff_utc": record["prediction_cutoff_utc"],
            "created_at_utc": created_at_utc,
            "record_hash": "",
        })
    return rows


def audit_row(
    record: Mapping[str, Any],
    *,
    batch_id: str,
    outcome: str,
    reason: str,
    evidence_id: str,
    before: str,
    after: str,
    created_at_utc: str,
) -> dict[str, str]:
    dataset = str(record["dataset"])
    key = entity_key_text(dataset, record["values"])
    digest = hashlib.sha256(
        f"{batch_id}|{record['index']}|{outcome}".encode("utf-8")
    ).hexdigest()
    return {
        "audit_id": f"AUD-{digest[:24]}",
        "batch_id": batch_id,
        "event": "record_submission",
        "dataset": dataset,
        "entity_key": key,
        "field_name": "*",
        "outcome": outcome,
        "reason": reason,
        "record_hash_before": before,
        "record_hash_after": after,
        "evidence_id": evidence_id,
        "created_at_utc": created_at_utc,
        "record_hash": "",
    }
