"""Global/per-source switches plus lifecycle and data-readiness gates."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "source_controls.json"
NETWORK_OPERATIONS = {
    "discovery", "qualification", "collection", "quarantine_collection",
    "live_probe", "refresh", "download", "reconciliation",
}
SEPARATELY_APPROVED_OPERATIONS = {
    "redistribution", "public_release", "resale", "sublicensing",
}
MODEL_READINESS_OPERATIONS = {
    "training": "training",
    "evaluation": "training",
    "prediction": "prediction",
}
STATUS_ALLOWED_OPERATIONS = {
    "DISCOVERED": {"discovery", "qualification"},
    "ASSESSMENT_REQUIRED": {"discovery", "qualification"},
    "TECHNICAL_TEST_ONLY": {"discovery", "qualification"},
    "QUARANTINE_ONLY": {
        "discovery", "qualification", "quarantine_collection",
        "analytics", "reconciliation",
    },
    "COLLECTION_APPROVED": {
        "discovery", "qualification", "collection", "quarantine_collection",
        "analytics", "reconciliation", "refresh", "download",
    },
    "DOWNSTREAM_USE_APPROVED": {
        "discovery", "qualification", "collection", "quarantine_collection",
        "analytics", "reconciliation", "refresh", "download",
        "canonical_ingestion", "training", "evaluation", "prediction",
        "noncommercial_research",
    },
    "HELD": set(),
    "REJECTED": set(),
}
SUPPORTED_OPERATIONS = (
    set(NETWORK_OPERATIONS)
    | set(SEPARATELY_APPROVED_OPERATIONS)
    | {
        "canonical_ingestion", "training", "evaluation", "prediction",
        "analytics", "noncommercial_research",
    }
)
VALID_SOURCE_STATUSES = set(STATUS_ALLOWED_OPERATIONS)


class SourceControlError(RuntimeError):
    """Raised when a source is disabled or an operation is blocked."""

    def __init__(self, message: str, *, status: str = "SOURCE_OPERATION_BLOCKED"):
        super().__init__(message)
        self.status = status


def _config_path(path: str | Path | None = None) -> Path:
    """Resolve the configuration path at call time so tests and callers can override it."""
    return Path(path) if path is not None else CONFIG_PATH


def load_source_controls(path: str | Path | None = None) -> dict[str, Any]:
    config_path = _config_path(path)
    payload = json.loads(config_path.read_text(encoding="utf-8"))
    if payload.get("schema_version") != 1 or not isinstance(payload.get("sources"), dict):
        raise ValueError(f"Invalid source controls file: {config_path}")
    for source_id, source in payload["sources"].items():
        status = source.get("status")
        if status not in VALID_SOURCE_STATUSES:
            raise ValueError(
                f"Invalid or missing source status for '{source_id}': {status!r}. "
                f"Expected one of: {', '.join(sorted(VALID_SOURCE_STATUSES))}."
            )
        if not isinstance(source.get("approved_use_scope", ""), str):
            raise ValueError(f"Invalid approved_use_scope for source '{source_id}'.")
        readiness = source.get("model_readiness", {})
        if not isinstance(readiness, dict):
            raise ValueError(f"Invalid model_readiness for source '{source_id}'.")
        for field in ("training", "prediction"):
            if field in readiness and not isinstance(readiness[field], bool):
                raise ValueError(
                    f"model_readiness.{field} must be boolean for source '{source_id}'."
                )
        for field in ("canonical_ingestion_authorized", "redistribution_authorized"):
            if field in source and not isinstance(source[field], bool):
                raise ValueError(f"{field} must be boolean for source '{source_id}'.")
    payload.setdefault("global", {"enabled": True})
    if not isinstance(payload["global"], dict) or not isinstance(payload["global"].get("enabled", True), bool):
        raise ValueError(f"Invalid global source switch in: {config_path}")
    return payload


def global_source_is_enabled(*, path: str | Path | None = None) -> bool:
    return bool(load_source_controls(path).get("global", {}).get("enabled", True))


def set_global_source_enabled(enabled: bool, *, path: str | Path | None = None) -> dict[str, Any]:
    config_path = _config_path(path)
    payload = load_source_controls(config_path)
    payload.setdefault("global", {})["enabled"] = bool(enabled)
    config_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return dict(payload["global"])


def source_status(source_id: str, *, path: str | Path | None = None) -> dict[str, Any]:
    payload = load_source_controls(path)
    sources = payload["sources"]
    if source_id not in sources:
        raise KeyError(f"Unknown source '{source_id}'. Known sources: {', '.join(sorted(sources))}")
    source_enabled = bool(sources[source_id].get("enabled", False))
    global_enabled = bool(payload.get("global", {}).get("enabled", True))
    return {
        "source_id": source_id,
        **sources[source_id],
        "source_enabled": source_enabled,
        "global_enabled": global_enabled,
        "enabled": global_enabled and source_enabled,
    }


def source_is_enabled(source_id: str, *, path: str | Path | None = None) -> bool:
    return bool(source_status(source_id, path=path)["enabled"])


def _operation_block_reason(state: dict[str, Any], operation: str) -> str | None:
    status = state["status"]
    if operation not in SUPPORTED_OPERATIONS:
        return f"Unsupported source operation '{operation}'."
    if status in {"HELD", "REJECTED"}:
        return f"Source status {status} blocks all operations."
    if operation in NETWORK_OPERATIONS and not state["enabled"]:
        reason = "global master switch is OFF" if not state["global_enabled"] else "source switch is OFF"
        return f"SKIPPED_SOURCE_SWITCH_OFF: {state['source_id']} blocked because {reason}; no provider request was sent."
    if operation in SEPARATELY_APPROVED_OPERATIONS:
        if status != "DOWNSTREAM_USE_APPROVED" or state.get("redistribution_authorized") is not True:
            return (
                f"Operation '{operation}' requires DOWNSTREAM_USE_APPROVED status "
                "and an explicit redistribution_authorized=true decision."
            )
        return None
    allowed = STATUS_ALLOWED_OPERATIONS.get(status, set())
    if operation not in allowed:
        return f"Source status {status} does not permit operation '{operation}'."
    if operation == "canonical_ingestion" and state.get("canonical_ingestion_authorized") is not True:
        return (
            "Canonical ingestion requires an explicit canonical_ingestion_authorized=true "
            "decision in addition to DOWNSTREAM_USE_APPROVED status."
        )
    readiness_field = MODEL_READINESS_OPERATIONS.get(operation)
    if readiness_field is not None:
        readiness = state.get("model_readiness", {})
        if readiness.get(readiness_field) is not True:
            return (
                f"Operation '{operation}' is blocked because "
                f"model_readiness.{readiness_field} is not true."
            )
    return None


def operation_is_allowed(
    source_id: str, operation: str, *, path: str | Path | None = None
) -> bool:
    """Return whether the source status, switch and readiness flags permit an operation.

    Technical-test sources may be discovered/qualified only. Quarantine-only sources
    may be collected only into quarantine and used for offline quality analysis.
    Collection-approved sources are not automatically approved for canonical ingestion
    or model use. Training/evaluation/prediction require downstream approval and the
    corresponding model_readiness flag. Canonical ingestion and redistribution each
    require an additional explicit authorization flag.
    """
    state = source_status(source_id, path=path)
    return _operation_block_reason(state, operation) is None


def require_source_enabled(source_id: str, *, path: str | Path | None = None) -> None:
    state = source_status(source_id, path=path)
    if not state["enabled"]:
        reason = "global master switch is OFF" if not state["global_enabled"] else "source switch is OFF"
        raise SourceControlError(
            f"SKIPPED_SOURCE_SWITCH_OFF: {source_id} blocked because {reason}; "
            "no provider request was sent.",
            status="SKIPPED_SOURCE_SWITCH_OFF",
        )


def require_source_operation(
    source_id: str, operation: str, *, path: str | Path | None = None
) -> None:
    state = source_status(source_id, path=path)
    reason = _operation_block_reason(state, operation)
    if reason is None:
        return
    if reason.startswith("SKIPPED_SOURCE_SWITCH_OFF:"):
        raise SourceControlError(reason, status="SKIPPED_SOURCE_SWITCH_OFF")
    raise SourceControlError(reason, status="SOURCE_OPERATION_BLOCKED")


def set_source_enabled(
    source_id: str, enabled: bool, *, path: str | Path | None = None
) -> dict[str, Any]:
    config_path = _config_path(path)
    payload = load_source_controls(config_path)
    if source_id not in payload["sources"]:
        raise KeyError(f"Unknown source '{source_id}'. Known sources: {', '.join(sorted(payload['sources']))}")
    source = payload["sources"][source_id]
    if enabled and source.get("status") in {"DISCOVERED", "ASSESSMENT_REQUIRED", "HELD", "REJECTED"}:
        raise SourceControlError(
            f"Cannot enable source '{source_id}' while status is {source.get('status')}; "
            "complete source-specific rights, lineage and qualification review first.",
            status="SOURCE_OPERATION_BLOCKED",
        )
    source["enabled"] = bool(enabled)
    config_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return source_status(source_id, path=config_path)
