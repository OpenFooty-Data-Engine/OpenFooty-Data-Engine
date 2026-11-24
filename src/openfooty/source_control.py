"""Global and per-source manual switches with operation-level safety gates."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "source_controls.json"
STATUS_OPERATION_ALLOWLIST = {
    "DISCOVERED": {"discovery"},
    "ASSESSMENT_REQUIRED": {"discovery", "qualification", "permission_followup"},
    "TECHNICAL_TEST_ONLY": {"qualification"},
    "QUARANTINE_ONLY": {"qualification", "quarantine_collection", "training", "prediction"},
    "COLLECTION_APPROVED": {"qualification", "collection", "quarantine_collection", "training", "prediction"},
    "DOWNSTREAM_USE_APPROVED": {
        "qualification", "collection", "quarantine_collection", "canonical_ingestion",
        "noncommercial_research", "redistribution", "analytics", "training", "prediction",
    },
    "HELD": set(),
    "REJECTED": set(),
}
MODEL_OPERATIONS = {"training", "prediction"}
DOWNSTREAM_OPERATIONS = {
    "canonical_ingestion", "noncommercial_research", "redistribution", "analytics",
}
VALID_SOURCE_STATUSES = {
    "DISCOVERED", "ASSESSMENT_REQUIRED", "TECHNICAL_TEST_ONLY", "QUARANTINE_ONLY",
    "COLLECTION_APPROVED", "DOWNSTREAM_USE_APPROVED", "HELD", "REJECTED",
}


class SourceControlError(RuntimeError):
    """Raised when a source is disabled or an operation is not permitted."""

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


def operation_is_allowed(
    source_id: str, operation: str, *, path: str | Path | None = None
) -> bool:
    state = source_status(source_id, path=path)
    return bool(
        state["enabled"]
        and operation in state.get("allowed_operations", [])
        and operation in STATUS_OPERATION_ALLOWLIST[state["status"]]
        and (operation not in DOWNSTREAM_OPERATIONS or state["status"] == "DOWNSTREAM_USE_APPROVED")
        and (operation not in MODEL_OPERATIONS or state.get("model_readiness", {}).get(operation) is True)
    )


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
    if not state["enabled"]:
        reason = "global master switch is OFF" if not state["global_enabled"] else "source switch is OFF"
        raise SourceControlError(
            f"SKIPPED_SOURCE_SWITCH_OFF: {source_id} blocked because {reason}; "
            f"{operation} was not run.",
            status="SKIPPED_SOURCE_SWITCH_OFF",
        )
    if operation not in STATUS_OPERATION_ALLOWLIST[state["status"]]:
        raise SourceControlError(
            f"Source '{source_id}' status '{state['status']}' does not permit operation '{operation}' (not allowed by source status)."
        )
    if operation in DOWNSTREAM_OPERATIONS and state["status"] != "DOWNSTREAM_USE_APPROVED":
        raise SourceControlError(
            f"Downstream operation '{operation}' requires DOWNSTREAM_USE_APPROVED status."
        )
    if operation not in state.get("allowed_operations", []):
        raise SourceControlError(
            f"Operation '{operation}' is not allowed for '{source_id}'. "
            f"Allowed: {', '.join(state.get('allowed_operations', [])) or 'none'}. "
            f"Rights status: {state.get('rights_status', 'UNSPECIFIED')}."
        )

    if operation in MODEL_OPERATIONS and state.get("model_readiness", {}).get(operation) is not True:
        raise SourceControlError(
            f"Model operation '{operation}' requires model_readiness.{operation}=true after the Model Data Readiness Gate passes."
        )


def set_source_enabled(
    source_id: str, enabled: bool, *, path: str | Path | None = None
) -> dict[str, Any]:
    config_path = _config_path(path)
    payload = load_source_controls(config_path)
    if source_id not in payload["sources"]:
        raise KeyError(f"Unknown source '{source_id}'. Known sources: {', '.join(sorted(payload['sources']))}")
    payload["sources"][source_id]["enabled"] = bool(enabled)
    config_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return source_status(source_id, path=config_path)
