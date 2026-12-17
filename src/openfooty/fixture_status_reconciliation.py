"""Reconcile fixture lifecycle status with final canonical results.

A final result is direct evidence that the match completed. This module only
upgrades a fixture from an unresolved or scheduled state to ``completed``. It
never downgrades a terminal status and never changes a score.
"""
from __future__ import annotations

from typing import Any, Iterable, Mapping


class FixtureStatusConflict(ValueError):
    """A fixture has a final result but a terminal non-completed status."""


RECONCILABLE_STATUSES = frozenset({"", "unknown", "scheduled"})


def _clean(value: object) -> str:
    return str(value or "").strip()


def _final_score(result: Mapping[str, Any]) -> bool:
    if _clean(result.get("result_status")).casefold() != "final":
        return False
    return all(
        _clean(result.get(field)).isdigit()
        for field in ("home_score", "away_score")
    )


def reconcile_fixture_statuses(
    fixtures: Iterable[Mapping[str, Any]],
    results: Iterable[Mapping[str, Any]],
) -> dict[str, Any]:
    """Return updated fixtures plus an auditable change list."""
    final_results = {
        _clean(result.get("fixture_id")): result
        for result in results
        if _clean(result.get("fixture_id")) and _final_score(result)
    }
    updated: list[dict[str, str]] = []
    changes: list[dict[str, str]] = []
    conflicts: list[dict[str, str]] = []
    seen: set[str] = set()
    for fixture in fixtures:
        row = {str(key): str(value or "") for key, value in fixture.items()}
        fixture_id = _clean(row.get("fixture_id"))
        result = final_results.get(fixture_id)
        if result is None or not fixture_id:
            updated.append(row)
            continue
        seen.add(fixture_id)
        status = _clean(row.get("status")).casefold()
        if status == "completed":
            updated.append(row)
            continue
        if status not in RECONCILABLE_STATUSES:
            conflicts.append({
                "fixture_id": fixture_id,
                "status": status,
                "result_status": _clean(result.get("result_status")),
                "reason": "TERMINAL_STATUS_DISAGREES_WITH_FINAL_RESULT",
            })
            updated.append(row)
            continue
        row["status"] = "completed"
        row["record_hash"] = ""
        updated.append(row)
        changes.append({
            "fixture_id": fixture_id,
            "previous_status": status,
            "new_status": "completed",
            "result_status": _clean(result.get("result_status")),
            "result_source_id": _clean(result.get("source_id")),
            "result_source_url": _clean(result.get("source_url")),
            "result_retrieved_at_utc": _clean(result.get("retrieved_at_utc")),
        })
    if conflicts:
        raise FixtureStatusConflict(
            "Fixture status conflicts with final results: "
            + ", ".join(conflict["fixture_id"] for conflict in conflicts)
        )
    return {
        "fixtures": updated,
        "changes": changes,
        "conflicts": conflicts,
        "summary": {
            "fixtures_seen": len(updated),
            "final_results_seen": len(final_results),
            "fixtures_updated": len(changes),
            "fixtures_already_completed": len(seen) - len(changes),
        },
    }


STATUS_MODEL = (
    "SCHEDULED",
    "LIVE",
    "HALFTIME",
    "COMPLETED",
    "POSTPONED",
    "CANCELLED",
    "ABANDONED",
    "SUSPENDED",
    "DELAYED",
    "UNKNOWN",
)

NORMALIZED_STATUS = {
    "scheduled": "SCHEDULED",
    "not started": "SCHEDULED",
    "timed": "SCHEDULED",
    "prematch": "SCHEDULED",
    "live": "LIVE",
    "in play": "LIVE",
    "inprogress": "LIVE",
    "halftime": "HALFTIME",
    "ht": "HALFTIME",
    "completed": "COMPLETED",
    "finished": "COMPLETED",
    "fulltime": "COMPLETED",
    "final": "COMPLETED",
    "postponed": "POSTPONED",
    "cancelled": "CANCELLED",
    "canceled": "CANCELLED",
    "abandoned": "ABANDONED",
    "suspended": "SUSPENDED",
    "delayed": "DELAYED",
    "unknown": "UNKNOWN",
}

VALID_TRANSITIONS = {
    ("SCHEDULED", "LIVE"),
    ("SCHEDULED", "POSTPONED"),
    ("SCHEDULED", "CANCELLED"),
    ("SCHEDULED", "DELAYED"),
    ("LIVE", "HALFTIME"),
    ("LIVE", "COMPLETED"),
    ("LIVE", "ABANDONED"),
    ("LIVE", "SUSPENDED"),
    ("HALFTIME", "LIVE"),
    ("HALFTIME", "COMPLETED"),
    ("DELAYED", "LIVE"),
    ("DELAYED", "POSTPONED"),
    ("POSTPONED", "SCHEDULED"),
    ("POSTPONED", "CANCELLED"),
    ("SUSPENDED", "LIVE"),
    ("SUSPENDED", "ABANDONED"),
}

EXCEPTIONAL_TRANSITIONS = {
    ("COMPLETED", "SCHEDULED"),
    ("COMPLETED", "LIVE"),
    ("CANCELLED", "LIVE"),
    ("CANCELLED", "COMPLETED"),
    ("ABANDONED", "LIVE"),
}


def normalize_lifecycle_status(value: object) -> str:
    text = _clean(value).casefold().replace("_", " ").replace("-", " ")
    return NORMALIZED_STATUS.get(text, "UNKNOWN" if text else "UNKNOWN")


def validate_status_transition(
    previous: object,
    new: object,
    *,
    has_evidence: bool = False,
) -> dict[str, object]:
    """Return a deterministic transition decision.

    A valid transition still needs evidence when it changes a terminal state.
    Exceptional transitions never apply automatically.
    """
    before = normalize_lifecycle_status(previous)
    after = normalize_lifecycle_status(new)
    if before == after:
        return {"valid": True, "exceptional": False, "reason": "NO_CHANGE"}
    if before == "UNKNOWN" and after != "UNKNOWN":
        return {
            "valid": has_evidence,
            "exceptional": False,
            "reason": "ALLOWED" if has_evidence else "LIFECYCLE_EVIDENCE_REQUIRED",
        }
    if (before, after) in VALID_TRANSITIONS:
        if before in {"POSTPONED", "SUSPENDED"} and not has_evidence:
            return {
                "valid": False,
                "exceptional": False,
                "reason": "REVISED_SCHEDULE_EVIDENCE_REQUIRED",
            }
        return {"valid": True, "exceptional": False, "reason": "ALLOWED"}
    if (before, after) in EXCEPTIONAL_TRANSITIONS:
        return {
            "valid": False,
            "exceptional": True,
            "reason": "AUTHORITATIVE_CORRECTION_REQUIRED",
        }
    return {"valid": False, "exceptional": False, "reason": "INVALID_TRANSITION"}


def reconcile_lifecycle_statuses(
    fixtures: Iterable[Mapping[str, Any]],
    status_observations: Iterable[Mapping[str, Any]],
    results: Iterable[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Apply only supported lifecycle transitions; every rejection is recorded."""
    final_results = {
        _clean(result.get("fixture_id")): result
        for result in results
        if _clean(result.get("fixture_id")) and _final_score(result)
    }
    observed: dict[str, list[dict[str, str]]] = {}
    for row in status_observations:
        fixture_id = _clean(row.get("fixture_id") or row.get("entity_key"))
        value = _clean(row.get("observed_value") or row.get("status"))
        if fixture_id and value:
            observed.setdefault(fixture_id, []).append({
                "status": value,
                "source_id": _clean(row.get("source_id")),
                "source_url": _clean(row.get("source_url")),
                "retrieved_at_utc": _clean(row.get("retrieved_at_utc")),
            })
    updated: list[dict[str, str]] = []
    changes: list[dict[str, str]] = []
    unresolved: list[dict[str, str]] = []
    for fixture in fixtures:
        row = {str(key): str(value or "") for key, value in fixture.items()}
        fixture_id = _clean(row.get("fixture_id"))
        current = _clean(row.get("status"))
        current_normalized = normalize_lifecycle_status(current)

        result = final_results.get(fixture_id) if fixture_id else None
        if result is not None and current_normalized != "COMPLETED":
            if current_normalized in {"UNKNOWN", "SCHEDULED"}:
                changes.append({
                    "fixture_id": fixture_id,
                    "previous_status": current,
                    "new_status": "COMPLETED",
                    "reason": "FINAL_RESULT",
                })
                row["status"] = "completed"
                row["record_hash"] = ""
            else:
                unresolved.append({
                    "fixture_id": fixture_id,
                    "reason": "TERMINAL_STATUS_DISAGREES_WITH_FINAL_RESULT",
                    "observed": current,
                })
            updated.append(row)
            continue

        candidates = observed.get(fixture_id, [])
        grounded = [
            item for item in candidates
            if item["source_url"] and item["retrieved_at_utc"]
        ]
        if not grounded:
            updated.append(row)
            continue
        distinct = {
            (
                normalize_lifecycle_status(item["status"]),
                _clean(item["status"]).casefold()
                if normalize_lifecycle_status(item["status"]) == "UNKNOWN"
                else "",
            )
            for item in grounded
        }
        if len(distinct) > 1:
            unresolved.append({
                "fixture_id": fixture_id,
                "reason": "CONFLICTING_LIFECYCLE_OBSERVATIONS",
                "observed": ",".join(sorted(item["status"] for item in grounded)),
            })
            updated.append(row)
            continue
        candidate = grounded[0]
        normalized = normalize_lifecycle_status(candidate["status"])
        if normalized == "UNKNOWN":
            raw = _clean(candidate["status"])
            unresolved.append({
                "fixture_id": fixture_id,
                "reason": (
                    "UNKNOWN_LIFECYCLE_OBSERVATION"
                    if raw.casefold() in {"", "unknown"}
                    else "UNRECOGNIZED_LIFECYCLE_STATUS"
                ),
                "observed": raw,
            })
            updated.append(row)
            continue
        decision = validate_status_transition(current, candidate["status"], has_evidence=True)
        if decision["valid"]:
            changes.append({
                "fixture_id": fixture_id,
                "previous_status": current,
                "new_status": normalized,
                "reason": "GROUNDED_OBSERVATION",
            })
            row["status"] = normalized
            row["record_hash"] = ""
        else:
            unresolved.append({
                "fixture_id": fixture_id,
                "reason": str(decision["reason"]),
                "observed": candidate["status"],
                "exceptional": str(bool(decision["exceptional"])).lower(),
            })
        updated.append(row)
    return {
        "fixtures": updated,
        "changes": changes,
        "unresolved": unresolved,
        "summary": {
            "fixtures_seen": len(updated),
            "fixtures_updated": len(changes),
            "unresolved": len(unresolved),
            "status_model": list(STATUS_MODEL),
        },
    }
