"""Typed evidence validation for prediction-critical completion datasets.

A typed envelope carries a value, a unit and a verbatim public quote. The
validator accepts only the field's declared type and range; it never converts a
missing metric into a proxy (for example, shots are never accepted as xG).
"""
from __future__ import annotations

import math
import re
from datetime import datetime, timezone
from typing import Any, Mapping
from urllib.parse import urlparse

from .completion_evidence import (
    evidence_sha256,
    is_aggregator_host,
    is_allowlisted_host,
)
from .completion_prediction import DATASET_SPECS

TYPED_EVIDENCE_VERSION = "completion-typed-evidence-v1"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
AVAILABILITY_STATUSES = frozenset({
    "available", "out", "suspended", "doubtful", "probable",
    "bench_regular", "starter_on_bench", "in_xi", "unverified_rumour",
})
_INTEGER_FIELDS = frozenset({
    "position", "points", "played", "goal_difference", "goals_for", "goals_against",
    "shots", "shots_on_target", "shots_blocked", "corners", "fouls", "offsides",
    "passes", "accurate_passes", "saves", "yellow_cards", "red_cards",
    "penalties_taken", "penalty_goals", "matches", "wins", "draws", "losses",
})
_PERCENT_FIELDS = frozenset({"possession", "pass_accuracy", "importance", "score"})


class TypedEvidenceError(ValueError):
    """A typed evidence envelope is not machine-checkable."""


def _text(envelope: Mapping[str, Any], key: str, *, limit: int = 4000) -> str:
    value = envelope.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise TypedEvidenceError(f"invalid or missing {key}")
    return value.strip()


def _utc(value: Any, field: str) -> str:
    try:
        parsed = datetime.fromisoformat(str(value or "").replace("Z", "+00:00"))
    except (TypeError, ValueError) as error:
        raise TypedEvidenceError(f"{field} must be an ISO-8601 UTC timestamp") from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise TypedEvidenceError(f"{field} must be timezone-aware")
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _number(value: Any, field: str) -> float:
    if isinstance(value, bool):
        raise TypedEvidenceError(f"{field} must be numeric")
    try:
        numeric = float(value)
    except (TypeError, ValueError) as error:
        raise TypedEvidenceError(f"{field} must be numeric") from error
    if not math.isfinite(numeric):
        raise TypedEvidenceError(f"{field} must be finite")
    return numeric


def _typed_value(dataset: str, field_name: str, raw: str) -> tuple[int | float | str, str | None]:
    if field_name in _INTEGER_FIELDS:
        numeric = _number(raw, field_name)
        if not numeric.is_integer() or numeric < 0:
            raise TypedEvidenceError(f"{field_name} must be a non-negative integer")
        if field_name == "position" and numeric < 1:
            raise TypedEvidenceError("position must be at least one")
        return int(numeric), "count"
    if field_name in _PERCENT_FIELDS:
        numeric = _number(raw, field_name)
        if not 0 <= numeric <= 100:
            raise TypedEvidenceError(f"{field_name} must be between zero and 100")
        return round(numeric, 4), "percent"
    if field_name == "points_per_game":
        numeric = _number(raw, field_name)
        if numeric < 0:
            raise TypedEvidenceError("points_per_game must not be negative")
        return round(numeric, 4), "points_per_match"
    if field_name == "status" and dataset == "player_availability":
        status = raw.strip().casefold()
        if status not in AVAILABILITY_STATUSES:
            raise TypedEvidenceError("unsupported availability status")
        return status, None
    if field_name == "observed_at_utc":
        return _utc(raw, field_name), "timestamp"
    if field_name == "standings_as_of":
        return _utc(raw, field_name), "timestamp"
    if field_name == "as_of_utc":
        return _utc(raw, field_name), "timestamp"
    return raw.strip(), None


def validate_typed_envelope(envelope: Mapping[str, Any]) -> dict[str, Any]:
    """Return a normalized typed envelope or raise TypedEvidenceError."""
    if not isinstance(envelope, Mapping):
        raise TypedEvidenceError("candidate must be an object")
    dataset = _text(envelope, "dataset", limit=80)
    if dataset not in DATASET_SPECS:
        raise TypedEvidenceError("unsupported typed dataset")
    field_name = _text(envelope, "field_name", limit=80)
    if field_name not in DATASET_SPECS[dataset]["fields"]:
        raise TypedEvidenceError("unsupported field for typed dataset")
    entity_key = _text(envelope, "entity_key", limit=240)
    proposed_value = _text(envelope, "proposed_value", limit=500)
    source_url = _text(envelope, "source_url", limit=2000)
    parsed = urlparse(source_url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise TypedEvidenceError("evidence URL must be HTTPS")
    if is_aggregator_host(source_url):
        raise TypedEvidenceError("aggregator mirror is not independent evidence")
    if not is_allowlisted_host(source_url):
        raise TypedEvidenceError("evidence host is not allowlisted")
    retrieved = _utc(envelope.get("retrieved_at_utc"), "retrieved_at_utc")
    quoted = _text(envelope, "quoted_evidence", limit=4000)
    confidence = envelope.get("confidence")
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
        raise TypedEvidenceError("confidence must be between 0 and 1")
    model_id = _text(envelope, "model_id", limit=200)
    prompt_sha = _text(envelope, "prompt_sha256", limit=64)
    response_sha = _text(envelope, "response_sha256", limit=64)
    if not _SHA256.fullmatch(prompt_sha) or not _SHA256.fullmatch(response_sha):
        raise TypedEvidenceError("prompt_sha256 and response_sha256 must be full SHA-256 digests")

    value, unit = _typed_value(dataset, field_name, proposed_value)
    if dataset == "tactical_assessments":
        if not _text(envelope, "formula_version", limit=120):
            raise TypedEvidenceError("formula_version is required")
        if not _text(envelope, "rules_version", limit=120):
            raise TypedEvidenceError("rules_version is required")
    if dataset == "player_availability" and envelope.get("freshness_hours") not in (None, ""):
        freshness = _number(envelope.get("freshness_hours"), "freshness_hours")
        if freshness < 0 or freshness > 72:
            raise TypedEvidenceError("availability evidence is older than 72 hours")

    return {
        "typed_evidence_version": TYPED_EVIDENCE_VERSION,
        "dataset": dataset,
        "entity_key": entity_key,
        "field_name": field_name,
        "proposed_value": proposed_value,
        "typed_value": value,
        "unit": unit,
        "source_url": source_url,
        "retrieved_at_utc": retrieved,
        "quoted_evidence": quoted,
        "evidence_sha256": evidence_sha256(quoted),
        "confidence": float(confidence),
        "model_id": model_id,
        "prompt_sha256": prompt_sha,
        "response_sha256": response_sha,
        "validator_outcome": "ACCEPT",
    }
