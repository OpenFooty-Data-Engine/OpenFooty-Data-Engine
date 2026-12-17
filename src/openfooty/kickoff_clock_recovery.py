"""Publication-aware kickoff clock recovery states.

A verified date is not a verified kickoff. This module separates the two so a
fixture with an unpublished clock is not sent back to the same source forever.
"""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Iterable, Mapping

DATE_KNOWN = "DATE_KNOWN"
WAITING_FOR_OFFICIAL_TIME = "WAITING_FOR_OFFICIAL_TIME"
NOT_YET_EXPECTED_TO_BE_PUBLISHED = "NOT_YET_EXPECTED_TO_BE_PUBLISHED"
TIME_PUBLISHED = "TIME_PUBLISHED"
NOT_PUBLISHED = "NOT_PUBLISHED"
VERIFIED_KICKOFF_UTC = "VERIFIED_KICKOFF_UTC"

RECOVERY_OWNER = "OFFICIAL_SCHEDULE_WORKER"
DEFAULT_PUBLICATION_WINDOW_DAYS = 14
DEFAULT_RETRY_HOUR_UTC = 6


def _text(value: object) -> str:
    return str(value or "").strip()


def _parse_date(value: object) -> date | None:
    text = _text(value)[:10]
    if not text:
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def _retry_after(
    now: datetime,
    kickoff_date: date | None,
    expected_publication_after_days: int,
) -> str:
    """Return a real future retry instant, never the current clock."""
    if kickoff_date is not None:
        expected_publication_date = kickoff_date - timedelta(
            days=max(expected_publication_after_days, 0)
        )
        if now.date() < expected_publication_date:
            retry_date = expected_publication_date
        else:
            retry_date = now.date() + timedelta(days=1)
    else:
        retry_date = now.date() + timedelta(days=1)
    retry_at = datetime.combine(
        retry_date, time(hour=DEFAULT_RETRY_HOUR_UTC), tzinfo=timezone.utc
    )
    if retry_at <= now:
        retry_at = now + timedelta(days=1)
    return retry_at.isoformat(timespec="seconds").replace("+00:00", "Z")


def classify_clock_state(
    fixture: Mapping[str, Any],
    *,
    publication_state: str = "",
    now_utc: datetime | None = None,
    expected_publication_after_days: int = DEFAULT_PUBLICATION_WINDOW_DAYS,
) -> dict[str, Any]:
    now = now_utc or datetime.now(timezone.utc)
    fixture_id = _text(fixture.get("fixture_id"))
    kickoff_date_text = _text(fixture.get("kickoff_date"))[:10]
    kickoff_date = _parse_date(kickoff_date_text)
    local = _text(fixture.get("kickoff_time_local"))
    zone = _text(fixture.get("kickoff_timezone"))
    expected_publication_date = (
        kickoff_date - timedelta(days=max(expected_publication_after_days, 0))
        if kickoff_date is not None
        else None
    )
    publication_window_open = bool(
        expected_publication_date is not None and now.date() >= expected_publication_date
    )

    if local and zone:
        state = VERIFIED_KICKOFF_UTC
        action = "NONE"
    elif local:
        state = TIME_PUBLISHED
        action = "RESOLVE_TIMEZONE"
    elif publication_state == "OFFICIAL_TIME_PUBLISHED_UNMATCHED":
        state = DATE_KNOWN
        action = "INVESTIGATE_FIXTURE_IDENTITY"
    elif publication_state == "OFFICIAL_TIME_PUBLISHED_UNPROMOTED":
        state = TIME_PUBLISHED
        action = "PROMOTE_KICKOFF_TIME"
    elif publication_state == "OFFICIAL_SOURCE_UNAVAILABLE":
        state = DATE_KNOWN
        action = "RETRY_OFFICIAL_SOURCE"
    elif publication_state == "OFFICIAL_DATE_ONLY":
        if publication_window_open:
            state = WAITING_FOR_OFFICIAL_TIME
            action = "RETRY_AFTER_PUBLICATION_WINDOW"
        else:
            state = NOT_YET_EXPECTED_TO_BE_PUBLISHED
            action = "SCHEDULE_FUTURE_CHECK"
    elif kickoff_date is not None:
        state = DATE_KNOWN
        action = "INVESTIGATE_OFFICIAL_SOURCE"
    else:
        state = NOT_PUBLISHED
        action = "INVESTIGATE_FIXTURE_IDENTITY"

    retry_after = ""
    if state in {
        WAITING_FOR_OFFICIAL_TIME,
        NOT_YET_EXPECTED_TO_BE_PUBLISHED,
        DATE_KNOWN,
    }:
        retry_after = _retry_after(now, kickoff_date, expected_publication_after_days)

    return {
        "fixture_id": fixture_id,
        "competition_id": _text(fixture.get("competition_id")),
        "kickoff_date": kickoff_date_text,
        "clock_state": state,
        "recovery_action": action,
        "recovery_owner": RECOVERY_OWNER,
        "publication_state": publication_state,
        "expected_publication_after_days": expected_publication_after_days,
        "expected_publication_date": (
            expected_publication_date.isoformat() if expected_publication_date else ""
        ),
        "retry_after_utc": retry_after,
    }


def recover_kickoff_clocks(
    fixtures: Iterable[Mapping[str, Any]],
    *,
    publication_states: Mapping[str, str] | None = None,
    publication_windows: Mapping[str, int] | None = None,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    states = publication_states or {}
    windows = publication_windows or {}
    results = [
        classify_clock_state(
            fixture,
            publication_state=states.get(_text(fixture.get("fixture_id")), ""),
            now_utc=now_utc,
            expected_publication_after_days=int(
                windows.get(_text(fixture.get("competition_id")), DEFAULT_PUBLICATION_WINDOW_DAYS)
            ),
        )
        for fixture in fixtures
    ]
    counts = Counter(row["clock_state"] for row in results)
    return {
        "schema_version": "kickoff-clock-recovery-v1",
        "summary": {
            "fixtures": len(results),
            "verified_kickoff_utc": counts[VERIFIED_KICKOFF_UTC],
            "time_published": counts[TIME_PUBLISHED],
            "waiting_for_official_time": counts[WAITING_FOR_OFFICIAL_TIME],
            "not_yet_expected_to_be_published": counts[NOT_YET_EXPECTED_TO_BE_PUBLISHED],
            "date_known": counts[DATE_KNOWN],
            "not_published": counts[NOT_PUBLISHED],
            "fixtures_with_future_retry": sum(bool(row["retry_after_utc"]) for row in results),
        },
        "fixtures": results,
    }
