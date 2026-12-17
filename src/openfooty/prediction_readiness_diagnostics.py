"""Explain prediction readiness with independent dimensions and blocker owners."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from typing import Any, Iterable, Mapping
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DIMENSIONS = (
    "fixture_identity",
    "schedule_date",
    "kickoff_clock",
    "timezone",
    "lifecycle",
    "venue",
    "historical_data",
    "provenance",
)

RECOVERY_OWNERS = {
    "MISSING_FIXTURE_IDENTITY": "IDENTITY_REVIEW_WORKER",
    "MISSING_SCHEDULE_DATE": "OFFICIAL_SCHEDULE_WORKER",
    "MISSING_KICKOFF_CLOCK": "OFFICIAL_SCHEDULE_WORKER",
    "MISSING_TIMEZONE": "TIMEZONE_RESOLVER",
    "UNKNOWN_LIFECYCLE": "STATUS_RECONCILIATION_WORKER",
    "LIFECYCLE_NOT_ELIGIBLE": "STATUS_RECONCILIATION_WORKER",
    "HISTORICAL_FEATURE_COVERAGE_UNMEASURED": "FEATURE_COLLECTION_WORKER",
    "KICKOFF_DATE_IN_PAST": "PAST_FIXTURE_RECONCILIATION_WORKER",
    "INSUFFICIENT_HISTORY": "FEATURE_COLLECTION_WORKER",
    "MISSING_FIELD_PROVENANCE": "PROVENANCE_BACKFILL",
    "MISSING_VENUE": "OFFICIAL_SCHEDULE_WORKER",
}

PRIMARY_ORDER = (
    "MISSING_FIXTURE_IDENTITY",
    "MISSING_SCHEDULE_DATE",
    "KICKOFF_DATE_IN_PAST",
    "MISSING_KICKOFF_CLOCK",
    "MISSING_TIMEZONE",
    "UNKNOWN_LIFECYCLE",
    "LIFECYCLE_NOT_ELIGIBLE",
    "INSUFFICIENT_HISTORY",
    "HISTORICAL_FEATURE_COVERAGE_UNMEASURED",
    "MISSING_VENUE",
    "MISSING_FIELD_PROVENANCE",
)

KNOWN_STATUSES = {
    "scheduled", "live", "halftime", "completed", "postponed",
    "cancelled", "canceled", "abandoned", "suspended", "delayed",
}
ELIGIBLE_LIFECYCLE_STATUSES = frozenset({"scheduled"})


def _text(value: object) -> str:
    return str(value or "").strip()


def _valid_zone(value: str) -> bool:
    try:
        ZoneInfo(value)
        return True
    except (ZoneInfoNotFoundError, ValueError):
        return False


def assess_fixture(
    fixture: Mapping[str, Any],
    *,
    now_utc: datetime | None = None,
    history_features: int | None = None,
    minimum_history_features: int = 1,
    require_history: bool = False,
    require_venue: bool = False,
    current_provenance_fields: set[str] | None = None,
    has_field_provenance: bool = False,
    required_provenance_fields: tuple[str, ...] = ("status",),
) -> dict[str, Any]:
    today = (now_utc or datetime.now(timezone.utc)).date()
    fixture_id = _text(fixture.get("fixture_id"))
    kickoff_date = _text(fixture.get("kickoff_date"))[:10]
    local = _text(fixture.get("kickoff_time_local"))
    zone = _text(fixture.get("kickoff_timezone"))
    status = _text(fixture.get("status")).casefold()
    venue = _text(fixture.get("venue"))
    source_id = _text(fixture.get("source_id"))
    source_url = _text(fixture.get("source_url"))
    try:
        date_valid = date.fromisoformat(kickoff_date) >= today
    except ValueError:
        date_valid = False
    try:
        past = date.fromisoformat(kickoff_date) < today
    except ValueError:
        past = False

    history_measured = history_features is not None
    history_sufficient = bool(
        history_measured and int(history_features) >= minimum_history_features
    )
    provenance_fields = current_provenance_fields or set()
    provenance_ok = bool(source_id and source_url)
    if provenance_ok and has_field_provenance:
        provenance_ok = set(required_provenance_fields).issubset(provenance_fields)
    dimensions = {
        "fixture_identity": bool(
            fixture_id and _text(fixture.get("home_team_id")) and _text(fixture.get("away_team_id"))
        ),
        "schedule_date": date_valid or past,
        "kickoff_clock": bool(local),
        "timezone": bool(zone and _valid_zone(zone)),
        "lifecycle": status in KNOWN_STATUSES,
        "venue": bool(venue) or not require_venue,
        "historical_data": history_sufficient,
        "provenance": provenance_ok,
    }

    blockers: list[str] = []
    if not dimensions["fixture_identity"]:
        blockers.append("MISSING_FIXTURE_IDENTITY")
    if not dimensions["schedule_date"]:
        blockers.append("MISSING_SCHEDULE_DATE")
    if past:
        blockers.append("KICKOFF_DATE_IN_PAST")
    if not dimensions["kickoff_clock"]:
        blockers.append("MISSING_KICKOFF_CLOCK")
    if not dimensions["timezone"]:
        blockers.append("MISSING_TIMEZONE")
    if not dimensions["lifecycle"]:
        blockers.append("UNKNOWN_LIFECYCLE")
    elif status not in ELIGIBLE_LIFECYCLE_STATUSES:
        blockers.append("LIFECYCLE_NOT_ELIGIBLE")
    if require_history and not history_measured:
        blockers.append("HISTORICAL_FEATURE_COVERAGE_UNMEASURED")
    elif history_measured and not history_sufficient:
        blockers.append("INSUFFICIENT_HISTORY")
    if require_venue and not dimensions["venue"]:
        blockers.append("MISSING_VENUE")
    if not provenance_ok:
        blockers.append("MISSING_FIELD_PROVENANCE")

    primary = next((name for name in PRIMARY_ORDER if name in blockers), "")
    secondary = [name for name in blockers if name != primary]
    return {
        "fixture_id": fixture_id,
        "competition_id": _text(fixture.get("competition_id")),
        "dimensions": dimensions,
        "primary_blocker": primary,
        "secondary_blockers": secondary,
        "recoverable": primary not in {"MISSING_FIXTURE_IDENTITY", "MISSING_SCHEDULE_DATE"}
        and bool(primary),
        "recovery_owner": RECOVERY_OWNERS.get(primary, ""),
        "prediction_ready": not blockers,
    }


def diagnose_prediction_readiness(
    fixtures: Iterable[Mapping[str, Any]],
    *,
    now_utc: datetime | None = None,
    history_features: Mapping[str, int] | None = None,
    minimum_history_features: int = 1,
    require_history: bool = False,
    require_venue: bool = False,
    provenance_rows: Iterable[Mapping[str, Any]] = (),
    required_provenance_fields: tuple[str, ...] = ("status",),
) -> dict[str, Any]:
    by_fixture: dict[str, set[str]] = defaultdict(set)
    for row in provenance_rows:
        if _text(row.get("provenance_status")) in {"VERIFIED", "PROVISIONAL"}:
            by_fixture[_text(row.get("fixture_id"))].add(_text(row.get("field_name")))
    assessments = [
        assess_fixture(
            fixture,
            now_utc=now_utc,
            history_features=(history_features or {}).get(_text(fixture.get("fixture_id"))),
            minimum_history_features=minimum_history_features,
            require_history=require_history,
            require_venue=require_venue,
            current_provenance_fields=by_fixture.get(_text(fixture.get("fixture_id")), set()),
            has_field_provenance=_text(fixture.get("fixture_id")) in by_fixture,
            required_provenance_fields=required_provenance_fields,
        )
        for fixture in fixtures
    ]
    blocker_counts = Counter(
        row["primary_blocker"] for row in assessments if row["primary_blocker"]
    )
    by_competition: dict[str, dict[str, int]] = defaultdict(
        lambda: {"fixtures": 0, "ready": 0, "blocked": 0}
    )
    for row in assessments:
        bucket = by_competition[row["competition_id"] or "unknown"]
        bucket["fixtures"] += 1
        bucket["ready" if row["prediction_ready"] else "blocked"] += 1
    return {
        "schema_version": "prediction-readiness-diagnostics-v1",
        "summary": {
            "fixtures_assessed": len(assessments),
            "prediction_ready": sum(1 for row in assessments if row["prediction_ready"]),
            "blocked": sum(1 for row in assessments if not row["prediction_ready"]),
            "primary_blockers": dict(sorted(blocker_counts.items())),
            "dimensions": list(DIMENSIONS),
            "require_history": require_history,
            "require_venue": require_venue,
        },
        "by_competition": dict(sorted(by_competition.items())),
        "fixtures": assessments,
    }



def history_feature_counts(
    fixtures: Iterable[Mapping[str, Any]],
    results: Iterable[Mapping[str, Any]],
) -> dict[str, int]:
    """Count prior validated results for both clubs before each fixture date."""
    rows = list(fixtures)
    by_id = {
        _text(fixture.get("fixture_id")): fixture
        for fixture in rows
        if _text(fixture.get("fixture_id"))
    }
    completed: dict[str, list[str]] = defaultdict(list)
    for result in results:
        if _text(result.get("result_status")).casefold() != "final":
            continue
        if not (
            _text(result.get("home_score")).isdigit()
            and _text(result.get("away_score")).isdigit()
        ):
            continue
        fixture = by_id.get(_text(result.get("fixture_id")))
        if fixture is None:
            continue
        kickoff_date = _text(fixture.get("kickoff_date"))[:10]
        if not kickoff_date:
            continue
        for side in ("home_team_id", "away_team_id"):
            team_id = _text(fixture.get(side))
            if team_id:
                completed[team_id].append(kickoff_date)
    for dates in completed.values():
        dates.sort()
    counts: dict[str, int] = {}
    for fixture in rows:
        fixture_id = _text(fixture.get("fixture_id"))
        kickoff_date = _text(fixture.get("kickoff_date"))[:10]
        if not fixture_id or not kickoff_date:
            continue
        prior = []
        for side in ("home_team_id", "away_team_id"):
            team_id = _text(fixture.get(side))
            dates = completed.get(team_id, [])
            prior.append(sum(1 for value in dates if value < kickoff_date))
        counts[fixture_id] = min(prior) if prior else 0
    return counts
