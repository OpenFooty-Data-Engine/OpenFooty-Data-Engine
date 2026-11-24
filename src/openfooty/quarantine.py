"""Immutable source-specific staging for raw and normalized observations."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .source_control import require_source_operation, source_permission_snapshot


SOURCE_REGISTRY_IDS = {"openfootball_football_json": "openfootball"}


def registry_source_id(provider_source_id: str) -> str:
    """Map only explicitly registered adapter IDs; never infer source identity."""
    try:
        return SOURCE_REGISTRY_IDS[provider_source_id]
    except KeyError as error:
        raise ValueError(f"Unmapped provider source ID: {provider_source_id}") from error


class QuarantineStore:
    """Persist exact source bytes and a provenance-rich normalized observation envelope."""

    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.raw_dir = self.root / "raw"
        self.observation_dir = self.root / "observations"

    def retain(
        self,
        *,
        provider_source_id: str,
        source_url: str,
        retrieved_at_utc: str,
        competition_id: str,
        season_id: str,
        raw_payload: bytes,
        normalized_records: dict[str, list[dict[str, Any]]],
        control_path: str | Path | None = None,
    ) -> dict[str, Any]:
        if not raw_payload:
            raise ValueError("Raw source payload must not be empty")
        if not source_url.startswith("https://"):
            raise ValueError("Source URL must be HTTPS")
        if not retrieved_at_utc.endswith("Z"):
            raise ValueError("Retrieval timestamp must be UTC with a Z suffix")
        registry_id = registry_source_id(provider_source_id)
        require_source_operation(registry_id, "quarantine_retention", path=control_path)
        digest = hashlib.sha256(raw_payload).hexdigest()
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.observation_dir.mkdir(parents=True, exist_ok=True)
        raw_path = self.raw_dir / f"{digest}.json"
        if raw_path.exists() and raw_path.read_bytes() != raw_payload:
            raise ValueError("SHA-256 path collision with different raw bytes")
        if not raw_path.exists():
            raw_path.write_bytes(raw_payload)
        envelope = {
            "provider_source_id": provider_source_id,
            "registry_source_id": registry_id,
            "source_url": source_url,
            "retrieved_at_utc": retrieved_at_utc,
            "source_permissions": source_permission_snapshot(registry_id, path=control_path),
            "payload_sha256": digest,
            "competition_id": competition_id,
            "season_id": season_id,
            "qualification_status": "UNVERIFIED_QUARANTINED",
            "canonical_ingestion": False,
            "prediction_use_authorized": False,
            "raw_payload_path": str(raw_path.relative_to(self.root)),
            "normalized_records": normalized_records,
        }
        observation_id = hashlib.sha256(
            f"{digest}|{retrieved_at_utc}|{source_url}".encode("utf-8")
        ).hexdigest()
        observation_path = self.observation_dir / f"{observation_id}.json"
        serialized = json.dumps(envelope, indent=2, sort_keys=True) + "\n"
        if observation_path.exists():
            existing = observation_path.read_text(encoding="utf-8")
            if existing != serialized:
                raise ValueError("Existing observation envelope differs for identical payload hash")
        else:
            observation_path.write_text(serialized, encoding="utf-8")
        return envelope
