"""Manual source switches, blanket public-access policy and model-readiness safeguards."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "source_controls.json"
DISCOVERY_OPERATIONS = {"discovery", "qualification", "permission_followup"}
PRIVATE_OPERATIONS = {
    "collection", "quarantine_collection", "reconciliation", "canonical_ingestion",
    "noncommercial_research", "analytics", "evaluation", "backtesting", "calibration",
    "training", "prediction",
}
MODEL_OPERATIONS = {"training", "prediction"}
SEPARATELY_APPROVED_OPERATIONS = {"redistribution", "public_release", "resale", "sublicensing"}
SUPPORTED_OPERATIONS = DISCOVERY_OPERATIONS | PRIVATE_OPERATIONS | SEPARATELY_APPROVED_OPERATIONS
VALID_SOURCE_STATUSES = {
    "DISCOVERED", "ASSESSMENT_REQUIRED", "TECHNICAL_TEST_ONLY", "QUARANTINE_ONLY",
    "COLLECTION_APPROVED", "DOWNSTREAM_USE_APPROVED", "HELD", "REJECTED",
}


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
        if not isinstance(source.get("public_access_verified"), bool):
            raise ValueError(
                f"Invalid or missing public_access_verified for source '{source_id}'."
            )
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
    """Apply blanket private-use permission only to verified public sources.

    There is no per-source operation allowlist and lifecycle labels do not gate
    private use. Public access is a factual source-level condition; model readiness
    is a separate data-quality gate; public redistribution remains separate.
    """
    state = source_status(source_id, path=path)
    if not state["enabled"] or operation not in SUPPORTED_OPERATIONS:
        return False
    if operation in PRIVATE_OPERATIONS and state.get("public_access_verified") is not True:
        return False
    if operation in SEPARATELY_APPROVED_OPERATIONS and state["status"] != "DOWNSTREAM_USE_APPROVED":
        return False
    if operation in MODEL_OPERATIONS and state.get("model_readiness", {}).get(operation) is not True:
        return False
    return True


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
    if operation not in SUPPORTED_OPERATIONS:
        raise SourceControlError(
            f"Unsupported source operation '{operation}'.",
            status="UNSUPPORTED_SOURCE_OPERATION",
        )
    if operation in PRIVATE_OPERATIONS and state.get("public_access_verified") is not True:
        raise SourceControlError(
            f"SKIPPED_PUBLIC_ACCESS_UNVERIFIED: {source_id} is not verified as publicly accessible; "
            "the blanket private-use policy does not apply and no provider request was sent.",
            status="SKIPPED_PUBLIC_ACCESS_UNVERIFIED",
        )
    if operation in SEPARATELY_APPROVED_OPERATIONS and state["status"] != "DOWNSTREAM_USE_APPROVED":
        raise SourceControlError(
            f"Operation '{operation}' is a separate public-redistribution decision and is not enabled."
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
