"""Classify canonical date conflicts without silently changing a fixture date."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import date, datetime, timezone
from typing import Any, Iterable, Mapping
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

SAME_INSTANT_DIFFERENT_LOCAL_DATE = "SAME_INSTANT_DIFFERENT_LOCAL_DATE"
OFFICIAL_DATE_CORRECTION = "OFFICIAL_DATE_CORRECTION"
CANONICAL_DATE_STALE = "CANONICAL_DATE_STALE"
FIXTURE_IDENTITY_MISMATCH = "FIXTURE_IDENTITY_MISMATCH"
COMPETITION_SCOPE_MISMATCH = "COMPETITION_SCOPE_MISMATCH"
UNRESOLVED_TIMEZONE = "UNRESOLVED_TIMEZONE"
UNRESOLVED_OFFICIAL_CONFLICT = "UNRESOLVED_OFFICIAL_CONFLICT"


def _text(value: object) -> str:
    return str(value or "").strip()


def _date(value: object) -> date | None:
    try:
        return date.fromisoformat(_text(value)[:10])
    except ValueError:
        return None


def _instant(value: object) -> datetime | None:
    text = _text(value)
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def _local_instant(fixture: Mapping[str, Any]) -> datetime | None:
    local = _text(fixture.get("kickoff_time_local"))
    zone = _text(fixture.get("kickoff_timezone"))
    day = _date(fixture.get("kickoff_date"))
    if not (local and zone and day):
        return None
    try:
        zone_info = ZoneInfo(zone)
        clock = datetime.fromisoformat(f"{day.isoformat()}T{local}")
    except (ValueError, ZoneInfoNotFoundError):
        return None
    if clock.tzinfo is not None:
        return clock.astimezone(timezone.utc)
    return clock.replace(tzinfo=zone_info).astimezone(timezone.utc)


def _observation_lookup(observations: Iterable[Mapping[str, Any]]) -> dict[tuple[str, str], Mapping[str, Any]]:
    found = {}
    for row in observations:
        key = (
            _text(row.get("source_id")),
            _text(row.get("source_record_id") or row.get("entity_key")),
        )
        if all(key):
            found[key] = row
    return found


def build_date_conflict_investigation(
    fixtures: Iterable[Mapping[str, Any]],
    audit: Mapping[str, Any],
    *,
    observations: Iterable[Mapping[str, Any]] = (),
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    fixture_by_id = {
        _text(row.get("fixture_id")): dict(row)
        for row in fixtures
        if _text(row.get("fixture_id"))
    }
    observation_by_event = _observation_lookup(observations)
    cases = []
    for row in audit.get("fixtures", []):
        if not isinstance(row, Mapping) or row.get("classification") != "CANONICAL_DATE_CONFLICT":
            continue
        fixture_id = _text(row.get("fixture_id"))
        fixture = fixture_by_id.get(fixture_id, {})
        event = row.get("official_event") or {}
        official_date = _date(event.get("kickoff_date"))
        fixture_date = _date(fixture.get("kickoff_date") or row.get("kickoff_date"))
        official_utc = _instant(event.get("kickoff_utc"))
        local_utc = _local_instant(fixture)
        observation = observation_by_event.get(
            (_text(event.get("source_id")), _text(event.get("source_record_id"))), {}
        )
        competition_matches = _text(row.get("competition_id")) == _text(fixture.get("competition_id"))
        identity_exact = bool(
            _text(event.get("source_record_id"))
            and _text(event.get("source_url"))
            and _text(event.get("source_id"))
        )
        if not competition_matches:
            outcome = COMPETITION_SCOPE_MISMATCH
            action = "Verify the canonical competition/season scope before any date decision."
        elif not identity_exact:
            outcome = FIXTURE_IDENTITY_MISMATCH
            action = "Resolve the fixture identity first; do not compare dates across unmatched events."
        elif official_utc is not None and local_utc is not None and official_utc == local_utc:
            outcome = SAME_INSTANT_DIFFERENT_LOCAL_DATE
            action = "Keep the instant; correct only the local display/date conversion."
        elif official_date is not None and fixture_date is not None and official_date != fixture_date:
            official_retrieved = _instant(
                observation.get("retrieved_at_utc") or event.get("retrieved_at_utc")
            )
            fixture_retrieved = _instant(fixture.get("retrieved_at_utc"))
            if (
                official_retrieved is not None
                and fixture_retrieved is not None
                and official_retrieved > fixture_retrieved
            ):
                outcome = CANONICAL_DATE_STALE
                action = "Queue an owner-reviewed correction; preserve both observations."
            else:
                outcome = UNRESOLVED_OFFICIAL_CONFLICT
                action = "Retain the conflict and collect an explicit correction or newer authority observation."
        elif official_utc is not None and local_utc is None:
            outcome = UNRESOLVED_TIMEZONE
            action = "Resolve the fixture timezone before comparing the date."
        else:
            outcome = UNRESOLVED_OFFICIAL_CONFLICT
            action = "Retain the conflict pending explicit official evidence."
        payload = json.dumps(
            {"audit": dict(row), "fixture": fixture},
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        cases.append({
            "case_id": f"date-conflict:{hashlib.sha256(payload).hexdigest()[:20]}",
            "fixture_id": fixture_id,
            "competition_id": _text(row.get("competition_id")),
            "season_id": _text(row.get("season_id")),
            "canonical_date": _text(fixture.get("kickoff_date") or row.get("kickoff_date"))[:10],
            "canonical_local_clock": _text(fixture.get("kickoff_time_local")),
            "canonical_timezone": _text(fixture.get("kickoff_timezone")),
            "canonical_utc_from_local": local_utc.isoformat().replace("+00:00", "Z") if local_utc else "",
            "official_date": _text(event.get("kickoff_date"))[:10],
            "official_kickoff_utc": _text(event.get("kickoff_utc")),
            "official_source_id": _text(event.get("source_id")),
            "official_source_record_id": _text(event.get("source_record_id")),
            "official_source_url": _text(event.get("source_url")),
            "official_retrieved_at_utc": _text(observation.get("retrieved_at_utc")),
            "canonical_retrieved_at_utc": _text(fixture.get("retrieved_at_utc")),
            "outcome": outcome,
            "recommended_action": action,
            "identity_exact": identity_exact,
            "competition_scope_matches": competition_matches,
            "evidence_hash": hashlib.sha256(payload).hexdigest(),
        })
    counts = Counter(case["outcome"] for case in cases)
    return {
        "schema_version": "date-conflict-investigation-v1",
        "generated_at_utc": (now_utc or datetime.now(timezone.utc))
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z"),
        "summary": {
            "cases": len(cases),
            "by_outcome": dict(sorted(counts.items())),
            "timezone_only": counts.get(SAME_INSTANT_DIFFERENT_LOCAL_DATE, 0),
            "stale_canonical": counts.get(CANONICAL_DATE_STALE, 0),
            "identity_mismatch": counts.get(FIXTURE_IDENTITY_MISMATCH, 0),
            "unresolved": counts.get(UNRESOLVED_OFFICIAL_CONFLICT, 0)
            + counts.get(UNRESOLVED_TIMEZONE, 0),
        },
        "cases": cases,
    }
