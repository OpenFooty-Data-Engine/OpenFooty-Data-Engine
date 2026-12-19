"""Source switches plus ADP-08 public-access authorization for project sources.

Rights, terms and activity flags are provenance metadata. They do not create a
second permission gate once a source has recorded public-access evidence or an
owner authorization. Technical switches, explicit exclusions, credentials and
record-level quality checks remain enforceable.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "source_controls.json"

NETWORK_OPERATIONS = {
    "discovery", "qualification", "technical_evaluation", "collection",
    "quarantine_collection", "live_probe", "refresh", "download", "reconciliation", "future_fixture_discovery",
}
OPERATION_PERMISSION_KEYS = {
    "discovery": "discovery",
    "local_audit": "technical_evaluation",
    "qualification": "technical_evaluation",
    "technical_evaluation": "technical_evaluation",
    "collection": "collection_retention",
    "quarantine_collection": "quarantine_retention",
    "quarantine_retention": "quarantine_retention",
    "live_probe": "technical_evaluation",
    "refresh": "collection_retention",
    "download": "collection_retention",
    "reconciliation": "technical_evaluation",
    "future_fixture_discovery": "collection_retention",
    "canonical_ingestion": "canonical_ingestion",
    "analytics": "analytics",
    "noncommercial_research": "analytics",
    "evaluation": "evaluation",
    "training": "training",
    "prediction": "prediction",
    "redistribution": "redistribution",
    "public_release": "redistribution",
    "resale": "redistribution",
    "sublicensing": "redistribution",
    "commercial_use": "commercial_use",
}
COLLECTION_STATUSES = {"COLLECTION_APPROVED", "DOWNSTREAM_USE_APPROVED"}
QUARANTINE_STATUSES = {
    "QUARANTINE_ONLY", "COLLECTION_APPROVED", "DOWNSTREAM_USE_APPROVED",
}
DOWNSTREAM_STATUSES = {"DOWNSTREAM_USE_APPROVED"}
PRIVATE_ACCESS_OPERATIONS = set(OPERATION_PERMISSION_KEYS) - {"redistribution", "public_release", "resale", "sublicensing", "commercial_use"}
PUBLIC_USE_APPROVAL_KEYS = {
    "redistribution": "redistribution",
    "public_release": "redistribution",
    "resale": "redistribution",
    "sublicensing": "redistribution",
    "commercial_use": "commercial_use",
}
TECHNICAL_STATUSES = {
    "TECHNICAL_TEST_ONLY", "QUARANTINE_ONLY", "COLLECTION_APPROVED", "DOWNSTREAM_USE_APPROVED",
}
VALID_SOURCE_STATUSES = {
    "DISCOVERED", "ASSESSMENT_REQUIRED", "TECHNICAL_TEST_ONLY", "QUARANTINE_ONLY",
    "COLLECTION_APPROVED", "DOWNSTREAM_USE_APPROVED", "HELD", "REJECTED",
}
REQUIRED_ACTIVITY_PERMISSIONS = {
    "discovery", "technical_evaluation", "quarantine_retention", "collection_retention",
    "canonical_ingestion", "analytics", "training", "evaluation", "prediction",
    "redistribution", "commercial_use",
}


class SourceControlError(RuntimeError):
    """Raised when retrieval is switched off or an operation is outside project policy."""

    def __init__(self, message: str, *, status: str = "SOURCE_ACTIVITY_NOT_APPROVED"):
        super().__init__(message)
        self.status = status


def _config_path(path: str | Path | None = None) -> Path:
    """Resolve the configuration path at call time so tests and callers can override it."""
    return Path(path) if path is not None else CONFIG_PATH


def load_source_controls(path: str | Path | None = None) -> dict[str, Any]:
    config_path = _config_path(path)
    payload = json.loads(config_path.read_text(encoding="utf-8"))
    if payload.get("schema_version") != 2 or not isinstance(payload.get("sources"), dict):
        raise ValueError(f"Invalid source controls v2 file: {config_path}")
    for source_id, source in payload["sources"].items():
        status = source.get("status")
        if status not in VALID_SOURCE_STATUSES:
            raise ValueError(
                f"Invalid or missing source status for '{source_id}': {status!r}. "
                f"Expected one of: {', '.join(sorted(VALID_SOURCE_STATUSES))}."
            )
        if not isinstance(source.get("enabled"), bool):
            raise ValueError(f"Source switch for '{source_id}' must be a boolean.")
        if not isinstance(source.get("rights_status"), str) or not source["rights_status"].strip():
            raise ValueError(f"Invalid rights_status for source '{source_id}'.")
        if not isinstance(source.get("approved_use_scope"), str) or not source["approved_use_scope"].strip():
            raise ValueError(f"Invalid approved_use_scope for source '{source_id}'.")
        permissions = source.get("activity_permissions")
        if not isinstance(permissions, dict) or set(permissions) != REQUIRED_ACTIVITY_PERMISSIONS:
            raise ValueError(
                f"Source '{source_id}' must declare exactly these activity permissions: "
                f"{', '.join(sorted(REQUIRED_ACTIVITY_PERMISSIONS))}."
            )
        if any(not isinstance(value, bool) for value in permissions.values()):
            raise ValueError(f"Activity permissions for source '{source_id}' must all be booleans.")
        if "owner_authorized_use" in source and not isinstance(source["owner_authorized_use"], bool):
            raise ValueError(f"owner_authorized_use for source '{source_id}' must be a boolean.")
        excluded = source.get("excluded_operations", [])
        if not isinstance(excluded, list) or any(
            not isinstance(item, str) or item not in OPERATION_PERMISSION_KEYS for item in excluded
        ):
            raise ValueError(f"Invalid excluded_operations for source '{source_id}'.")
        readiness = source.get("model_readiness")
        if (
            not isinstance(readiness, dict)
            or set(readiness) != {"training", "prediction"}
            or any(not isinstance(readiness[key], bool) for key in ("training", "prediction"))
        ):
            raise ValueError(f"Invalid model_readiness flags for source '{source_id}'.")
    payload.setdefault("global", {"enabled": True})
    if not isinstance(payload["global"], dict) or not isinstance(payload["global"].get("enabled", True), bool):
        raise ValueError(f"Invalid global source switch in: {config_path}")
    owner_public_use = payload.setdefault(
        "project_owner_public_use_authorization",
        {"authorized": False, "authorization_date": None, "scope": ""},
    )
    if (
        not isinstance(owner_public_use, dict)
        or not isinstance(owner_public_use.get("authorized", False), bool)
        or not isinstance(owner_public_use.get("scope", ""), str)
    ):
        raise ValueError(f"Invalid project-owner public-use authorization in: {config_path}")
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
        "project_owner_public_use_authorization": payload.get(
            "project_owner_public_use_authorization", {"authorized": False}
        ),
    }


def source_is_enabled(source_id: str, *, path: str | Path | None = None) -> bool:
    return bool(source_status(source_id, path=path)["enabled"])


def _is_project_authorized(state: dict[str, Any]) -> bool:
    public_evidence = state.get("source_register", {}).get("public_access_evidence", [])
    publicly_accessible = (
        isinstance(public_evidence, list)
        and any(isinstance(item, str) and item.strip() for item in public_evidence)
    )
    return publicly_accessible or state.get("owner_authorized_use") is True


def _has_public_access_evidence(state: dict[str, Any]) -> bool:
    evidence = state.get("source_register", {}).get("public_access_evidence", [])
    return isinstance(evidence, list) and any(
        isinstance(item, str) and item.strip() for item in evidence
    )


def _project_owner_public_use_is_authorized(state: dict[str, Any]) -> bool:
    authorization = state.get("project_owner_public_use_authorization", {})
    return authorization.get("authorized") is True and _has_public_access_evidence(state)


def _operation_block(state: dict[str, Any], operation: str) -> tuple[str, str] | None:
    permission_key = OPERATION_PERMISSION_KEYS.get(operation)
    if permission_key is None:
        return ("SOURCE_OPERATION_UNSUPPORTED", f"Unsupported source operation '{operation}'.")
    if operation in state.get("excluded_operations", []):
        return (
            "SOURCE_OPERATION_EXCLUDED",
            f"{state['source_id']} explicitly excludes '{operation}' under its recorded data scope/technical qualification.",
        )
    if operation in NETWORK_OPERATIONS and not state["enabled"]:
        reason = "global master switch is OFF" if not state["global_enabled"] else "source switch is OFF"
        return (
            "SKIPPED_SOURCE_SWITCH_OFF",
            f"{state['source_id']} blocked because {reason}; {operation} was not run.",
        )
    # The project owner has explicitly authorized public and commercial use of
    # publicly accessible source material. This project-level authorization is
    # scoped by recorded public-access evidence; technical exclusions and source
    # switches are evaluated before this point and remain enforceable.
    public_use_key = PUBLIC_USE_APPROVAL_KEYS.get(operation)
    if public_use_key is not None:
        approvals = state.get("public_use_approvals", {})
        if (
            approvals.get(public_use_key) is True
            or _project_owner_public_use_is_authorized(state)
        ):
            return None
        return (
            "PUBLIC_USE_APPROVAL_REQUIRED",
            f"{state['source_id']} has no project-owner public-use authorization or explicit source approval for '{operation}'.",
        )
    if operation in PRIVATE_ACCESS_OPERATIONS and _is_project_authorized(state):
        return None
    if state["activity_permissions"].get(permission_key) is not True:
        return (
            "SOURCE_ACTIVITY_NOT_APPROVED",
            f"{state['source_id']} is not approved for '{operation}'. "
            f"No qualifying public-access evidence or explicit '{permission_key}' permission exists.",
        )
    status = state["status"]
    if operation in {"local_audit", "qualification", "technical_evaluation", "live_probe", "reconciliation"} and status not in TECHNICAL_STATUSES:
        return (
            "SOURCE_STATUS_NOT_APPROVED",
            f"{state['source_id']} status {status} does not permit technical evaluation.",
        )
    if operation in {"collection", "refresh", "download"} and status not in COLLECTION_STATUSES:
        return (
            "SOURCE_STATUS_NOT_APPROVED",
            f"{state['source_id']} status {status} does not permit production collection/retention.",
        )
    if operation in {"quarantine_collection", "quarantine_retention"} and status not in QUARANTINE_STATUSES:
        return (
            "SOURCE_STATUS_NOT_APPROVED",
            f"{state['source_id']} status {status} does not permit quarantine retention.",
        )
    if operation in {
        "canonical_ingestion", "analytics", "noncommercial_research",
        "evaluation", "training", "prediction", "redistribution",
        "public_release", "resale", "sublicensing", "commercial_use",
    } and status not in DOWNSTREAM_STATUSES:
        return (
            "SOURCE_STATUS_NOT_APPROVED",
            f"{state['source_id']} status {status} does not permit downstream use.",
        )
    return None


def operation_is_allowed(
    source_id: str, operation: str, *, path: str | Path | None = None
) -> bool:
    """Apply the owner public-visibility rule; network switches and technical quality gates remain separate."""
    state = source_status(source_id, path=path)
    return _operation_block(state, operation) is None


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
    blocked = _operation_block(state, operation)
    if blocked is not None:
        status, message = blocked
        raise SourceControlError(f"{status}: {message}", status=status)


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


def source_permission_snapshot(source_id: str, *, path: str | Path | None = None) -> dict[str, Any]:
    """Return a truthful source-specific permission snapshot for audit/collection reports."""
    state = source_status(source_id, path=path)
    permissions = dict(state["activity_permissions"])
    project_authorized = _is_project_authorized(state)
    if project_authorized:
        private_keys = REQUIRED_ACTIVITY_PERMISSIONS - {"redistribution", "commercial_use"}
        permissions.update({key: True for key in private_keys})
    approvals = state.get("public_use_approvals", {})
    project_public_use = _project_owner_public_use_is_authorized(state)
    permissions["redistribution"] = (
        approvals.get("redistribution") is True or project_public_use
    )
    permissions["commercial_use"] = (
        approvals.get("commercial_use") is True or project_public_use
    )
    for operation in state.get("excluded_operations", []):
        permission_key = OPERATION_PERMISSION_KEYS.get(operation)
        if permission_key is not None:
            permissions[permission_key] = False
    return {
        "source_id": source_id,
        "source_enabled": state["source_enabled"],
        "global_enabled": state["global_enabled"],
        "status": state["status"],
        "rights_status": state["rights_status"],
        "approved_use_scope": state["approved_use_scope"],
        "activity_permissions": permissions,
        "owner_authorized_use": state.get("owner_authorized_use", False),
        "project_owner_public_use_authorization": dict(
            state.get("project_owner_public_use_authorization", {"authorized": False})
        ),
        "public_access_evidence_present": _has_public_access_evidence(state),
        "excluded_operations": list(state.get("excluded_operations", [])),
        "model_readiness": dict(state["model_readiness"]),
    }
