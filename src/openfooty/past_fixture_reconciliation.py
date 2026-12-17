"""Classify past-dated fixtures without deleting historical records."""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timezone
from typing import Any, Iterable, Mapping

COMPLETED = "COMPLETED"
POSTPONED = "POSTPONED"
CANCELLED = "CANCELLED"
ABANDONED = "ABANDONED"
RESCHEDULED = "RESCHEDULED"
DUPLICATE = "DUPLICATE"
UNKNOWN = "UNKNOWN"
STALE_SCHEDULE = "STALE_SCHEDULE"

TERMINAL = frozenset({COMPLETED, POSTPONED, CANCELLED, ABANDONED})


def _text(value: object) -> str:
    return str(value or "").strip().casefold()


def _final(result: Mapping[str, Any]) -> bool:
    return (
        _text(result.get("result_status")) == "final"
        and _text(result.get("home_score")).isdigit()
        and _text(result.get("away_score")).isdigit()
    )


def reconcile_past_fixtures(
    fixtures: Iterable[Mapping[str, Any]],
    results: Iterable[Mapping[str, Any]],
    *,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    today = (now_utc or datetime.now(timezone.utc)).date()
    final_results = {
        str(result.get("fixture_id") or ""): result
        for result in results
        if _final(result)
    }
    rows = list(fixtures)
    seen: dict[tuple[str, str, str], str] = {}
    classifications = []
    for fixture in rows:
        fixture_id = str(fixture.get("fixture_id") or "")
        kickoff_date = str(fixture.get("kickoff_date") or "")[:10]
        try:
            past = date.fromisoformat(kickoff_date) < today
        except ValueError:
            past = False
        status = _text(fixture.get("status"))
        if fixture_id in final_results or status == "completed":
            classification = COMPLETED
        elif status == "postponed":
            classification = POSTPONED
        elif status in {"cancelled", "canceled"}:
            classification = CANCELLED
        elif status == "abandoned":
            classification = ABANDONED
        elif not past:
            classification = UNKNOWN
        else:
            classification = STALE_SCHEDULE

        identity = (
            str(fixture.get("competition_id") or ""),
            _text(fixture.get("home_team_id")),
            _text(fixture.get("away_team_id")),
        )
        if all(identity) and identity in seen:
            classification = DUPLICATE
        elif all(identity):
            seen[identity] = fixture_id
        classifications.append({
            "fixture_id": fixture_id,
            "kickoff_date": kickoff_date,
            "classification": classification,
            "prediction_eligible": (not past)
            and classification not in {CANCELLED, ABANDONED, DUPLICATE},
            "action": {
                COMPLETED: "EXCLUDE_FROM_FUTURE_QUEUE",
                POSTPONED: "AWAIT_REVISED_SCHEDULE",
                CANCELLED: "REMOVE_FROM_ACTIVE_ELIGIBILITY",
                ABANDONED: "INVESTIGATE_DISPOSITION",
                RESCHEDULED: "USE_REVISED_SCHEDULE",
                DUPLICATE: "RESOLVE_IDENTITY",
                STALE_SCHEDULE: "INVESTIGATE_LIFECYCLE",
                UNKNOWN: "KEEP_UNRESOLVED",
            }[classification],
        })
    counts = Counter(row["classification"] for row in classifications)
    return {
        "schema_version": "past-fixture-reconciliation-v1",
        "summary": {
            "fixtures": len(classifications),
            "past_dated": sum(1 for row in classifications if row["kickoff_date"] < today.isoformat()),
            "prediction_eligible": sum(1 for row in classifications if row["prediction_eligible"]),
            **dict(sorted(counts.items())),
        },
        "fixtures": classifications,
    }
