"""Append-only persistence for AI completion candidates.

A candidate is audit evidence, not canonical data. This module writes only the
``completion_candidates`` overlay; it never reads or writes ``fixtures``,
``results``, ``source_observations`` or ``provider_match_observations``.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from .completion_evidence import ValidationResult, canonical_candidate_sha256
from .completion_queue import canonical_sha256
from .csv_store import CsvStore
from .schemas import SCHEMAS

CANDIDATES_VERSION = "completion-candidates-v1"
_DATASET = "completion_candidates"
_COLUMNS = SCHEMAS[_DATASET]
_HASHED_COLUMNS = _COLUMNS[:-1]


def _clean(value: object) -> str:
    return str(value or "").strip()


def _as_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, sort_keys=True, separators=(",", ":"))
    return str(value)


def build_candidate_record(
    queue_item: Mapping[str, Any],
    envelope: Mapping[str, Any],
    result: ValidationResult,
    *,
    created_at_utc: str | None = None,
) -> dict[str, Any]:
    """Build one audit row from a queue item, the model envelope and its verdict."""
    normalized = result.normalized or {}
    record = {
        "dataset": _clean(queue_item.get("dataset") or envelope.get("dataset")),
        "entity_key": _clean(queue_item.get("entity_key") or envelope.get("entity_key")),
        "field_name": _clean(queue_item.get("field_name") or envelope.get("field_name")),
        "current_state": _clean(queue_item.get("state") or envelope.get("current_state")),
        "current_value": _clean(queue_item.get("current_value") or envelope.get("current_value")),
        "proposed_value": _clean(envelope.get("proposed_value")),
        "source_url": _clean(normalized.get("source_url") or envelope.get("source_url")),
        "retrieved_at_utc": _clean(
            normalized.get("retrieved_at_utc") or envelope.get("retrieved_at_utc")
        ),
        "quoted_evidence": _clean(normalized.get("quoted_evidence") or envelope.get("quoted_evidence")),
        "evidence_sha256": _clean(
            normalized.get("evidence_sha256")
            or envelope.get("evidence_sha256")
        ),
        "timezone_source": _clean(envelope.get("timezone_source")),
        "evidence_id": _clean(envelope.get("evidence_id")),
        "model_id": _clean(envelope.get("model_id")),
        "prompt_sha256": _clean(envelope.get("prompt_sha256")),
        "response_sha256": _clean(envelope.get("response_sha256")),
        "confidence": _as_text(envelope.get("confidence")),
        "validator_outcome": result.outcome,
        "validator_reason": ";".join(result.reasons),
        "reviewer_status": "PENDING" if result.outcome == "ACCEPT" else "NOT_APPLICABLE",
        "created_at_utc": (
            created_at_utc or datetime.now(timezone.utc).isoformat(timespec="seconds")
        ).replace("+00:00", "Z"),
    }
    candidate_id = canonical_candidate_sha256(record)
    record["candidate_id"] = candidate_id
    record["record_hash"] = CsvStore.record_hash(record, _HASHED_COLUMNS)
    return {column: _as_text(record.get(column)) for column in _COLUMNS}


def append_candidates(store: CsvStore, records: Iterable[Mapping[str, Any]]) -> int:
    """Append candidates, refusing to rewrite a candidate_id with different content."""
    existing = store.read(_DATASET)
    by_id = {row.get("candidate_id", ""): row for row in existing}
    prepared = []
    for record in records:
        row = {column: _as_text(record.get(column)) for column in _COLUMNS}
        # Recompute the digest from the row's own fields so a caller cannot keep
        # a stale record_hash while changing a value under the same candidate_id.
        row["record_hash"] = CsvStore.record_hash(row, _HASHED_COLUMNS)
        prior = by_id.get(row["candidate_id"])
        if prior is not None:
            if prior.get("record_hash") != row["record_hash"]:
                raise ValueError(
                    f"Refusing to rewrite completion candidate {row['candidate_id']} with different content"
                )
            continue
        prepared.append(row)
    if not prepared:
        return len(existing)
    return store.append(_DATASET, prepared)


def write_candidate_artifact(records: Iterable[Mapping[str, Any]], output_dir: str | Path) -> Path:
    """Write a content-addressed candidate artifact; never overwrite different content."""
    rows = [{column: _as_text(record.get(column)) for column in _COLUMNS} for record in records]
    digest = canonical_sha256(rows)
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"completion_candidates_{digest[:16]}.json"
    payload = json.dumps({
        "candidates_version": CANDIDATES_VERSION,
        "candidate_count": len(rows),
        "candidates_sha256": digest,
        "candidates": rows,
    }, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists():
        existing = json.loads(path.read_text(encoding="utf-8"))
        if existing.get("candidates_sha256") != digest:
            raise FileExistsError(f"Refusing to overwrite a different candidate artifact: {path}")
        return path
    path.write_text(payload, encoding="utf-8")
    return path
