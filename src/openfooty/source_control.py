"""Central manual source switches and operation-level safety gates."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "source_controls.json"


class SourceControlError(RuntimeError):
    """Raised when a source is disabled or an operation is not permitted."""

    def __init__(self, message: str, *, status: str = "SOURCE_OPERATION_BLOCKED"):
        super().__init__(message)
        self.status = status


def require_source_enabled(
    source_id: str, *, path: str | Path | None = None
) -> None:
    """Fail closed before any provider request when its master switch is OFF."""
    state = source_status(source_id, path=path or CONFIG_PATH)
    if not state["enabled"]:
        raise SourceControlError(
            f"SKIPPED_SOURCE_SWITCH_OFF: {source_id} provider request was not sent.",
            status="SKIPPED_SOURCE_SWITCH_OFF",
        )


def load_source_controls(path: str | Path = CONFIG_PATH) -> dict[str, Any]:
    config_path = Path(path)
    payload = json.loads(config_path.read_text(encoding="utf-8"))
    if payload.get("schema_version") != 1 or not isinstance(payload.get("sources"), dict):
        raise ValueError(f"Invalid source controls file: {config_path}")
    return payload


def source_status(source_id: str, *, path: str | Path = CONFIG_PATH) -> dict[str, Any]:
    sources = load_source_controls(path)["sources"]
    if source_id not in sources:
        raise KeyError(f"Unknown source '{source_id}'. Known sources: {', '.join(sorted(sources))}")
    return {"source_id": source_id, **sources[source_id]}


def source_is_enabled(source_id: str, *, path: str | Path = CONFIG_PATH) -> bool:
    return bool(source_status(source_id, path=path)["enabled"])


def operation_is_allowed(
    source_id: str, operation: str, *, path: str | Path = CONFIG_PATH
) -> bool:
    state = source_status(source_id, path=path)
    return bool(state["enabled"] and operation in state.get("allowed_operations", []))


def require_source_operation(
    source_id: str, operation: str, *, path: str | Path = CONFIG_PATH
) -> None:
    state = source_status(source_id, path=path)
    if not state["enabled"]:
        raise SourceControlError(
            f"SKIPPED_SOURCE_SWITCH_OFF: {source_id} is OFF; {operation} was not run.",
            status="SKIPPED_SOURCE_SWITCH_OFF",
        )
    if operation not in state.get("allowed_operations", []):
        raise SourceControlError(
            f"Operation '{operation}' is not allowed for '{source_id}'. "
            f"Allowed: {', '.join(state.get('allowed_operations', [])) or 'none'}. "
            f"Rights status: {state.get('rights_status', 'UNSPECIFIED')}."
        )


def set_source_enabled(
    source_id: str, enabled: bool, *, path: str | Path = CONFIG_PATH
) -> dict[str, Any]:
    config_path = Path(path)
    payload = load_source_controls(config_path)
    if source_id not in payload["sources"]:
        raise KeyError(
            f"Unknown source '{source_id}'. Known sources: "
            f"{', '.join(sorted(payload['sources']))}"
        )
    payload["sources"][source_id]["enabled"] = bool(enabled)
    config_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return {"source_id": source_id, **payload["sources"][source_id]}
