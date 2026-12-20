"""Venue ownership classification shared by the queue, exchange and validators."""

from __future__ import annotations

from datetime import date
from typing import Iterable, Mapping

VENUE_CLASSIFICATIONS = ("HOME", "AWAY", "SECONDARY")
GROUND_TYPES = ("PRIMARY", "SECONDARY")


def clean(value: object) -> str:
    return str(value or "").strip()


def normalize_classification(value: object) -> str:
    return clean(value).upper()


def normalize_bool(value: object) -> str:
    text = clean(value).casefold()
    if text in {"true", "1", "yes"}:
        return "true"
    if text in {"false", "0", "no"}:
        return "false"
    return ""


def is_iso_date(value: object) -> bool:
    try:
        date.fromisoformat(clean(value))
        return True
    except ValueError:
        return False


def classify_venue(
    *,
    home_team_id: object,
    away_team_id: object,
    venue_owner_team_id: object,
    is_neutral_venue: object = "",
) -> str | None:
    """Return HOME, AWAY or SECONDARY, or None when the ground is unknown.

    A neutral flag alone is enough to classify SECONDARY. Without an owner and
    without a neutral flag the venue stays unresolved; it is never assumed to
    be secondary just because it is not the home team's ground.
    """
    home = clean(home_team_id)
    away = clean(away_team_id)
    owner = clean(venue_owner_team_id)
    if normalize_bool(is_neutral_venue) == "true":
        return "SECONDARY"
    if not owner:
        return None
    if home and owner == home:
        return "HOME"
    if away and owner == away:
        return "AWAY"
    return "SECONDARY"


def validate_fixture_venue(
    *,
    classification: object,
    owner_team_id: object = "",
    home_team_id: object = "",
    away_team_id: object = "",
    is_neutral_venue: object = "",
) -> list[str]:
    """Validate one fixture's venue classification against both team identities."""
    reasons: list[str] = []
    venue_class = normalize_classification(classification)
    owner = clean(owner_team_id)
    home = clean(home_team_id)
    away = clean(away_team_id)
    neutral = normalize_bool(is_neutral_venue)

    if not venue_class:
        return reasons
    if venue_class not in VENUE_CLASSIFICATIONS:
        reasons.append("UNKNOWN_VENUE_CLASSIFICATION")
    if clean(is_neutral_venue) and not neutral:
        reasons.append("INVALID_NEUTRAL_VENUE_FLAG")
    if neutral == "true" and venue_class != "SECONDARY":
        reasons.append("NEUTRAL_VENUE_REQUIRES_SECONDARY")

    if venue_class == "HOME":
        if not owner:
            reasons.append("VENUE_OWNER_REQUIRED_FOR_HOME")
        elif home and owner != home:
            reasons.append("VENUE_OWNER_MUST_BE_HOME_TEAM")
        elif not home:
            reasons.append("HOME_TEAM_REQUIRED")
    elif venue_class == "AWAY":
        if not owner:
            reasons.append("VENUE_OWNER_REQUIRED_FOR_AWAY")
        elif away and owner != away:
            reasons.append("VENUE_OWNER_MUST_BE_AWAY_TEAM")
        elif not away:
            reasons.append("AWAY_TEAM_REQUIRED")
    elif venue_class == "SECONDARY":
        if not owner and neutral != "true":
            reasons.append("SECONDARY_REQUIRES_OWNER_OR_NEUTRAL")

    return list(dict.fromkeys(reasons))


def validate_team_home_venue(
    *,
    ground_type: object,
    valid_from: object = "",
    valid_to: object = "",
    team_id: object = "",
    venue_id: object = "",
    venue_name: object = "",
) -> list[str]:
    """Validate one team_home_venues record."""
    reasons: list[str] = []
    ground = normalize_classification(ground_type)
    if ground not in GROUND_TYPES:
        reasons.append("UNKNOWN_GROUND_TYPE")
    if not clean(team_id):
        reasons.append("TEAM_ID_REQUIRED")
    if not clean(venue_id):
        reasons.append("VENUE_ID_REQUIRED")
    if not clean(venue_name):
        reasons.append("VENUE_NAME_REQUIRED")
    start, end = clean(valid_from), clean(valid_to)
    if start and not is_iso_date(start):
        reasons.append("VALID_FROM_NOT_A_DATE")
    if end and not is_iso_date(end):
        reasons.append("VALID_TO_NOT_A_DATE")
    if start and end and is_iso_date(start) and is_iso_date(end) and end < start:
        reasons.append("VALID_TO_BEFORE_VALID_FROM")
    return list(dict.fromkeys(reasons))


def validate_venue_batch(
    rows: Iterable[Mapping[str, object]],
    *,
    context: Mapping[str, Mapping[str, object]] | None = None,
) -> dict[str, list[str]]:
    """Flag fixture venue classifications that contradict the team identities."""
    values: dict[str, dict[str, str]] = {}
    for row in rows:
        entity = clean(row.get("entity_key"))
        field = clean(row.get("field_name"))
        if entity and field:
            values.setdefault(entity, {})[field] = clean(row.get("proposed_value"))
    conflicts: dict[str, list[str]] = {}
    for entity, fields in values.items():
        classification = fields.get("venue_classification", "")
        if not classification:
            continue
        entity_context = (context or {}).get(entity, {})
        reasons = validate_fixture_venue(
            classification=classification,
            owner_team_id=fields.get("venue_owner_team_id", ""),
            home_team_id=entity_context.get("home_team_id", ""),
            away_team_id=entity_context.get("away_team_id", ""),
            is_neutral_venue=fields.get("is_neutral_venue", ""),
        )
        if reasons:
            conflicts[entity] = reasons
    return conflicts


def validate_team_home_venue_registry(
    records: Iterable[Mapping[str, object]],
) -> dict[str, list[str]]:
    """Flag two teams claiming the same PRIMARY venue in one season.

    A shared ground is not rejected: it is flagged so the operator can confirm
    the tenancy arrangement instead of the engine assuming one owner.
    """
    groups: dict[tuple[str, str], list[tuple[str, str]]] = {}
    for record in records:
        if normalize_classification(record.get("ground_type")) != "PRIMARY":
            continue
        entity = clean(record.get("entity_key"))
        season = clean(record.get("season_id"))
        venue = clean(record.get("venue_id"))
        team = clean(record.get("team_id"))
        if entity and season and venue and team:
            groups.setdefault((season, venue), []).append((entity, team))
    conflicts: dict[str, list[str]] = {}
    for members in groups.values():
        if len({team for _, team in members}) > 1:
            for entity, _ in members:
                conflicts[entity] = ["SHARED_PRIMARY_GROUND_REQUIRES_VERIFICATION"]
    return conflicts
