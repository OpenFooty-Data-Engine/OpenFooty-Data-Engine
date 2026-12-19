"""Fail-closed promotion gate for AI completion candidates (D16).

The service decides whether a validated candidate may be promoted. It never
writes canonical fixture, result or observation data. A separate caller applies
a ``PROMOTABLE`` decision and records the audit trail.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

PROMOTION_VERSION = "completion-promotion-v1"
AVAILABILITY_STATUSES = {
    "available",
    "out",
    "suspended",
    "doubtful",
    "probable",
    "bench_regular",
    "starter_on_bench",
    "in_xi",
    "unverified_rumour",
}
AVAILABILITY_FRESHNESS_HOURS = 72

IDENTITY_FIELDS = {
    "fixture_id",
    "canonical_fixture_id",
    "home_team_id",
    "away_team_id",
    "team_id",
    "competition_id",
    "season_id",
    "source_team_id",
    "source_fixture_id",
}
SCHEDULE_FIELDS = {
    "kickoff_utc",
    "kickoff_date",
    "kickoff_time_local",
    "kickoff_timezone",
    "status",
    "round",
    "venue",
}
TIMEZONE_FIELDS = {"kickoff_utc", "kickoff_time_local", "kickoff_timezone"}
STANDINGS_FIELDS = {
    "position",
    "points",
    "played",
    "goal_difference",
    "goals_for",
    "goals_against",
    "standings_as_of",
}
STATISTICS_FIELDS = {
    "shots",
    "shots_on_target",
    "possession",
    "passes",
    "pass_accuracy",
    "match_statistics",
}
AVAILABILITY_FIELDS = {"availability_status", "player_status", "lineup", "injury", "suspension"}
RESULT_FIELDS = {
    "home_score",
    "away_score",
    "half_time_home_score",
    "half_time_away_score",
    "result_status",
}
TACTICAL_FIELDS = {
    "tactical_assessment",
    "playing_style",
    "defensive_structure",
    "attacking_approach",
    "tactical_compatibility",
}
CONFLICT_FIELDS = {"kickoff_conflict"}
APPROVAL_REQUIRED = {"identity", "kickoff_conflict"}

# A manual CSV submission is untrusted input. It must not be able to certify its
# own validation, so ``validator_outcome`` is re-derived by the engine for these.
EXTERNAL_SUBMISSION_SOURCE = "external_csv"


class CompletionPromotionError(ValueError):
    """Raised when a promotion decision cannot be made safely."""


def _parse_utc(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise CompletionPromotionError(f"{field} must be a timestamp")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as error:
        raise CompletionPromotionError(f"{field} must be an ISO-8601 timestamp") from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise CompletionPromotionError(f"{field} must be timezone-aware")
    return parsed.astimezone(timezone.utc)


def _sha256(value: Mapping[str, Any]) -> str:
    encoded = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def category_for(field_name: str) -> str:
    """Return the D16 gate category for a candidate field."""
    if field_name in IDENTITY_FIELDS:
        return "identity"
    if field_name in SCHEDULE_FIELDS:
        return "schedule"
    if field_name in RESULT_FIELDS:
        return "result"
    if field_name in STANDINGS_FIELDS:
        return "standings"
    if field_name in STATISTICS_FIELDS:
        return "statistics"
    if field_name in AVAILABILITY_FIELDS:
        return "availability"
    if field_name in TACTICAL_FIELDS:
        return "tactical"
    if field_name in CONFLICT_FIELDS:
        return "kickoff_conflict"
    raise CompletionPromotionError(f"no promotion gate is defined for field {field_name!r}")


def _text(value: Any) -> str:
    return str(value or "").strip()


def _https(value: Any) -> bool:
    text = _text(value)
    return text.startswith("https://") and len(text) > len("https://")


def _before(value: Any, cutoff: datetime, field: str) -> bool:
    try:
        return _parse_utc(value, field) <= cutoff
    except CompletionPromotionError:
        return False


def _external_submission_checks(candidate: Mapping[str, Any]) -> dict[str, bool]:
    """Re-derive acceptance for an untrusted external submission.

    A manual CSV submission can set any candidate field, so a declared
    ``validator_outcome`` proves nothing. Re-run the strict evidence envelope and
    require an engine-supplied ``evidence_id`` before acceptance is credited.
    """
    from .completion_evidence import validate_candidate

    result = validate_candidate(candidate)
    return {
        "validator_accepted": result.outcome == "ACCEPT",
        "external_evidence_id": bool(_text(candidate.get("evidence_id"))),
    }


def assess_completion_promotion(
    candidate: Mapping[str, Any],
    *,
    cutoff_utc: str,
    now_utc: str | None = None,
) -> dict[str, Any]:
    """Return a promotion decision without mutating any canonical store."""
    if not isinstance(candidate, Mapping):
        raise CompletionPromotionError("candidate must be an object")
    cutoff = _parse_utc(cutoff_utc, "cutoff_utc")
    now = _parse_utc(now_utc, "now_utc") if now_utc is not None else datetime.now(timezone.utc)
    field_name = _text(candidate.get("field_name"))
    category = category_for(field_name)
    approval_required = category in APPROVAL_REQUIRED

    external = _text(candidate.get("submission_source")).casefold() == EXTERNAL_SUBMISSION_SOURCE
    checks: dict[str, bool] = {
        "evidence_present": _https(candidate.get("source_url"))
        and bool(_text(candidate.get("quoted_evidence"))),
        "evidence_before_cutoff": _before(candidate.get("retrieved_at_utc"), cutoff, "retrieved_at_utc"),
        "reviewer_approved": (
            candidate.get("reviewer_status") == "APPROVED" if approval_required else True
        ),
    }
    if external:
        checks.update(_external_submission_checks(candidate))
    else:
        checks["validator_accepted"] = candidate.get("validator_outcome") == "ACCEPT"
    if _text(candidate.get("observed_at_utc")):
        checks["observed_before_cutoff"] = _before(
            candidate.get("observed_at_utc"), cutoff, "observed_at_utc"
        )
    if _text(candidate.get("created_at_utc")):
        checks["created_not_in_future"] = _before(candidate.get("created_at_utc"), now, "created_at_utc")

    if category == "identity":
        checks["identity_evidence"] = bool(_text(candidate.get("identity_evidence")))
    elif category == "schedule":
        if field_name in TIMEZONE_FIELDS:
            checks["timezone_source"] = bool(_text(candidate.get("timezone_source")))
    elif category == "result":
        checks["result_evidence"] = bool(_text(candidate.get("quoted_evidence")))
    elif category == "standings":
        checks["as_of_lineage"] = bool(_text(candidate.get("as_of_utc"))) and _before(
            candidate.get("as_of_utc"), cutoff, "as_of_utc"
        )
        checks["knowledge_cutoff_before_forecast"] = _before(
            candidate.get("knowledge_cutoff_utc"), cutoff, "knowledge_cutoff_utc"
        )
    elif category == "statistics":
        checks["metric_definition"] = bool(_text(candidate.get("metric_definition")))
        checks["fixture_verified"] = candidate.get("fixture_verified") is True
    elif category == "availability":
        checks["known_status"] = candidate.get("status") in AVAILABILITY_STATUSES
        try:
            freshness = float(candidate.get("freshness_hours"))
        except (TypeError, ValueError):
            freshness = None
        checks["fresh_enough"] = (
            freshness is not None
            and freshness >= 0
            and freshness <= AVAILABILITY_FRESHNESS_HOURS
        )
    elif category == "tactical":
        checks["formula_version"] = bool(_text(candidate.get("formula_version")))
        checks["rules_version"] = bool(_text(candidate.get("rules_version")))
    elif category == "kickoff_conflict":
        checks["conflict_resolved"] = candidate.get("conflict_resolved") is True

    failed = sorted(name for name, passed in checks.items() if not passed)
    approval_only = failed == ["reviewer_approved"] and approval_required
    if approval_only:
        status = "NEEDS_APPROVAL"
    elif failed:
        status = "BLOCKED"
    else:
        status = "PROMOTABLE"

    decision_body = {
        "promotion_version": PROMOTION_VERSION,
        "candidate_id": _text(candidate.get("candidate_id")) or None,
        "field_name": field_name,
        "category": category,
        "approval_required": approval_required,
        "cutoff_utc": cutoff.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "decided_at_utc": now.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "status": status,
        "promotable": status == "PROMOTABLE",
        "checks": checks,
        "blockers": failed,
        "candidate_sha256": _sha256(dict(candidate)),
    }
    return {**decision_body, "decision_sha256": _sha256(decision_body)}


def record_promotion_decision(decision: Mapping[str, Any], output_dir: str | Path) -> Path:
    """Write an immutable decision artifact; never overwrite different content."""
    if not isinstance(decision, Mapping):
        raise CompletionPromotionError("decision must be an object")
    digest = _text(decision.get("decision_sha256"))
    if not digest:
        raise CompletionPromotionError("decision_sha256 is required")
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"completion_promotion_{digest[:16]}.json"
    payload = json.dumps(dict(decision), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists():
        if path.read_text(encoding="utf-8") != payload:
            raise FileExistsError(f"Refusing to overwrite a different promotion decision: {path}")
        return path
    path.write_text(payload, encoding="utf-8")
    return path


def readiness_delta(before: Mapping[str, Any], after: Mapping[str, Any]) -> dict[str, Any]:
    """Compare two readiness snapshots without treating an unknown state as ready."""
    before_blockers = {_text(item) for item in (before.get("blockers") or []) if _text(item)}
    after_blockers = {_text(item) for item in (after.get("blockers") or []) if _text(item)}
    before_status = _text(before.get("status")).upper()
    after_status = _text(after.get("status")).upper()
    before_features = before.get("feature_eligible")
    after_features = after.get("feature_eligible")
    changed = (
        before_status != after_status
        or before_blockers != after_blockers
        or before_features != after_features
    )
    return {
        "changed": changed,
        "before_status": before_status or "UNKNOWN",
        "after_status": after_status or "UNKNOWN",
        "resolved_blockers": sorted(before_blockers - after_blockers),
        "new_blockers": sorted(after_blockers - before_blockers),
        "feature_eligible_before": before_features,
        "feature_eligible_after": after_features,
        "reason": "readiness_changed" if changed else "no_readiness_change",
    }


def build_promotion_report(
    decision: Mapping[str, Any],
    *,
    applied: bool,
    before_readiness: Mapping[str, Any] | None = None,
    after_readiness: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Report whether an accepted promotion changed readiness or feature eligibility."""
    if not isinstance(decision, Mapping):
        raise CompletionPromotionError("decision must be an object")
    status = _text(decision.get("status")).upper()
    report = {
        "promotion_report_version": "completion-promotion-report-v1",
        "candidate_id": decision.get("candidate_id"),
        "field_name": decision.get("field_name"),
        "decision_status": status,
        "applied": bool(applied),
        "readiness_changed": False,
        "delta": None,
        "reason": "not_applied",
    }
    if status != "PROMOTABLE":
        report["reason"] = "decision_not_promotable"
        return report
    if not applied:
        return report
    if not isinstance(before_readiness, Mapping) or not isinstance(after_readiness, Mapping):
        report["reason"] = "readiness_evidence_missing"
        return report
    delta = readiness_delta(before_readiness, after_readiness)
    report.update({
        "readiness_changed": delta["changed"],
        "delta": delta,
        "reason": delta["reason"],
    })
    return report


def record_promotion_report(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    """Write one immutable promotion report keyed by its content hash."""
    if not isinstance(report, Mapping):
        raise CompletionPromotionError("report must be an object")
    digest = _sha256(dict(report))
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"completion_promotion_report_{digest[:16]}.json"
    payload = json.dumps(dict(report), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists():
        if path.read_text(encoding="utf-8") != payload:
            raise FileExistsError(f"Refusing to overwrite a different promotion report: {path}")
        return path
    path.write_text(payload, encoding="utf-8")
    return path
