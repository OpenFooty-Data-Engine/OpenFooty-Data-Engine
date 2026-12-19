"""Versioned availability policy for historical feature joins.

The live forward path may only use an observed retrieval timestamp. Historical
evaluation may reconstruct availability as kickoff plus a declared dataset lag,
but every reconstructed row must retain its policy, source, computation time
and original retrieval timestamp.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping

POLICY_VERSION = "availability-reconstruction-v1"
OBSERVED_RETRIEVAL = "observed_retrieval"
RECONSTRUCTED_KICKOFF_PLUS_LAG = "reconstructed_kickoff_plus_lag"
LIVE_PATH = "live"
EVALUATION_PATH = "evaluation"
DEFAULT_POLICY_PATH = (
    Path(__file__).resolve().parents[2] / "config" / "availability_reconstruction.v1.json"
)


class AvailabilityReconstructionError(ValueError):
    """Availability cannot be resolved without weakening the policy."""


def _text(value: object, field: str) -> str:
    text = str(value or "").strip()
    if not text:
        raise AvailabilityReconstructionError(f"{field} must be a non-empty string")
    return text


def _utc(value: object, field: str) -> datetime:
    text = _text(value, field)
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as error:
        raise AvailabilityReconstructionError(f"{field} must be an ISO-8601 timestamp") from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise AvailabilityReconstructionError(f"{field} must be timezone-aware")
    return parsed.astimezone(timezone.utc)


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def load_policy(path: str | Path | None = None) -> dict[str, Any]:
    policy_path = Path(path) if path else DEFAULT_POLICY_PATH
    payload = json.loads(policy_path.read_text(encoding="utf-8"))
    validate_policy(payload)
    return payload


def validate_policy(policy: Mapping[str, Any]) -> None:
    if not isinstance(policy, Mapping):
        raise AvailabilityReconstructionError("availability policy must be an object")
    _text(policy.get("policy_version"), "policy_version")
    modes = policy.get("modes")
    if not isinstance(modes, Mapping):
        raise AvailabilityReconstructionError("modes must be an object")
    for mode in (OBSERVED_RETRIEVAL, RECONSTRUCTED_KICKOFF_PLUS_LAG):
        config = modes.get(mode)
        if not isinstance(config, Mapping):
            raise AvailabilityReconstructionError(f"modes.{mode} must be an object")
        if not isinstance(config.get("reconstruction"), bool):
            raise AvailabilityReconstructionError(f"modes.{mode}.reconstruction must be boolean")
        allowed = config.get("allowed_paths")
        if not isinstance(allowed, list) or not allowed or any(
            path not in {LIVE_PATH, EVALUATION_PATH} for path in allowed
        ):
            raise AvailabilityReconstructionError(
                f"modes.{mode}.allowed_paths must contain live and/or evaluation"
            )
    entries = policy.get("entries")
    if not isinstance(entries, list) or not entries:
        raise AvailabilityReconstructionError("entries must be a non-empty array")
    seen: set[tuple[str, str]] = set()
    for index, entry in enumerate(entries):
        if not isinstance(entry, Mapping):
            raise AvailabilityReconstructionError(f"entries[{index}] must be an object")
        source_id = _text(entry.get("source_id"), f"entries[{index}].source_id")
        dataset = _text(entry.get("dataset"), f"entries[{index}].dataset")
        lag = entry.get("lag_hours")
        if isinstance(lag, bool) or not isinstance(lag, int) or lag <= 0:
            raise AvailabilityReconstructionError(
                f"entries[{index}].lag_hours must be a positive integer"
            )
        _text(entry.get("basis"), f"entries[{index}].basis")
        key = (source_id, dataset)
        if key in seen:
            raise AvailabilityReconstructionError(f"duplicate availability entry {key}")
        seen.add(key)


def _entry(policy: Mapping[str, Any], *, source_id: str, dataset: str) -> Mapping[str, Any]:
    entries = policy["entries"]
    exact = next(
        (
            entry
            for entry in entries
            if entry["source_id"] == source_id and entry["dataset"] == dataset
        ),
        None,
    )
    if exact is not None:
        return exact
    wildcard = next(
        (
            entry
            for entry in entries
            if entry["source_id"] == "*" and entry["dataset"] == dataset
        ),
        None,
    )
    if wildcard is None:
        raise AvailabilityReconstructionError(
            f"no availability policy entry for source={source_id!r} dataset={dataset!r}"
        )
    return wildcard


def resolve_availability(
    *,
    source_id: str,
    dataset: str,
    kickoff_utc: str,
    retrieved_at_utc: str,
    mode: str,
    path: str,
    policy: Mapping[str, Any] | None = None,
    reconstructed_at_utc: str | None = None,
) -> dict[str, Any]:
    """Resolve one row's availability without inventing an observed timestamp."""
    policy = policy or load_policy()
    validate_policy(policy)
    source_id = _text(source_id, "source_id")
    dataset = _text(dataset, "dataset")
    mode_config = policy["modes"].get(mode)
    if not isinstance(mode_config, Mapping):
        raise AvailabilityReconstructionError(f"unsupported availability mode {mode!r}")
    if path not in mode_config["allowed_paths"]:
        raise AvailabilityReconstructionError(
            f"availability mode {mode!r} is not allowed on the {path!r} path"
        )
    retrieved = _utc(retrieved_at_utc, "retrieved_at_utc")
    if mode == OBSERVED_RETRIEVAL:
        return {
            "availability_basis": OBSERVED_RETRIEVAL,
            "availability_utc": _iso(retrieved),
            "availability_source": source_id,
        }
    if mode != RECONSTRUCTED_KICKOFF_PLUS_LAG:
        raise AvailabilityReconstructionError(f"unsupported availability mode {mode!r}")
    kickoff = _utc(kickoff_utc, "kickoff_utc")
    computed = _utc(reconstructed_at_utc, "reconstructed_at_utc") if reconstructed_at_utc else datetime.now(timezone.utc)
    if computed < retrieved:
        raise AvailabilityReconstructionError(
            "reconstructed_at_utc must not precede original_retrieved_at_utc"
        )
    entry = _entry(policy, source_id=source_id, dataset=dataset)
    availability = kickoff + timedelta(hours=int(entry["lag_hours"]))
    return {
        "availability_basis": RECONSTRUCTED_KICKOFF_PLUS_LAG,
        "availability_utc": _iso(availability),
        "availability_source": source_id,
        "availability_policy_version": str(policy["policy_version"]),
        "reconstructed_at_utc": _iso(computed),
        "original_retrieved_at_utc": _iso(retrieved),
        "applied_lag_hours": int(entry["lag_hours"]),
        "availability_basis_note": str(entry["basis"]),
    }
