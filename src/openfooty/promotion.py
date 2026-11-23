"""Explicit, fail-closed promotion boundary for quarantined observations."""
from __future__ import annotations

from collections.abc import Mapping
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
    for dataset, records in records_by_dataset.items():
        existing = existing_by_dataset.get(dataset, [])
        keys = {
            "competitions": ("competition_id",),
            "seasons": ("season_id",),
            "teams": ("team_id",),
            "fixtures": ("fixture_id",),
            "results": ("fixture_id",),
        }
        if dataset not in keys:
            raise PromotionError(f"Unsupported canonical dataset: {dataset}")
        key_fields = keys[dataset]
        existing_by_key = {
            tuple(str(row.get(field, "") or "") for field in key_fields): row
            for row in existing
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
