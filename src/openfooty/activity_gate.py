"""Fail-closed source authorization for canonical and downstream data activities.

Call this preflight for every source represented in a batch before writing, exporting,
training, or otherwise consuming any records. It performs no I/O beyond reading the
source-control registry and never changes observations or provenance.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from .source_control import SourceControlError, require_source_operation

SUPPORTED_ACTIVITIES = {
    "canonical_ingestion",
    "training",
    "redistribution",
    "analytics",
    "prediction",
    "evaluation",
    "noncommercial_research",
}


class ActivityGateError(ValueError):
    """Raised when a record batch lacks complete, authorized source provenance."""


def _record_source_ids(record: Mapping[str, Any]) -> set[str]:
    """Collect only explicit source IDs from a record and its evidence references."""
    found: set[str] = set()
    source_id = record.get("source_id")
    if isinstance(source_id, str) and source_id.strip():
        found.add(source_id.strip())
    source_ids = record.get("source_ids")
    if isinstance(source_ids, list):
        found.update(x.strip() for x in source_ids if isinstance(x, str) and x.strip())
    evidence_refs = record.get("evidence_refs")
    if isinstance(evidence_refs, list):
        for evidence in evidence_refs:
            if isinstance(evidence, Mapping):
                nested = evidence.get("source_id")
                if isinstance(nested, str) and nested.strip():
                    found.add(nested.strip())
    return found


def require_records_activity(
    records: Iterable[Mapping[str, Any]],
    activity: str,
    *,
    control_path: str | None = None,
) -> dict[str, Any]:
    """Authorize every source contributing to a non-empty batch before side effects.

    Every record must identify at least one source directly or through explicit
    evidence references. Unknown sources and any denied source fail the whole
    preflight; callers must not partially write or consume the batch.
    """
    if activity not in SUPPORTED_ACTIVITIES:
        raise ActivityGateError(f"Unsupported source activity: {activity!r}")
    batch = list(records)
    if not batch:
        raise ActivityGateError("Cannot authorize an empty record batch.")
    all_sources: set[str] = set()
    for index, record in enumerate(batch):
        if not isinstance(record, Mapping):
            raise ActivityGateError(f"Record {index} is not a mapping with source provenance.")
        source_ids = _record_source_ids(record)
        if not source_ids:
            raise ActivityGateError(
                f"Record {index} has no explicit source_id, source_ids, or evidence_refs source_id."
            )
        all_sources.update(source_ids)

    # Complete all checks before returning authorization to a caller that may write.
    for source_id in sorted(all_sources):
        try:
            require_source_operation(source_id, activity, path=control_path)
        except (KeyError, SourceControlError, ValueError) as error:
            raise ActivityGateError(
                f"Activity '{activity}' blocked for source '{source_id}': {error}"
            ) from error

    return {
        "activity": activity,
        "authorized": True,
        "record_count": len(batch),
        "source_ids": sorted(all_sources),
    }
