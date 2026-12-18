"""Explain every missing kickoff clock without inventing a time."""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timezone
from difflib import SequenceMatcher
from typing import Any, Iterable, Mapping

from .identity_review import club_key
from .kickoff_clock_recovery import classify_clock_state

OFFICIAL_TIME_PUBLISHED_UNMATCHED = "OFFICIAL_TIME_PUBLISHED_UNMATCHED"
OFFICIAL_TIME_PUBLISHED_UNPROMOTED = "OFFICIAL_TIME_PUBLISHED_UNPROMOTED"
OFFICIAL_DATE_ONLY = "OFFICIAL_DATE_ONLY"
OFFICIAL_DATE_ONLY_PENDING = "OFFICIAL_DATE_ONLY_PENDING"
NOT_YET_EXPECTED_TO_BE_PUBLISHED = "NOT_YET_EXPECTED_TO_BE_PUBLISHED"
OFFICIAL_SOURCE_UNAVAILABLE = "OFFICIAL_SOURCE_UNAVAILABLE"
SOURCE_NOT_COVERED = "SOURCE_NOT_COVERED"
CANONICAL_DATE_CONFLICT = "CANONICAL_DATE_CONFLICT"
TIMEZONE_UNRESOLVED = "TIMEZONE_UNRESOLVED"
IDENTITY_AMBIGUOUS = "IDENTITY_AMBIGUOUS"
IDENTITY_UNRESOLVED_OFFICIAL_PUBLICATION = "IDENTITY_UNRESOLVED_OFFICIAL_PUBLICATION"
GENUINELY_UNPUBLISHED = "GENUINELY_UNPUBLISHED"

RECOVERY_OWNER = {
    OFFICIAL_TIME_PUBLISHED_UNMATCHED: "IDENTITY_REVIEW_WORKER",
    OFFICIAL_TIME_PUBLISHED_UNPROMOTED: "PROMOTION_WORKER",
    OFFICIAL_DATE_ONLY_PENDING: "OFFICIAL_SCHEDULE_WORKER",
    NOT_YET_EXPECTED_TO_BE_PUBLISHED: "OFFICIAL_SCHEDULE_WORKER",
    OFFICIAL_SOURCE_UNAVAILABLE: "SOURCE_OPERATIONS_WORKER",
    SOURCE_NOT_COVERED: "SOURCE_QUALIFICATION_WORKER",
    CANONICAL_DATE_CONFLICT: "DATE_RECONCILIATION_WORKER",
    TIMEZONE_UNRESOLVED: "TIMEZONE_RESOLVER",
    IDENTITY_AMBIGUOUS: "IDENTITY_REVIEW_WORKER",
    IDENTITY_UNRESOLVED_OFFICIAL_PUBLICATION: "IDENTITY_REVIEW_WORKER",
    GENUINELY_UNPUBLISHED: "OFFICIAL_SCHEDULE_WORKER",
}


def _text(value: object) -> str:
    return str(value or "").strip()


def _same_club(left: object, right: object) -> bool:
    a = club_key(left)
    b = club_key(right)
    if not (a and b):
        return False
    if a == b:
        return True
    if (a.startswith(b) or b.startswith(a)) and abs(len(a) - len(b)) <= 12:
        return True
    return SequenceMatcher(None, a, b).ratio() >= 0.88


def _date(value: object) -> date | None:
    try:
        return date.fromisoformat(_text(value)[:10])
    except ValueError:
        return None


def _events_for_fixture(
    fixture_id: str,
    events: Iterable[Mapping[str, Any]],
) -> list[Mapping[str, Any]]:
    return [
        event for event in events
        if fixture_id in (event.get("candidate_fixture_ids") or [])
    ]


def _event_for_fixture(
    fixture_id: str,
    events: Iterable[Mapping[str, Any]],
) -> Mapping[str, Any] | None:
    matched = _events_for_fixture(fixture_id, events)
    return matched[0] if len(matched) == 1 else None


def _is_midnight_utc(value: object) -> bool:
    text = _text(value)
    return text.endswith("T00:00:00Z") or text.endswith("T00:00:00+00:00")


def publication_states_from_observations(
    observations: Iterable[Mapping[str, Any]],
    *,
    date_only_keys: Iterable[tuple[str, str]] = (),
) -> dict[str, str]:
    """Classify mapped kickoff observations without treating date-only UTC as a time.

    Some providers emit ``T00:00:00Z`` for a fixture whose kickoff time has not
    been published. If the same source record also carries a ``kickoff_date``
    observation, the UTC value is a date placeholder, not a published clock.
    """
    rows = list(observations)
    date_only_utc_keys = set(date_only_keys)
    date_only_utc_keys.update({
        (_text(row.get("source_id")), _text(row.get("source_record_id")))
        for row in rows
        if _text(row.get("field_name")) == "kickoff_date"
    })
    time_fixtures: set[str] = set()
    date_fixtures: set[str] = set()
    for row in rows:
        fixture_id = _text(row.get("entity_key"))
        if not fixture_id:
            continue
        field_name = _text(row.get("field_name"))
        if field_name == "kickoff_utc":
            key = (_text(row.get("source_id")), _text(row.get("source_record_id")))
            if (
                _is_midnight_utc(row.get("observed_value"))
                and key[0]
                and key[1]
                and key in date_only_utc_keys
            ):
                date_fixtures.add(fixture_id)
            else:
                time_fixtures.add(fixture_id)
        elif field_name == "kickoff_time_local":
            time_fixtures.add(fixture_id)
        elif field_name == "kickoff_date":
            date_fixtures.add(fixture_id)
    states = {
        fixture_id: OFFICIAL_DATE_ONLY
        for fixture_id in date_fixtures - time_fixtures
    }
    states.update(
        {fixture_id: OFFICIAL_TIME_PUBLISHED_UNPROMOTED for fixture_id in time_fixtures}
    )
    return states


def build_kickoff_publication_audit(
    fixtures: Iterable[Mapping[str, Any]],
    *,
    publication_states: Mapping[str, str] | None = None,
    identity_events: Iterable[Mapping[str, Any]] = (),
    observations: Iterable[Mapping[str, Any]] = (),
    teams: Iterable[Mapping[str, Any]] = (),
    official_source_ids: Iterable[str] = (),
    source_statuses: Mapping[str, str] | None = None,
    covered_competitions: Iterable[str] = (),
    publication_windows: Mapping[str, int] | None = None,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    now = now_utc or datetime.now(timezone.utc)
    states = publication_states or {}
    statuses = source_statuses or {}
    windows = publication_windows or {}
    covered = set(covered_competitions)
    official_ids = set(official_source_ids)
    events = [
        event
        for event in identity_events
        if not official_ids or _text(event.get("source_id")) in official_ids
    ]
    for observation in observations:
        events.append({
            "source_id": _text(observation.get("source_id")),
            "source_record_id": _text(
                observation.get("source_record_id") or observation.get("entity_key")
            ),
            "source_url": _text(observation.get("source_url")),
            "competition_id": _text(observation.get("competition_id")),
            "season_id": _text(
                observation.get("season_id") or observation.get("source_season_id")
            ),
            "home_team": _text(observation.get("home_team")),
            "away_team": _text(observation.get("away_team")),
            "kickoff_date": _text(observation.get("kickoff_date"))[:10],
            "kickoff_utc": _text(observation.get("kickoff_utc")),
            "has_official_kickoff": bool(_text(observation.get("kickoff_utc"))),
            "candidate_fixture_ids": [],
            "candidate_count": 0,
            "identity_basis": "SOURCE_OBSERVATION",
        })
    team_names = {
        _text(row.get("team_id")): club_key(row.get("name")) for row in teams
    }
    events_by_teams_date: dict[tuple[str, str, str], list[Mapping[str, Any]]] = {}
    official_dates: dict[str, list[date]] = {}
    for event in events:
        key = (
            _text(event.get("kickoff_date"))[:10],
            club_key(event.get("home_team")),
            club_key(event.get("away_team")),
        )
        if all(key):
            events_by_teams_date.setdefault(key, []).append(event)
        event_date = _date(event.get("kickoff_date"))
        if event_date is not None:
            official_dates.setdefault(
                _text(event.get("competition_id")), []
            ).append(event_date)
    rows: list[dict[str, Any]] = []
    for fixture in fixtures:
        fixture_id = _text(fixture.get("fixture_id"))
        local = _text(fixture.get("kickoff_time_local"))
        zone = _text(fixture.get("kickoff_timezone"))
        if local and zone:
            continue
        competition = _text(fixture.get("competition_id"))
        matched_events = _events_for_fixture(fixture_id, events)
        event = matched_events[0] if len(matched_events) == 1 else None
        candidate_count = len(matched_events) if matched_events else 0
        if event is None:
            home = team_names.get(_text(fixture.get("home_team_id")), "")
            away = team_names.get(_text(fixture.get("away_team_id")), "")
            date_text = _text(fixture.get("kickoff_date"))[:10]
            same_date = events_by_teams_date.get((date_text, home, away), [])
            if len(same_date) == 1:
                event = same_date[0]
                candidate_count = max(candidate_count, 1)
            elif len(same_date) > 1:
                candidate_count = len(same_date)
            if event is None:
                fixture_date = _date(date_text)
                nearby = []
                for candidate in events:
                    candidate_date = _date(candidate.get("kickoff_date"))
                    if fixture_date is None or candidate_date is None:
                        continue
                    if abs((candidate_date - fixture_date).days) > 4:
                        continue
                    if _same_club(candidate.get("home_team"), home) and _same_club(
                        candidate.get("away_team"), away
                    ):
                        nearby.append(candidate)
                if len(nearby) == 1:
                    event = nearby[0]
                    candidate_count = max(candidate_count, 1)
                elif len(nearby) > 1:
                    candidate_count = len(nearby)
        publication_state = states.get(fixture_id, "")
        window = int(windows.get(competition, 14))
        clock = classify_clock_state(
            fixture,
            publication_state=publication_state,
            now_utc=now,
            expected_publication_after_days=window,
        )

        if local and not zone:
            classification = TIMEZONE_UNRESOLVED
        elif event is not None and _text(event.get("kickoff_date"))[:10] and (
            _text(event.get("kickoff_date"))[:10] != _text(fixture.get("kickoff_date"))[:10]
        ):
            classification = CANONICAL_DATE_CONFLICT
        elif publication_state == OFFICIAL_TIME_PUBLISHED_UNPROMOTED:
            classification = OFFICIAL_TIME_PUBLISHED_UNPROMOTED
        elif event is not None and event.get("has_official_kickoff"):
            classification = OFFICIAL_TIME_PUBLISHED_UNMATCHED
        elif candidate_count > 1:
            classification = IDENTITY_AMBIGUOUS
        elif publication_state == "OFFICIAL_DATE_ONLY":
            if clock["clock_state"] == NOT_YET_EXPECTED_TO_BE_PUBLISHED:
                classification = NOT_YET_EXPECTED_TO_BE_PUBLISHED
            else:
                classification = OFFICIAL_DATE_ONLY_PENDING
        elif statuses.get(competition) == OFFICIAL_SOURCE_UNAVAILABLE:
            classification = OFFICIAL_SOURCE_UNAVAILABLE
        elif competition not in covered:
            classification = SOURCE_NOT_COVERED
        elif event is not None:
            classification = OFFICIAL_DATE_ONLY_PENDING
        else:
            fixture_date = _date(_text(fixture.get("kickoff_date"))[:10])
            nearby_official_date = bool(
                fixture_date is not None
                and any(
                    abs((value - fixture_date).days) <= 14
                    for value in official_dates.get(competition, [])
                )
            )
            classification = (
                IDENTITY_UNRESOLVED_OFFICIAL_PUBLICATION
                if nearby_official_date
                else GENUINELY_UNPUBLISHED
            )

        rows.append({
            "fixture_id": fixture_id,
            "competition_id": competition,
            "season_id": _text(fixture.get("season_id")),
            "kickoff_date": _text(fixture.get("kickoff_date"))[:10],
            "classification": classification,
            "recovery_owner": RECOVERY_OWNER[classification],
            "publication_state": publication_state,
            "clock_state": clock["clock_state"],
            "retry_after_utc": clock["retry_after_utc"],
            "expected_publication_date": clock["expected_publication_date"],
            "official_event": {
                "source_id": _text((event or {}).get("source_id")),
                "source_record_id": _text((event or {}).get("source_record_id")),
                "source_url": _text((event or {}).get("source_url")),
                "competition_id": _text((event or {}).get("competition_id")),
                "season_id": _text((event or {}).get("season_id")),
                "home_team": _text((event or {}).get("home_team")),
                "away_team": _text((event or {}).get("away_team")),
                "kickoff_date": _text((event or {}).get("kickoff_date")),
                "kickoff_utc": _text((event or {}).get("kickoff_utc")),
                "has_official_kickoff": bool((event or {}).get("has_official_kickoff")),
                "candidate_count": candidate_count,
                "identity_basis": _text(
                    (event or {}).get("matching_evidence")
                    or (event or {}).get("identity_basis")
                ),
            },
        })

    counts = Counter(row["classification"] for row in rows)
    by_competition: dict[str, dict[str, int]] = {}
    for row in rows:
        bucket = by_competition.setdefault(
            row["competition_id"] or "unknown", {"fixtures": 0}
        )
        bucket["fixtures"] += 1
        bucket[row["classification"]] = bucket.get(row["classification"], 0) + 1
    return {
        "schema_version": "kickoff-publication-audit-v1",
        "generated_at_utc": now.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "summary": {
            "fixtures_missing_clock": len(rows),
            **dict(sorted(counts.items())),
        },
        "by_competition": dict(sorted(by_competition.items())),
        "fixtures": rows,
    }
