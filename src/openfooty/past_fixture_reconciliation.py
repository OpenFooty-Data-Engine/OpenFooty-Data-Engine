"""Classify past-dated fixtures without deleting historical records.

Lifecycle classification and result verification are separate dimensions. A
completed match without a validated score is not a verified historical result.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from typing import Any, Iterable, Mapping
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

COMPLETED = "COMPLETED"
SCHEDULED = "SCHEDULED"
POSTPONED = "POSTPONED"
CANCELLED = "CANCELLED"
ABANDONED = "ABANDONED"
SUSPENDED = "SUSPENDED"
RESCHEDULED = "RESCHEDULED"
DUPLICATE = "DUPLICATE"
UNKNOWN = "UNKNOWN"
STALE_SCHEDULE = "STALE_SCHEDULE"

RESULT_VERIFIED_FINAL = "VERIFIED_FINAL"
RESULT_VERIFIED_AWARDED = "VERIFIED_AWARDED"
RESULT_CONFLICT = "RESULT_CONFLICT"
RESULT_MISSING = "RESULT_MISSING"
RESULT_NOT_FINAL = "RESULT_NOT_FINAL"
RESULT_IDENTITY_UNRESOLVED = "RESULT_IDENTITY_UNRESOLVED"

TERMINAL = frozenset({COMPLETED, POSTPONED, CANCELLED, ABANDONED, SUSPENDED})
ELIGIBLE_SCHEDULED_STATUSES = frozenset(
    {"scheduled", "not started", "timed", "prematch", "confirmed"}
)
RESCHEDULE_WINDOW_DAYS = 90


def _text(value: object) -> str:
    return str(value or "").strip()


def _lower(value: object) -> str:
    return _text(value).casefold()


def _final(result: Mapping[str, Any]) -> bool:
    return (
        _lower(result.get("result_status")) == "final"
        and _text(result.get("home_score")).isdigit()
        and _text(result.get("away_score")).isdigit()
    )


def _awarded(result: Mapping[str, Any]) -> bool:
    return _lower(result.get("result_status")) in {"awarded", "forfeit", "walkover"}


def _result_state(result: Mapping[str, Any] | None, fixture_id: str) -> str:
    if not fixture_id:
        return RESULT_IDENTITY_UNRESOLVED
    if result is None:
        return RESULT_MISSING
    if _final(result):
        return RESULT_VERIFIED_FINAL
    if _awarded(result):
        return RESULT_VERIFIED_AWARDED
    if _lower(result.get("result_status")) in {"conflict", "conflicting"}:
        return RESULT_CONFLICT
    return RESULT_NOT_FINAL


def _valid_timezone(value: object) -> bool:
    text = _text(value)
    if not text:
        return False
    try:
        ZoneInfo(text)
    except (ZoneInfoNotFoundError, ValueError):
        return False
    return True


def _date(value: object) -> date | None:
    try:
        return date.fromisoformat(_text(value)[:10])
    except ValueError:
        return None


def reconcile_past_fixtures(
    fixtures: Iterable[Mapping[str, Any]],
    results: Iterable[Mapping[str, Any]],
    *,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    today = (now_utc or datetime.now(timezone.utc)).date()
    final_results = {
        _text(result.get("fixture_id")): result
        for result in results
        if _text(result.get("fixture_id")) and (_final(result) or _awarded(result))
    }
    rows = list(fixtures)
    duplicate_keys: dict[tuple[str, str, str, str, str], list[str]] = defaultdict(list)
    event_groups: dict[tuple[str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for fixture in rows:
        fixture_id = _text(fixture.get("fixture_id"))
        identity = (
            _text(fixture.get("competition_id")),
            _text(fixture.get("season_id")),
            _lower(fixture.get("home_team_id")),
            _lower(fixture.get("away_team_id")),
            _text(fixture.get("kickoff_date"))[:10],
        )
        if all(identity[:4]) and identity[4]:
            duplicate_keys[identity].append(fixture_id)
        group = identity[:4]
        if all(group) and identity[4]:
            event_groups[group].append(fixture)

    duplicate_ids = {
        fixture_id
        for ids in duplicate_keys.values()
        if len(ids) > 1
        for fixture_id in ids[1:]
    }
    revised_by_original: dict[str, str] = {}
    for group, group_fixtures in event_groups.items():
        ordered = sorted(
            group_fixtures,
            key=lambda row: _text(row.get("kickoff_date"))[:10],
        )
        for index, original in enumerate(ordered[:-1]):
            original_date = _date(original.get("kickoff_date"))
            status = _lower(original.get("status"))
            if original_date is None or status not in {"postponed", "suspended"}:
                continue
            for revised in ordered[index + 1:]:
                revised_date = _date(revised.get("kickoff_date"))
                if revised_date is None:
                    continue
                gap = (revised_date - original_date).days
                if 0 < gap <= RESCHEDULE_WINDOW_DAYS:
                    revised_by_original[_text(original.get("fixture_id"))] = _text(
                        revised.get("fixture_id")
                    )
                    break

    classifications = []
    for fixture in rows:
        fixture_id = _text(fixture.get("fixture_id"))
        kickoff_date = _text(fixture.get("kickoff_date"))[:10]
        parsed_date = _date(kickoff_date)
        past = bool(parsed_date is not None and parsed_date < today)
        status = _lower(fixture.get("status"))
        result = final_results.get(fixture_id)
        result_state = _result_state(result, fixture_id)

        if fixture_id in duplicate_ids:
            classification = DUPLICATE
        elif fixture_id in revised_by_original:
            classification = RESCHEDULED
        elif result is not None or status == "completed":
            classification = COMPLETED
        elif status == "postponed":
            classification = POSTPONED
        elif status in {"cancelled", "canceled"}:
            classification = CANCELLED
        elif status == "abandoned":
            classification = ABANDONED
        elif status == "suspended":
            classification = SUSPENDED
        elif not past and status in ELIGIBLE_SCHEDULED_STATUSES:
            classification = SCHEDULED
        elif not past:
            classification = UNKNOWN
        else:
            classification = STALE_SCHEDULE

        identity_complete = bool(
            fixture_id
            and _text(fixture.get("home_team_id"))
            and _text(fixture.get("away_team_id"))
        )
        clock_complete = bool(
            _text(fixture.get("kickoff_time_local"))
            and _valid_timezone(fixture.get("kickoff_timezone"))
        )
        prediction_eligible = bool(
            not past
            and classification == SCHEDULED
            and identity_complete
            and clock_complete
        )
        historical_eligible = bool(
            past
            and classification == COMPLETED
            and identity_complete
            and result_state in {RESULT_VERIFIED_FINAL, RESULT_VERIFIED_AWARDED}
        )
        classifications.append({
            "fixture_id": fixture_id,
            "kickoff_date": kickoff_date,
            "classification": classification,
            "result_state": result_state,
            "revised_fixture_id": revised_by_original.get(fixture_id, ""),
            "prediction_eligible": prediction_eligible,
            "historical_eligible": historical_eligible,
            "action": {
                COMPLETED: "EXCLUDE_FROM_FUTURE_QUEUE",
                SCHEDULED: "KEEP_IN_FUTURE_QUEUE",
                POSTPONED: "AWAIT_REVISED_SCHEDULE",
                CANCELLED: "REMOVE_FROM_ACTIVE_ELIGIBILITY",
                ABANDONED: "INVESTIGATE_DISPOSITION",
                SUSPENDED: "INVESTIGATE_DISPOSITION",
                RESCHEDULED: "USE_REVISED_SCHEDULE",
                DUPLICATE: "RESOLVE_IDENTITY",
                STALE_SCHEDULE: "INVESTIGATE_LIFECYCLE",
                UNKNOWN: "KEEP_UNRESOLVED",
            }[classification],
        })

    counts = Counter(row["classification"] for row in classifications)
    result_counts = Counter(row["result_state"] for row in classifications)
    return {
        "schema_version": "past-fixture-reconciliation-v2",
        "summary": {
            "fixtures": len(classifications),
            "past_dated": sum(1 for row in classifications if row["kickoff_date"] < today.isoformat()),
            "prediction_eligible": sum(1 for row in classifications if row["prediction_eligible"]),
            "historical_eligible": sum(1 for row in classifications if row["historical_eligible"]),
            **dict(sorted(counts.items())),
            "result_states": dict(sorted(result_counts.items())),
        },
        "fixtures": classifications,
    }
