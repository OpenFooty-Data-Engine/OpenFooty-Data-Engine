"""Fail-closed Layer 8 role and player-importance evidence contracts.

This module classifies evidence only. It never estimates player quality, expected
minutes, replacement quality, or a numerical team-impact score.
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Mapping

UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

ROLE_FAMILIES = frozenset({
    "goalkeeper",
    "centre_back",
    "full_back",
    "wing_back",
    "defensive_midfield",
    "central_midfield",
    "attacking_midfield",
    "wide_forward",
    "centre_forward",
})


def _utc(value: object) -> datetime:
    if not isinstance(value, str) or not UTC_RE.fullmatch(value):
        raise ValueError("timestamps must be explicit UTC ISO-8601 values ending in Z")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("timestamp is not a valid UTC instant") from exc
    return parsed


def _nonempty(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_pre_kickoff(evidence: Mapping[str, Any], kickoff: datetime) -> bool:
    published = _utc(evidence.get("published_at_utc"))
    retrieved = _utc(evidence.get("retrieved_at_utc"))
    return published < kickoff and retrieved <= kickoff


def _identity_status(identity: object) -> str | None:
    if not isinstance(identity, Mapping):
        return "BLOCKED_MISSING_PLAYER_IDENTITY"
    required = (
        "provider", "provider_player_id", "provider_team_id",
        "competition_id", "season_id",
    )
    if not all(_nonempty(identity.get(key)) for key in required):
        return "BLOCKED_INCOMPLETE_NAMESPACED_IDENTITY"
    if (
        identity.get("identity_mapping_status") != "approved"
        or not _nonempty(identity.get("canonical_team_id"))
        or not _nonempty(identity.get("canonical_season_id"))
    ):
        return "BLOCKED_TEAM_SEASON_IDENTITY_NOT_APPROVED"
    return None


def classify_role_evidence(
    record: Mapping[str, Any], *, kickoff_utc: str
) -> dict[str, Any]:
    """Classify one source-backed role observation against a fixture cutoff."""
    kickoff = _utc(kickoff_utc)
    identity_status = _identity_status(record.get("player_identity"))
    if identity_status:
        return {"status": identity_status, "tactical_role_usable": False}

    evidence = record.get("role_evidence")
    if not isinstance(evidence, Mapping):
        return {"status": "BLOCKED_ROLE_EVIDENCE_MISSING", "tactical_role_usable": False}
    scope = evidence.get("scope")
    if scope not in {"roster_position", "match_tactical_role"}:
        raise ValueError("role evidence scope must be roster_position or match_tactical_role")
    if not (_nonempty(evidence.get("source_role_code")) or _nonempty(evidence.get("source_role_label"))):
        return {"status": "BLOCKED_SOURCE_ROLE_MISSING", "tactical_role_usable": False}
    if not _is_pre_kickoff(evidence, kickoff):
        return {"status": "BLOCKED_POST_KICKOFF_EVIDENCE", "tactical_role_usable": False}
    if not _nonempty(evidence.get("source_reference")):
        raise ValueError("role evidence requires a source_reference")
    if not isinstance(evidence.get("evidence_refs"), list) or not evidence["evidence_refs"]:
        raise ValueError("role evidence requires at least one evidence reference")
    if not isinstance(evidence.get("raw_sha256"), str) or not SHA256_RE.fullmatch(evidence["raw_sha256"]):
        raise ValueError("role evidence requires a lowercase SHA-256 raw payload hash")

    mapping_status = evidence.get("mapping_status", "unmapped")
    if mapping_status not in {"unmapped", "candidate", "approved", "rejected"}:
        raise ValueError("unsupported role mapping status")
    if mapping_status == "rejected":
        return {"status": "BLOCKED_ROLE_MAPPING_REJECTED", "tactical_role_usable": False}
    role_family = evidence.get("role_family")
    if role_family is None:
        return {"status": "SOURCE_ROLE_RETAINED_UNMAPPED", "tactical_role_usable": False}
    if role_family not in ROLE_FAMILIES:
        raise ValueError("role_family must be a supported reviewed taxonomy value")
    if mapping_status != "approved":
        return {"status": "ROLE_MAPPING_PENDING_REVIEW", "tactical_role_usable": False}
    if not _nonempty(evidence.get("reviewer")) or not _nonempty(evidence.get("reviewed_at_utc")):
        raise ValueError("approved role mappings require reviewer and reviewed_at_utc")
    _utc(evidence["reviewed_at_utc"])

    if scope == "roster_position":
        return {
            "status": "VERIFIED_ROSTER_POSITION_ONLY",
            "role_family": role_family,
            "tactical_role_usable": False,
        }

    lineup_status = evidence.get("lineup_status")
    if lineup_status not in {"confirmed", "predicted"}:
        return {"status": "BLOCKED_MATCH_TACTICAL_ROLE_NOT_ESTABLISHED", "tactical_role_usable": False}
    return {
        "status": (
            "VERIFIED_PREMATCH_TACTICAL_ROLE"
            if lineup_status == "confirmed"
            else "PREDICTED_PREMATCH_TACTICAL_ROLE"
        ),
        "role_family": role_family,
        "tactical_role_usable": lineup_status == "confirmed",
    }


def classify_player_importance_evidence(
    record: Mapping[str, Any], *, kickoff_utc: str, role_decision: Mapping[str, Any]
) -> dict[str, Any]:
    """Classify evidence for later importance review; never generate a score."""
    kickoff = _utc(kickoff_utc)
    identity_status = _identity_status(record.get("player_identity"))
    if identity_status:
        return {"status": identity_status, "importance_score_generated": False}
    if role_decision.get("status") != "VERIFIED_PREMATCH_TACTICAL_ROLE":
        return {"status": "BLOCKED_ROLE_EVIDENCE_NOT_VERIFIED", "importance_score_generated": False}

    historical = record.get("historical_participation") or {}
    expected = record.get("expected_minutes_evidence")
    metrics = record.get("performance_metrics")
    replacement = record.get("replacement_evidence")
    validation = record.get("prospective_validation")

    if not isinstance(expected, Mapping):
        if isinstance(historical, Mapping) and any(
            historical.get(key) is not None for key in ("minutes", "starts")
        ):
            return {"status": "HISTORICAL_PARTICIPATION_CONTEXT_ONLY", "importance_score_generated": False}
        return {"status": "BLOCKED_EXPECTED_MINUTES_EVIDENCE_MISSING", "importance_score_generated": False}
    if not _is_pre_kickoff(expected, kickoff):
        return {"status": "BLOCKED_POST_KICKOFF_EXPECTED_MINUTES", "importance_score_generated": False}
    expected_value = expected.get("value")
    if (
        not isinstance(expected_value, (int, float))
        or isinstance(expected_value, bool)
        or expected_value < 0
        or not _nonempty(expected.get("source_reference"))
    ):
        return {"status": "BLOCKED_EXPECTED_MINUTES_UNSUPPORTED", "importance_score_generated": False}

    if not isinstance(metrics, list) or not metrics:
        return {"status": "BLOCKED_VALIDATED_PERFORMANCE_METRICS_MISSING", "importance_score_generated": False}
    for metric in metrics:
        if not isinstance(metric, Mapping) or metric.get("semantic_status") != "approved":
            return {"status": "BLOCKED_METRIC_SEMANTICS_UNAPPROVED", "importance_score_generated": False}
        if not all(_nonempty(metric.get(key)) for key in ("metric_key", "unit", "denominator", "source_reference")):
            return {"status": "BLOCKED_METRIC_DEFINITION_INCOMPLETE", "importance_score_generated": False}
        if not _is_pre_kickoff(metric, kickoff):
            return {"status": "BLOCKED_POST_KICKOFF_PERFORMANCE_EVIDENCE", "importance_score_generated": False}

    identity = record["player_identity"]
    if not isinstance(replacement, Mapping) or not all(
        _nonempty(replacement.get(key))
        for key in ("provider_team_id", "season_id", "role_family", "source_reference")
    ):
        return {"status": "BLOCKED_REPLACEMENT_CONTEXT_MISSING", "importance_score_generated": False}
    if (
        replacement.get("provider_team_id") != identity.get("provider_team_id")
        or replacement.get("season_id") != identity.get("season_id")
        or replacement.get("role_family") != role_decision.get("role_family")
    ):
        return {"status": "BLOCKED_REPLACEMENT_CONTEXT_MISMATCH", "importance_score_generated": False}
    if not _is_pre_kickoff(replacement, kickoff):
        return {"status": "BLOCKED_POST_KICKOFF_REPLACEMENT_EVIDENCE", "importance_score_generated": False}

    if not isinstance(validation, Mapping) or validation.get("status") != "passed":
        return {"status": "PROSPECTIVE_MULTI_ROUND_VALIDATION_MISSING", "importance_score_generated": False}
    if not isinstance(validation.get("rounds"), int) or validation["rounds"] < 2:
        return {"status": "PROSPECTIVE_MULTI_ROUND_VALIDATION_MISSING", "importance_score_generated": False}
    if not _nonempty(validation.get("report_reference")):
        return {"status": "PROSPECTIVE_VALIDATION_EVIDENCE_MISSING", "importance_score_generated": False}

    # A complete packet is only a review candidate. No scoring function exists.
    return {
        "status": "EVIDENCE_PACKET_READY_FOR_INDEPENDENT_METHOD_REVIEW",
        "importance_score_generated": False,
        "model_feature_eligible": False,
    }
