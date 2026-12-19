"""Explicit, fail-closed promotion boundary for quarantined observations."""
from __future__ import annotations

import hashlib
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from .activity_gate import ActivityGateError, require_records_activity
from .quarantine import registry_source_id


class PromotionError(ValueError):
    """Raised when a staged batch is incomplete, unauthorized, or conflicting."""


def validate_promotion_batch(
    records_by_dataset: Mapping[str, list[Mapping[str, Any]]],
    existing_by_dataset: Mapping[str, list[Mapping[str, Any]]],
    *,
    control_path: str | None = None,
) -> dict[str, Any]:
    """Validate provenance, authorization and natural-key conflicts before any write."""
    authorization_records: list[dict[str, str]] = []
    total = 0
    keys = {
        "competitions": ("competition_id",),
        "seasons": ("season_id",),
        "teams": ("team_id",),
        "fixtures": ("fixture_id",),
        "results": ("fixture_id",),
        "match_statistics": ("fixture_id", "team_id", "statistic"),
    }
    for dataset, records in records_by_dataset.items():
        if dataset not in keys:
            raise PromotionError(f"Unsupported canonical dataset: {dataset}")
        key_fields = keys[dataset]
        existing_by_key = {
            tuple(str(row.get(field, "") or "") for field in key_fields): row
            for row in existing_by_dataset.get(dataset, [])
        }
        seen: dict[tuple[str, ...], Mapping[str, Any]] = {}
        for index, record in enumerate(records):
            provider_id = record.get("source_id")
            if not isinstance(provider_id, str) or not provider_id:
                raise PromotionError(f"{dataset} record {index} is missing provider source_id")
            try:
                canonical_source_id = registry_source_id(provider_id)
            except ValueError as error:
                raise PromotionError(str(error)) from error
            if not record.get("source_url") or not record.get("retrieved_at_utc"):
                raise PromotionError(f"{dataset} record {index} is missing source URL or retrieval time")
            key = tuple(str(record.get(field, "") or "") for field in key_fields)
            if any(not part for part in key):
                raise PromotionError(f"{dataset} record {index} is missing natural key {key_fields}")
            if key in seen and dict(seen[key]) != dict(record):
                raise PromotionError(f"Conflicting duplicate in batch: {dataset} {key}")
            seen[key] = record
            previous = existing_by_key.get(key)
            if previous is not None and dict(previous) != dict(record):
                raise PromotionError(f"Canonical conflict; refusing overwrite: {dataset} {key}")
            authorization_records.append({"source_id": canonical_source_id})
            total += 1
    if not authorization_records:
        raise PromotionError("Cannot promote an empty batch")
    try:
        authorization = require_records_activity(
            authorization_records, "canonical_ingestion", control_path=control_path
        )
    except ActivityGateError as error:
        raise PromotionError(str(error)) from error
    return {
        "validated": True,
        "promotion_authorized": True,
        "record_count": total,
        "source_ids": authorization["source_ids"],
        "write_performed": False,
    }


def promote_staged_observations(
    envelopes: list[Mapping[str, Any]],
    store: Any,
    *,
    staging_root: str | Path,
    control_path: str | None = None,
    datasets: Iterable[str] | None = None,
    reuse_existing_entities: bool = False,
) -> dict[str, Any]:
    """Promote only after raw-evidence integrity, authorization and conflict checks."""
    root = Path(staging_root).resolve()
    records_by_dataset: dict[str, list[Mapping[str, Any]]] = {}
    for envelope in envelopes:
        raw_path = (root / str(envelope.get("raw_payload_path", ""))).resolve()
        if not raw_path.is_relative_to(root):
            raise PromotionError("Raw evidence path escapes the staging directory")
        try:
            raw_bytes = raw_path.read_bytes()
        except OSError as error:
            raise PromotionError(f"Raw evidence is unavailable: {raw_path}") from error
        if hashlib.sha256(raw_bytes).hexdigest() != envelope.get("payload_sha256"):
            raise PromotionError("Raw evidence SHA-256 does not match staged manifest")

        provider_id = envelope.get("provider_source_id")
        expected_registry_id = registry_source_id(provider_id) if isinstance(provider_id, str) else None
        if not expected_registry_id or envelope.get("registry_source_id") != expected_registry_id:
            raise PromotionError("Staged source identity is missing or does not match the explicit alias map")
        if envelope.get("qualification_status") != "UNVERIFIED_QUARANTINED":
            raise PromotionError("Staged observation has an unexpected qualification status")
        if envelope.get("canonical_ingestion") is not False:
            raise PromotionError("Staged observation must not claim prior canonical ingestion")
        if envelope.get("prediction_use_authorized") is not False:
            raise PromotionError("Staged observation must not claim prediction-use authorization")
        for dataset, records in envelope.get("normalized_records", {}).items():
            for record in records:
                if record.get("source_id") != provider_id:
                    raise PromotionError("Normalized record source_id does not match its staged envelope")
                if record.get("source_url") != envelope.get("source_url"):
                    raise PromotionError("Normalized record source URL does not match its staged envelope")
                if record.get("retrieved_at_utc") != envelope.get("retrieved_at_utc"):
                    raise PromotionError("Normalized record retrieval time does not match its staged envelope")
                if not str(record.get("parser_version", "")).strip():
                    raise PromotionError("Normalized record is missing parser version provenance")
            records_by_dataset.setdefault(dataset, []).extend(records)

    if datasets is not None:
        allowed = set(datasets)
        unknown = allowed - set(records_by_dataset)
        if unknown:
            raise PromotionError(f"Requested datasets are absent from the batch: {sorted(unknown)}")
        records_by_dataset = {
            dataset: records
            for dataset, records in records_by_dataset.items()
            if dataset in allowed
        }

    existing = {dataset: store.read(dataset) for dataset in records_by_dataset}
    if reuse_existing_entities:
        key_fields_for_reuse = {
            "competitions": ("competition_id",),
            "teams": ("team_id",),
            "results": ("fixture_id",),
        }
        content_fields_for_reuse = {
            "teams": ("name", "country"),
            "results": (
                "home_score",
                "away_score",
                "half_time_home_score",
                "half_time_away_score",
                "result_status",
            ),
        }
        for dataset, key_fields in key_fields_for_reuse.items():
            if dataset not in records_by_dataset:
                continue
            current = {
                tuple(str(row.get(field, "") or "") for field in key_fields): row
                for row in existing[dataset]
            }
            kept = []
            for record in records_by_dataset[dataset]:
                key = tuple(str(record.get(field, "") or "") for field in key_fields)
                previous = current.get(key)
                if previous is None:
                    kept.append(record)
                    continue
                for field in content_fields_for_reuse.get(dataset, ()):
                    if str(previous.get(field, "") or "") != str(record.get(field, "") or ""):
                        raise PromotionError(
                            f"Existing {dataset} {key} disagrees on {field}; refusing reuse"
                        )
                kept.append(previous)
            records_by_dataset[dataset] = kept

    decision = validate_promotion_batch(
        records_by_dataset, existing, control_path=control_path
    )
    key_fields = {
        "competitions": ("competition_id",),
        "seasons": ("season_id",),
        "teams": ("team_id",),
        "fixtures": ("fixture_id",),
        "results": ("fixture_id",),
        "match_statistics": ("fixture_id", "team_id", "statistic"),
    }
    # Build complete replacement snapshots before opening the storage transaction.
    replacement_sets: dict[str, list[Mapping[str, Any]]] = {}
    for dataset, records in records_by_dataset.items():
        merged = {
            tuple(str(row.get(field, "") or "") for field in key_fields[dataset]): row
            for row in existing[dataset]
        }
        for record in records:
            key = tuple(str(record.get(field, "") or "") for field in key_fields[dataset])
            merged[key] = {**merged.get(key, {}), **record}
        replacement_sets[dataset] = list(merged.values())

    # Downstream read-only adapters require these datasets to exist even when a
    # source has no observations for them. Preserve existing rows and create a
    # schema-only CSV when the dataset has never been populated.
    for dataset in ("results", "match_statistics"):
        if dataset not in replacement_sets:
            replacement_sets[dataset] = store.read(dataset)

    # The store stages all files and can recover an interrupted multi-file commit.
    store.write_many_atomic(replacement_sets)
    return {**decision, "write_performed": True, "transactional_write": True}
