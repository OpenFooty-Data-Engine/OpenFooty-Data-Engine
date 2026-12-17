"""Publication-aware kickoff clock recovery states.

A verified date is not a verified kickoff. This module separates the two so a
fixture with an unpublished clock is not sent back to the same source forever.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping

DATE_KNOWN = "DATE_KNOWN"
WAITING_FOR_OFFICIAL_TIME = "WAITING_FOR_OFFICIAL_TIME"
TIME_PUBLISHED = "TIME_PUBLISHED"
NOT_PUBLISHED = "NOT_PUBLISHED"
VERIFIED_KICKOFF_UTC = "VERIFIED_KICKOFF_UTC"

RECOVERY_OWNER = "OFFICIAL_SCHEDULE_WORKER"


def _text(value: object) -> str:
    return str(value or "").strip()


def classify_clock_state(
    fixture: Mapping[str, Any],
    *,
    publication_state: str = "",
    now_utc: datetime | None = None,
    expected_publication_after_days: int = 14,
) -> dict[str, Any]:
    fixture_id = _text(fixture.get("fixture_id"))
    kickoff_date = _text(fixture.get("kickoff_date"))[:10]
    local = _text(fixture.get("kickoff_time_local"))
    zone = _text(fixture.get("kickoff_timezone"))
    if local and zone:
        state = VERIFIED_KICKOFF_UTC
    elif local:
        state = TIME_PUBLISHED
    elif publication_state == "OFFICIAL_DATE_ONLY":
        state = WAITING_FOR_OFFICIAL_TIME
    elif publication_state == "NOT_YET_EXPECTED_TO_BE_PUBLISHED":
        state = WAITING_FOR_OFFICIAL_TIME
    elif kickoff_date:
        state = DATE_KNOWN
    else:
        state = NOT_PUBLISHED

    action = {
        VERIFIED_KICKOFF_UTC: "NONE",
        TIME_PUBLISHED: "RESOLVE_TIMEZONE",
        WAITING_FOR_OFFICIAL_TIME: "RETRY_AFTER_PUBLICATION_WINDOW",
        DATE_KNOWN: "INVESTIGATE_OFFICIAL_SOURCE",
        NOT_PUBLISHED: "INVESTIGATE_FIXTURE_IDENTITY",
    }[state]
    retry_after = ""
    if state == WAITING_FOR_OFFICIAL_TIME:
        now = now_utc or datetime.now(timezone.utc)
        retry_after = (
            now.replace(microsecond=0)
            .isoformat()
            .replace("+00:00", "Z")
        )
    return {
        "fixture_id": fixture_id,
        "kickoff_date": kickoff_date,
        "clock_state": state,
        "recovery_action": action,
        "recovery_owner": RECOVERY_OWNER,
        "publication_state": publication_state,
        "expected_publication_after_days": expected_publication_after_days,
        "retry_after_utc": retry_after,
    }


def recover_kickoff_clocks(
    fixtures: Iterable[Mapping[str, Any]],
    *,
    publication_states: Mapping[str, str] | None = None,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    states = publication_states or {}
    results = [
        classify_clock_state(
            fixture,
            publication_state=states.get(_text(fixture.get("fixture_id")), ""),
            now_utc=now_utc,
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
            "date_known": counts[DATE_KNOWN],
            "not_published": counts[NOT_PUBLISHED],
        },
        "fixtures": results,
    }
