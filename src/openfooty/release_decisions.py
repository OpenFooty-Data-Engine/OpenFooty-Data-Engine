"""Hash-pinned release decisions and fail-closed release gates.

A gate opens only when its own record is explicitly enabled and the decision it
depends on is approved. Missing, malformed or pending values never open a gate.
"""
from __future__ import annotations

import hashlib
import json
import math
from datetime import date, datetime
from pathlib import Path
from typing import Any, Mapping

DECISION_VERSION = "openfooty-release-decisions-v1"
RELEASE_GATES = (
    "production_crosswalk_activation",
    "canonical_identity_promotion",
    "prediction_on_unresolved_identity",
    "scheduled_live_completion",
    "production_cutover",
)
REQUIRED_THRESHOLD_KEYS = (
    "min_observations",
    "min_competitions",
    "min_verified_fields",
    "min_missing_field_recovery_rate",
    "min_evidence_verification_rate",
    "max_incorrect_completion_rate",
    "max_canonical_identity_conflict_rate",
    "max_requests_per_completed_fixture",
    "max_completion_latency_seconds",
    "min_provider_disagreement_resolution_rate",
)
COUNT_THRESHOLD_KEYS = frozenset({"min_observations", "min_competitions", "min_verified_fields"})
_DEFAULT_PATH = Path(__file__).resolve().parents[2] / "config" / "release_decisions.v1.json"
_DEFAULT_PIN = Path(__file__).resolve().parents[2] / "config" / "release_decisions.v1.pin.json"


class ReleaseDecisionError(ValueError):
    """The decision record is missing, malformed or not hash-pinned."""


class ReleaseGateClosed(ReleaseDecisionError):
    """A release gate is closed and the requested action must not proceed."""

    def __init__(self, gate: str, reason: str):
        self.gate = gate
        self.reason = reason
        super().__init__(f"{gate} is closed: {reason}")


def canonical_sha256(payload: Any) -> str:
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _read_json(path: Path, label: str) -> dict[str, Any]:
    if not path.is_file():
        raise ReleaseDecisionError(f"{label} is missing: {path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ReleaseDecisionError(f"{label} is not valid JSON: {path}") from error
    if not isinstance(payload, dict):
        raise ReleaseDecisionError(f"{label} must be a JSON object: {path}")
    return payload


def load_release_decisions(
    path: str | Path | None = None,
    *,
    pin_path: str | Path | None = None,
) -> dict[str, Any]:
    """Load and verify the decision record against its SHA-256 pin."""
    policy_path = Path(path) if path is not None else _DEFAULT_PATH
    pin = _read_json(Path(pin_path) if pin_path is not None else _DEFAULT_PIN, "release decision pin")
    policy = _read_json(policy_path, "release decision record")
    if policy.get("policy_version") != DECISION_VERSION:
        raise ReleaseDecisionError(f"policy_version must be {DECISION_VERSION!r}")
    body = {key: value for key, value in policy.items() if key != "policy_sha256"}
    expected = str(pin.get("sha256") or "")
    actual = canonical_sha256(body)
    if expected != actual:
        raise ReleaseDecisionError(
            "release decision record does not match its pin; approve the change and re-pin it"
        )
    return policy


def _status(policy: Mapping[str, Any], key: str) -> str:
    decision = policy.get(key)
    if not isinstance(decision, Mapping):
        return "MISSING"
    return str(decision.get("status") or "MISSING").upper()


def _approved_by(decision: Any) -> bool:
    return isinstance(decision, Mapping) and bool(str(decision.get("approved_by") or "").strip())


def _report_hash_valid(report: Mapping[str, Any]) -> bool:
    digest = report.get("report_sha256")
    if not isinstance(digest, str) or len(digest) != 64:
        return False
    body = {key: value for key, value in report.items() if key != "report_sha256"}
    return canonical_sha256(body) == digest


def _period_valid(period: Any) -> bool:
    if not isinstance(period, Mapping):
        return False
    try:
        start = date.fromisoformat(str(period.get("start") or ""))
        end = date.fromisoformat(str(period.get("end") or ""))
    except ValueError:
        return False
    return start <= end


def _threshold_record_valid(record: Any) -> bool:
    if not isinstance(record, Mapping):
        return False
    if str(record.get("status") or "").upper() != "APPROVED":
        return False
    if not _approved_by(record) or not approved_at(record.get("approved_at_utc")):
        return False
    if not _period_valid(record.get("evaluation_period")):
        return False
    thresholds = record.get("thresholds")
    if not isinstance(thresholds, Mapping):
        return False
    if str(thresholds.get("status") or "").upper() != "APPROVED":
        return False
    for key in REQUIRED_THRESHOLD_KEYS:
        value = thresholds.get(key)
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            return False
        try:
            if not math.isfinite(value) or value < 0:
                return False
            if key in COUNT_THRESHOLD_KEYS and not float(value).is_integer():
                return False
        except (TypeError, ValueError, OverflowError):
            return False
    return True


def gate_state(policy: Mapping[str, Any], gate: str) -> dict[str, Any]:
    """Return an explicit open/closed state for one release gate."""
    if gate not in RELEASE_GATES:
        raise ReleaseDecisionError(f"unknown release gate: {gate!r}")
    gates = policy.get("release_gates")
    record = gates.get(gate) if isinstance(gates, Mapping) else None
    if not isinstance(record, Mapping):
        return {"gate": gate, "open": False, "reason": "gate_record_missing"}
    if record.get("enabled") is not True:
        return {
            "gate": gate,
            "open": False,
            "reason": str(record.get("reason") or "gate_disabled"),
        }

    decision_key = str(record.get("decision_key") or "")
    decision = policy.get(decision_key)
    if not isinstance(decision, Mapping):
        return {"gate": gate, "open": False, "reason": "decision_record_missing"}

    if gate == "scheduled_live_completion":
        live = policy.get("gemini_live")
        activation = live.get("activation") if isinstance(live, Mapping) else None
        if not isinstance(live, Mapping) or live.get("g1c_status") != "APPROVED":
            return {"gate": gate, "open": False, "reason": "g1c_not_approved"}
        if live.get("scheduled_live_enabled") is not True:
            return {"gate": gate, "open": False, "reason": "scheduled_live_disabled"}
        if not isinstance(activation, Mapping):
            return {"gate": gate, "open": False, "reason": "activation_record_missing"}
        if not _threshold_record_valid(activation.get("approved_threshold_record")):
            return {
                "gate": gate,
                "open": False,
                "reason": "approved_threshold_record_missing_or_invalid",
            }
        report = activation.get("kpi_report")
        if not isinstance(report, Mapping):
            return {"gate": gate, "open": False, "reason": "kpi_report_missing"}
        if not _report_hash_valid(report):
            return {"gate": gate, "open": False, "reason": "kpi_report_mismatch"}
        period = activation.get("evaluation_period")
        if not _period_valid(period):
            return {
                "gate": gate,
                "open": False,
                "reason": "evaluation_period_missing_or_invalid",
            }
        record_period = activation["approved_threshold_record"]["evaluation_period"]
        if dict(period) != dict(record_period):
            return {"gate": gate, "open": False, "reason": "evaluation_period_mismatch"}
        return {"gate": gate, "open": True, "reason": "approved"}

    if _status(policy, decision_key) != "APPROVED" or not _approved_by(decision):
        return {"gate": gate, "open": False, "reason": "decision_not_approved"}

    return {"gate": gate, "open": True, "reason": "approved"}


def assert_gate_open(policy: Mapping[str, Any], gate: str) -> None:
    state = gate_state(policy, gate)
    if not state["open"]:
        raise ReleaseGateClosed(gate, str(state["reason"]))


def gate_summary(policy: Mapping[str, Any]) -> dict[str, Any]:
    return {gate: gate_state(policy, gate) for gate in RELEASE_GATES}


def approved_at(value: Any) -> bool:
    """Return whether a value is a timezone-aware ISO timestamp."""
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None
