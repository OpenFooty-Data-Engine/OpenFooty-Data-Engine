"""Import a completed AI package into completion candidates, never canonical data."""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from ..completion_candidates import append_candidates, build_candidate_record
from ..completion_evidence import ValidationResult, validate_candidate
from ..completion_queue import canonical_sha256
from .package import PackageError, read_package
from .template_factory import clean, escape_cell, formula_unsafe

IMPORT_VERSION = "ande-csv-import-v1"


def _utc(value: str | None) -> str:
    if value is None:
        return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise PackageError("timestamp must be timezone-aware")
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _envelope(
    requested: Mapping[str, str],
    value: str,
    evidence: Mapping[str, str],
    batch_id: str,
    row: Mapping[str, str],
    abstain_reason: str = "",
) -> dict[str, Any]:
    """Build the evidence envelope from engine data, not from submission fields."""
    return {
        "dataset": requested["dataset"],
        "entity_key": requested["entity_key"],
        "field_name": requested["field_name"],
        "proposed_value": value,
        "source_url": clean(evidence.get("url")),
        "quoted_evidence": clean(evidence.get("quote")),
        "retrieved_at_utc": clean(evidence.get("retrieved_at_utc")),
        "confidence": 0.9,
        "model_id": "external_csv",
        "prompt_sha256": canonical_sha256({
            "batch_id": batch_id,
            "entity_key": requested["entity_key"],
            "field_name": requested["field_name"],
        }),
        "response_sha256": canonical_sha256(dict(row)),
        "submission_source": "external_csv",
        "evidence_id": clean(evidence.get("evidence_id")),
        "current_state": clean(requested.get("state")),
        "current_value": clean(requested.get("current_value")),
        "abstain_reason": abstain_reason,
    }


def _reject(requested: Mapping[str, str], reason: str) -> dict[str, Any]:
    return build_candidate_record(requested, {}, ValidationResult("REJECT", (reason,)))


def _write_immutable(path: Path, payload: Mapping[str, Any]) -> None:
    body = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists():
        if path.read_text(encoding="utf-8") != body:
            raise FileExistsError(f"Refusing to overwrite a different import record: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")


def import_submission(
    package_path: str | Path,
    store: Any,
    *,
    output_dir: str | Path,
    now_utc: str | None = None,
) -> dict[str, Any]:
    """Validate a returned batch and append its rows as completion candidates."""
    package = read_package(package_path)
    manifest = package["manifest"]
    fingerprint = package["fingerprint"]
    batch_id = clean(manifest.get("batch_id"))

    ledger_dir = Path(output_dir) / "ande_batch_imports"
    ledger_path = ledger_dir / f"{fingerprint[:32]}.json"
    if ledger_path.exists():
        existing = json.loads(ledger_path.read_text(encoding="utf-8"))
        return {
            "status": "ALREADY_IMPORTED",
            "batch_id": existing.get("batch_id", batch_id),
            "fingerprint": fingerprint,
            "outcomes": existing.get("outcomes", {}),
            "candidate_rows": existing.get("candidate_rows", 0),
            "canonical_touched": False,
        }

    requested = {
        (row["dataset"], row["entity_key"], row["field_name"]): row
        for row in manifest["requested"]
    }
    evidence = {
        (row["dataset"], row["entity_key"], row["field_name"], row["evidence_id"]): row
        for row in package["evidence"]
    }

    records: list[dict[str, Any]] = []
    outcomes: Counter[str] = Counter()
    unresolved = 0
    seen: set[tuple[str, str, str]] = set()

    for name, rows in package["datasets"].items():
        dataset = name[: -len(".csv")]
        for row in rows:
            entity_key = row["entity_key"]
            field_name = row["field_name"]
            key = (dataset, entity_key, field_name)
            requested_row = requested.get(key)
            if requested_row is None:
                records.append(_reject({
                    "dataset": dataset,
                    "entity_key": entity_key,
                    "field_name": field_name,
                    "state": "",
                    "current_value": "",
                }, "identity is not requested in this batch"))
                outcomes["REJECT"] += 1
                continue
            if key in seen:
                records.append(_reject(requested_row, "duplicate row for the same entity and field"))
                outcomes["REJECT"] += 1
                continue
            seen.add(key)

            value = clean(row["proposed_value"])
            # Provider text reaches validator_reason, so neutralize formula
            # prefixes before it is stored in the candidate CSV.
            abstain_reason = escape_cell(clean(row["abstain_reason"]))
            if not value:
                if abstain_reason:
                    envelope = _envelope(
                        requested_row, "", {}, batch_id, row, abstain_reason,
                    )
                    result = ValidationResult("ABSTAIN", (abstain_reason,), envelope)
                    records.append(build_candidate_record(requested_row, envelope, result))
                    outcomes["ABSTAIN"] += 1
                else:
                    unresolved += 1
                continue

            if formula_unsafe(value):
                records.append(_reject(
                    requested_row,
                    "proposed_value must not start with a spreadsheet formula character",
                ))
                outcomes["REJECT"] += 1
                continue

            evidence_id = clean(row["evidence_id"])
            if not evidence_id:
                records.append(_reject(requested_row, "evidence_id is required for a factual value"))
                outcomes["REJECT"] += 1
                continue
            evidence_row = evidence.get((dataset, entity_key, field_name, evidence_id))
            if evidence_row is None:
                records.append(_reject(
                    requested_row, "evidence_id is not in the batch evidence bundle",
                ))
                outcomes["REJECT"] += 1
                continue

            envelope = _envelope(requested_row, value, evidence_row, batch_id, row)
            result = validate_candidate(
                envelope,
                contradicts_observation=clean(requested_row.get("state")) == "CONFLICTING",
            )
            records.append(build_candidate_record(requested_row, envelope, result))
            outcomes[result.outcome] += 1

    candidate_rows = append_candidates(store, records)
    report = {
        "import_version": IMPORT_VERSION,
        "status": "IMPORTED",
        "batch_id": batch_id,
        "fingerprint": fingerprint,
        "generated_at_utc": _utc(now_utc),
        "outcomes": dict(sorted(outcomes.items())),
        "unresolved": unresolved,
        "candidate_rows": candidate_rows,
        "canonical_touched": False,
    }
    _write_immutable(ledger_path, report)
    return report
