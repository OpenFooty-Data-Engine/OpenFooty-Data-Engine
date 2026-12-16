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
