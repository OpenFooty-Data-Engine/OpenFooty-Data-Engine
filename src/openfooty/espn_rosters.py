"""Normalize ESPN roster payloads into the canonical players dataset."""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime
from typing import Any, Iterable, Mapping

SOURCE_ID = "espn"
PARSER_VERSION = "espn-roster-v1"
PLAYER_NAMESPACE = uuid.UUID("6f9619ff-8b86-d011-b42d-00c04fc964ff")


class EspnRosterError(ValueError):
    """The roster payload cannot be safely normalized."""


def _clean(value: object) -> str:
    return str(value or "").strip()


def _require_text(value: object, name: str) -> str:
    text = _clean(value)
    if not text:
        raise EspnRosterError(f"{name} is required")
    return text


def _validate_url(value: object) -> str:
    url = _require_text(value, "source_url")
    if not url.startswith("https://"):
        raise EspnRosterError("source_url must be an HTTPS URL")
    return url


def _validate_timestamp(value: object) -> str:
    text = _require_text(value, "retrieved_at_utc")
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as error:
        raise EspnRosterError("retrieved_at_utc must be ISO-8601") from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise EspnRosterError("retrieved_at_utc must include a timezone")
    return text


def _position(athlete: Mapping[str, Any]) -> str:
    position = athlete.get("position")
    if isinstance(position, Mapping):
        return _clean(position.get("abbreviation") or position.get("name"))
    return _clean(position)


def _status_detail(athlete: Mapping[str, Any]) -> str:
    status = athlete.get("status")
    if isinstance(status, Mapping):
        return _clean(status.get("type") or status.get("name") or status.get("abbreviation"))
    return _clean(status)


def _roster_status(detail: str) -> str:
    normalized = detail.casefold()
    if normalized in {"inactive", "waived", "released", "out"}:
        return "inactive"
    if normalized:
        return "active"
    return "unknown"


def _nationality(athlete: Mapping[str, Any]) -> str:
    nationality = _clean(athlete.get("citizenship"))
    if nationality:
        return nationality
    birthplace = athlete.get("birthPlace")
    if isinstance(birthplace, Mapping):
        return _clean(birthplace.get("country") or birthplace.get("countryAbbreviation"))
    return ""


def _date_of_birth(athlete: Mapping[str, Any]) -> str:
    value = _clean(athlete.get("dateOfBirth"))
    if len(value) >= 10 and value[4:5] == "-" and value[7:8] == "-":
        return value[:10]
    return value


def player_id_for(athlete_id: str) -> str:
    """Return the stable canonical player UUID for one ESPN athlete ID."""
    return str(uuid.uuid5(PLAYER_NAMESPACE, f"{SOURCE_ID}:player:{athlete_id}"))


def parse_espn_roster(
    payload: Mapping[str, Any],
    *,
    canonical_team_id: str,
    season_id: str,
    source_url: str,
    retrieved_at_utc: str,
    strict: bool = False,
) -> list[dict[str, str]]:
    """Normalize one ESPN roster response without inventing missing fields."""
    if not isinstance(payload, Mapping):
        raise EspnRosterError("roster payload must be an object")
    team_id = _require_text(canonical_team_id, "canonical_team_id")
    season = _require_text(season_id, "season_id")
    url = _validate_url(source_url)
    retrieved = _validate_timestamp(retrieved_at_utc)
    athletes = payload.get("athletes", payload.get("items"))
    if not isinstance(athletes, list):
        raise EspnRosterError("roster payload must contain an athletes array")

    rows: list[dict[str, str]] = []
    for athlete in athletes:
        if not isinstance(athlete, Mapping):
            if strict:
                raise EspnRosterError("roster athlete must be an object")
            continue
        athlete_id = _clean(athlete.get("id"))
        name = _clean(athlete.get("fullName") or athlete.get("displayName"))
        if not athlete_id or not name:
            if strict:
                raise EspnRosterError("roster athlete requires id and name")
            continue
        raw = json.dumps(dict(athlete), sort_keys=True, ensure_ascii=False, default=str)
        status_detail = _status_detail(athlete)
        rows.append({
            "player_id": player_id_for(athlete_id),
            "team_id": team_id,
            "season_id": season,
            "player_name": name,
            "shirt_number": _clean(athlete.get("jersey")),
            "position": _position(athlete),
            "nationality": _nationality(athlete),
            "date_of_birth": _date_of_birth(athlete),
            "roster_status": _roster_status(status_detail),
            "status_detail": status_detail,
            "source_id": SOURCE_ID,
            "source_url": url,
            "retrieved_at_utc": retrieved,
            "parser_version": PARSER_VERSION,
            "source_record_id": athlete_id,
            "record_hash": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
        })
    return rows


def canonical_player_map(rows: Iterable[Mapping[str, Any]]) -> dict[str, str]:
    """Map ESPN athlete IDs to canonical player IDs, rejecting conflicts."""
    mapping: dict[str, str] = {}
    for row in rows:
        if _clean(row.get("source_id")).casefold() != SOURCE_ID:
            continue
        source_record_id = _clean(row.get("source_record_id"))
        player_id = _clean(row.get("player_id"))
        if not source_record_id or not player_id:
            continue
        existing = mapping.get(source_record_id)
        if existing and existing != player_id:
            raise EspnRosterError(
                f"Conflicting canonical player mapping for ESPN athlete {source_record_id}."
            )
        mapping[source_record_id] = player_id
    return mapping


def merge_players(
    existing: Iterable[Mapping[str, Any]],
    incoming: Iterable[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Merge roster rows by canonical player ID, preferring the newer input."""
    merged: dict[str, dict[str, Any]] = {}
    for row in existing:
        player_id = _clean(row.get("player_id"))
        if player_id:
            merged[player_id] = dict(row)
    for row in incoming:
        player_id = _clean(row.get("player_id"))
        if player_id:
            merged[player_id] = dict(row)
    return sorted(
        merged.values(),
        key=lambda row: (
            _clean(row.get("team_id")),
            _clean(row.get("player_name")),
            _clean(row.get("player_id")),
        ),
    )
