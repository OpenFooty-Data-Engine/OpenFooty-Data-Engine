"""Registry of provider replacements that are screened but not activated."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "config" / "provider_candidates.json"
ACTIVE_STATUSES = {"PROBE_APPROVED"}


def load_provider_candidates(path: str | Path | None = None) -> dict[str, Any]:
    payload = json.loads(Path(path or DEFAULT_PATH).read_text(encoding="utf-8"))
    if payload.get("schema_version") != 1 or not isinstance(payload.get("candidates"), list):
        raise ValueError("Invalid provider candidate registry")
    seen: set[str] = set()
    for row in payload["candidates"]:
        if not isinstance(row, dict) or not str(row.get("provider_id") or "").strip():
            raise ValueError("Every provider candidate needs a provider_id")
        provider_id = str(row["provider_id"])
        if provider_id in seen:
            raise ValueError(f"Duplicate provider candidate: {provider_id}")
        seen.add(provider_id)
    return payload


def probe_approved(candidate: dict[str, Any]) -> bool:
    return (
        candidate.get("status") in ACTIVE_STATUSES
        and candidate.get("probe_approved") is True
        and candidate.get("canonical_ingestion") is False
    )


def candidate_summary(payload: dict[str, Any]) -> dict[str, Any]:
    candidates = payload.get("candidates", [])
    return {
        "count": len(candidates),
        "probe_approved": sorted(
            row["provider_id"] for row in candidates if probe_approved(row)
        ),
        "canonical_ingestion_enabled": sorted(
            row["provider_id"] for row in candidates if row.get("canonical_ingestion") is True
        ),
        "by_status": {
            status: sorted(
                row["provider_id"] for row in candidates if row.get("status") == status
            )
            for status in sorted({str(row.get("status")) for row in candidates})
        },
    }
