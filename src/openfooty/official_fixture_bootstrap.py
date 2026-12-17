"""Bootstrap canonical fixtures for qualified competitions with no canonical rows.

The bootstrap is deliberately narrow: it only considers source observations from
federation profiles that are identity-qualified and collection-enabled, and it
refuses to touch any competition that already has a canonical fixture. Every
accepted fixture must have a complete kickoff (UTC or local date/clock/timezone),
a lifecycle state, a provider record ID and row-level provenance.
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .csv_store import CsvStore
from .field_provenance import AUTHORITY_OFFICIAL, record_promotion_provenance

REPORT_VERSION = "official-fixture-bootstrap-v1"
DEFAULT_PROFILE_PATH = "config/federation_source_profiles.json"
QUALIFIED = "IDENTITY_QUALIFIED"
CANONICAL_STATUSES = frozenset(
    {"scheduled", "live", "completed", "postponed", "cancelled", "abandoned"}
)
FIXTURE_FIELDS = (
    "competition_id",
    "season_id",
    "home_team_id",
    "away_team_id",
    "kickoff_date",
    "kickoff_time_local",
    "kickoff_timezone",
    "status",
    "venue",
    "round",
)


class BootstrapError(ValueError):
    """A bootstrap input cannot be converted into a complete canonical record."""


def _text(value: object) -> str:
    return str(value or "").strip()


def _stable_id(prefix: str, *parts: str) -> str:
    raw = "|".join(part.strip().casefold() for part in parts)
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20]
    return f"{prefix}:{digest}"


def _name_key(value: str) -> str:
    folded = unicodedata.normalize("NFKD", value).casefold()
    return "".join(char for char in folded if char.isalnum())


def _utc(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise BootstrapError("TIMESTAMP_INVALID") from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise BootstrapError("TIMESTAMP_WITHOUT_TIMEZONE")
    return parsed.astimezone(timezone.utc)


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _latest(rows: list[dict[str, str]]) -> dict[str, str]:
    """Return the newest observation row, rejecting same-time contradictory values."""
    ordered = sorted(
        rows,
        key=lambda row: (
            _text(row.get("retrieved_at_utc")),
            _text(row.get("observed_at_utc")),
            _text(row.get("observation_id")),
        ),
    )
    newest_key = (
        _text(ordered[-1].get("retrieved_at_utc")),
        _text(ordered[-1].get("observed_at_utc")),
    )
    newest = [
        row
        for row in ordered
        if (_text(row.get("retrieved_at_utc")), _text(row.get("observed_at_utc"))) == newest_key
    ]
    values = {_text(row.get("observed_value")) for row in newest}
    if len(values) > 1:
        raise BootstrapError("CONFLICTING_OBSERVATION_VALUES")
    return newest[-1]


def _profile_map(path: str | Path) -> dict[str, Any]:
    from .adapters.official.federation import load_profiles

    profiles = load_profiles(path)
    return {
        profile.source_id: profile
        for profile in profiles
        if (
            profile.qualification_status == QUALIFIED
            and profile.collection_enabled
            and profile.bootstrap_enabled
        )
    }


def _selected_fields(rows: Iterable[dict[str, str]]) -> dict[str, dict[str, str]]:
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        field = _text(row.get("field_name"))
        if field:
            grouped[field].append(row)
    return {field: _latest(field_rows) for field, field_rows in grouped.items()}


def _clock(value: str) -> str:
    parts = _text(value).split(":")
    if len(parts) < 2:
        return ""
    try:
        return f"{int(parts[0]):02d}:{int(parts[1]):02d}"
    except ValueError:
        return ""


def _parse_score(value: str, field: str) -> int | None:
    value = _text(value)
    if not value:
        return None
    try:
        parsed = int(value)
    except ValueError as error:
        raise BootstrapError(f"INVALID_{field.upper()}") from error
    if parsed < 0:
        raise BootstrapError(f"INVALID_{field.upper()}")
    return parsed


def _resolve_kickoff(
    values: Mapping[str, str],
    *,
    default_timezone: str,
) -> tuple[str, str, str]:
    timezone_name = _text(values.get("kickoff_timezone")) or default_timezone
    if not timezone_name:
        raise BootstrapError("KICKOFF_TIMEZONE_MISSING")
    try:
        zone = ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, ValueError) as error:
        raise BootstrapError("KICKOFF_TIMEZONE_INVALID") from error

    date_value = _text(values.get("kickoff_date"))
    local_value = _clock(values.get("kickoff_time_local", ""))
    utc_value = _text(values.get("kickoff_utc"))

    if utc_value:
        utc_dt = _utc(utc_value)
        local_dt = utc_dt.astimezone(zone)
        derived_date = local_dt.date().isoformat()
        derived_local = local_dt.strftime("%H:%M")
        if date_value and date_value != derived_date:
            raise BootstrapError("KICKOFF_DATE_CONFLICT")
        if local_value and local_value != derived_local:
            raise BootstrapError("KICKOFF_CLOCK_CONFLICT")
        return derived_date, derived_local, timezone_name

    if not date_value or not local_value:
        raise BootstrapError("KICKOFF_MISSING")
    try:
        local_dt = datetime.fromisoformat(f"{date_value}T{local_value}").replace(tzinfo=zone)
    except ValueError as error:
        raise BootstrapError("KICKOFF_INVALID") from error
    return date_value, local_dt.strftime("%H:%M"), timezone_name


def _resolve_status(values: Mapping[str, str], *, has_score: bool) -> str:
    status = _text(values.get("status")).casefold()
    if status in CANONICAL_STATUSES:
        return status
    if has_score and status in {"", "unknown"}:
        return "completed"
    raise BootstrapError("STATUS_UNRESOLVED")


def _team_id(source_id: str, name: str) -> str:
    identity = _name_key(name)
    if not identity:
        raise BootstrapError("TEAM_IDENTITY_MISSING")
    return _stable_id("official:team", source_id, identity)


def _team_row(
    *,
    team_id: str,
    name: str,
    source_record_id: str,
    evidence: Mapping[str, str],
) -> dict[str, str]:
    return {
        "team_id": team_id,
        "name": name,
        "country": "",
        "gender": "",
        "age_group": "",
        "source_id": _text(evidence.get("source_id")),
        "source_url": _text(evidence.get("source_url")),
        "retrieved_at_utc": _text(evidence.get("retrieved_at_utc")),
        "parser_version": _text(evidence.get("parser_version")),
        "source_record_id": source_record_id,
        "record_hash": "",
    }


def _team_alias_row(
    *,
    team_id: str,
    source_team_id: str,
    alias: str,
    competition_id: str,
    season_id: str,
    evidence: Mapping[str, str],
) -> dict[str, str]:
    return {
        "team_id": team_id,
        "source_team_id": source_team_id,
        "alias": alias,
        "competition_id": competition_id,
        "season_id": season_id,
        "source_id": _text(evidence.get("source_id")),
        "source_url": _text(evidence.get("source_url")),
        "retrieved_at_utc": _text(evidence.get("retrieved_at_utc")),
        "parser_version": _text(evidence.get("parser_version")),
        "source_record_id": _text(evidence.get("source_record_id")),
        "record_hash": "",
    }


def _competition_row(
    *,
    competition_id: str,
    name: str,
    evidence: Mapping[str, str],
) -> dict[str, str]:
    return {
        "competition_id": competition_id,
        "name": name,
        "country": "",
        "competition_type": "continental_cup" if competition_id.startswith("uefa-") else "domestic_league",
        "gender": "",
        "age_group": "",
        "is_active": "true",
        "source_id": _text(evidence.get("source_id")),
        "source_url": _text(evidence.get("source_url")),
        "retrieved_at_utc": _text(evidence.get("retrieved_at_utc")),
        "parser_version": _text(evidence.get("parser_version")),
        "source_record_id": _text(evidence.get("source_record_id")),
        "record_hash": "",
    }


def _season_row(
    *,
    season_id: str,
    competition_id: str,
    start_date: str,
    end_date: str,
    evidence: Mapping[str, str],
) -> dict[str, str]:
    return {
        "season_id": season_id,
        "competition_id": competition_id,
        "season_name": season_id.rsplit(":", 1)[-1],
        "start_date": start_date,
        "end_date": end_date,
        "is_current": "true",
        "source_id": _text(evidence.get("source_id")),
        "source_url": _text(evidence.get("source_url")),
        "retrieved_at_utc": _text(evidence.get("retrieved_at_utc")),
        "parser_version": _text(evidence.get("parser_version")),
        "source_record_id": _text(evidence.get("source_record_id")),
        "record_hash": "",
    }


def _fixture_row(
    *,
    fixture_id: str,
    competition_id: str,
    season_id: str,
    home_team_id: str,
    away_team_id: str,
    kickoff_date: str,
    kickoff_time_local: str,
    kickoff_timezone: str,
    status: str,
    venue: str,
    round_name: str,
    evidence: Mapping[str, str],
) -> dict[str, str]:
    return {
        "fixture_id": fixture_id,
        "competition_id": competition_id,
        "season_id": season_id,
        "home_team_id": home_team_id,
        "away_team_id": away_team_id,
        "kickoff_date": kickoff_date,
        "kickoff_time_local": kickoff_time_local,
        "kickoff_timezone": kickoff_timezone,
        "status": status,
        "venue": venue,
        "round": round_name,
        "source_id": _text(evidence.get("source_id")),
        "source_url": _text(evidence.get("source_url")),
        "retrieved_at_utc": _text(evidence.get("retrieved_at_utc")),
        "parser_version": _text(evidence.get("parser_version")),
        "source_record_id": _text(evidence.get("source_record_id")),
        "record_hash": "",
    }


def _result_row(
    *,
    fixture_id: str,
    home_score: int,
    away_score: int,
    half_home: int | None,
    half_away: int | None,
    result_status: str,
    evidence: Mapping[str, str],
) -> dict[str, str]:
    return {
        "fixture_id": fixture_id,
        "home_score": str(home_score),
        "away_score": str(away_score),
        "half_time_home_score": "" if half_home is None else str(half_home),
        "half_time_away_score": "" if half_away is None else str(half_away),
        "result_status": result_status,
        "source_id": _text(evidence.get("source_id")),
        "source_url": _text(evidence.get("source_url")),
        "retrieved_at_utc": _text(evidence.get("retrieved_at_utc")),
        "parser_version": _text(evidence.get("parser_version")),
        "source_record_id": _text(evidence.get("source_record_id")),
        "record_hash": "",
    }


def _evidence_for(field: str, selected: Mapping[str, Mapping[str, str]]) -> Mapping[str, str]:
    candidates = {
        "home_team_id": ("home_team_id", "home_team"),
        "away_team_id": ("away_team_id", "away_team"),
        "kickoff_date": ("kickoff_date", "kickoff_utc"),
        "kickoff_time_local": ("kickoff_time_local", "kickoff_utc"),
        "kickoff_timezone": ("kickoff_timezone",),
        "competition_id": ("competition_id",),
        "season_id": ("season_id",),
        "status": ("status",),
        "venue": ("venue",),
        "round": ("round",),
    }.get(field, (field,))
    for candidate in candidates:
        if candidate in selected:
            return selected[candidate]
    return {}


def _build_entity(
    *,
    source_id: str,
    source_record_id: str,
    selected: Mapping[str, Mapping[str, str]],
    profile: Any,
) -> tuple[dict[str, Any] | None, str]:
    values = {field: _text(row.get("observed_value")) for field, row in selected.items()}
    competition_id = values.get("competition_id", "")
    season_id = values.get("season_id", "")
    if competition_id != profile.competition_id:
        return None, "COMPETITION_PROFILE_MISMATCH"
    if season_id != profile.season_id:
        return None, "SEASON_PROFILE_MISMATCH"

    home_name = values.get("home_team", "")
    away_name = values.get("away_team", "")
    if not home_name or not away_name:
        return None, "TEAM_NAME_MISSING"
    if _name_key(home_name) == _name_key(away_name):
        return None, "HOME_AWAY_IDENTICAL"

    home_score = _parse_score(values.get("home_score", ""), "home_score")
    away_score = _parse_score(values.get("away_score", ""), "away_score")
    if (home_score is None) != (away_score is None):
        return None, "INCOMPLETE_SCORE"
    status = _resolve_status(values, has_score=home_score is not None)
    if status == "completed" and home_score is None:
        return None, "COMPLETED_WITHOUT_SCORE"
    if home_score is not None and status != "completed":
        return None, "SCORE_WITH_NON_COMPLETED_STATUS"

    kickoff_date, kickoff_time_local, kickoff_timezone = _resolve_kickoff(
        values, default_timezone=profile.timezone
    )

    home_team_id = _team_id(source_id, home_name)
    away_team_id = _team_id(source_id, away_name)
    if home_team_id == away_team_id:
        return None, "HOME_AWAY_TEAM_ID_COLLISION"

    fixture_id = _stable_id("official:fixture", source_id, source_record_id)
    evidence = selected.get("source_record_id") or next(iter(selected.values()), {})
    fixture = _fixture_row(
        fixture_id=fixture_id,
        competition_id=competition_id,
        season_id=season_id,
        home_team_id=home_team_id,
        away_team_id=away_team_id,
        kickoff_date=kickoff_date,
        kickoff_time_local=kickoff_time_local,
        kickoff_timezone=kickoff_timezone,
        status=status,
        venue=values.get("venue", ""),
        round_name=values.get("round", ""),
        evidence=evidence,
    )

    result = None
    if home_score is not None and away_score is not None:
        half_home = _parse_score(values.get("half_time_home_score", ""), "half_time_home_score")
        half_away = _parse_score(values.get("half_time_away_score", ""), "half_time_away_score")
        if (half_home is None) != (half_away is None):
            half_home = half_away = None
        result = _result_row(
            fixture_id=fixture_id,
            home_score=home_score,
            away_score=away_score,
            half_home=half_home,
            half_away=half_away,
            result_status="final",
            evidence=evidence,
        )

    return {
        "source_id": source_id,
        "source_record_id": source_record_id,
        "competition_id": competition_id,
        "season_id": season_id,
        "home_name": home_name,
        "away_name": away_name,
        "home_team_id": home_team_id,
        "away_team_id": away_team_id,
        "fixture": fixture,
        "result": result,
        "selected": selected,
        "evidence": evidence,
    }, ""


def build_official_fixture_bootstrap(
    store: CsvStore,
    *,
    profile_path: str | Path = DEFAULT_PROFILE_PATH,
    source_ids: Iterable[str] | None = None,
    competition_ids: Iterable[str] | None = None,
    apply: bool = False,
    generated_at_utc: str | None = None,
) -> dict[str, Any]:
    """Build or apply a bootstrap for qualified competitions without canonical fixtures."""
    now = _utc(generated_at_utc) if generated_at_utc else datetime.now(timezone.utc)
    profiles = _profile_map(profile_path)
    requested_sources = {str(item).strip() for item in source_ids or [] if str(item).strip()}
    requested_competitions = {
        str(item).strip() for item in competition_ids or [] if str(item).strip()
    }
    unknown_sources = sorted(requested_sources - profiles.keys())
    if unknown_sources:
        raise BootstrapError(
            "Requested source(s) are not identity-qualified, collection-enabled and bootstrap-enabled: "
            + ", ".join(unknown_sources)
        )
    allowed_sources = requested_sources or set(profiles)
    allowed_competitions = requested_competitions or {
        profiles[source_id].competition_id for source_id in allowed_sources
    }

    existing_fixtures = store.read("fixtures")
    existing_competitions = {row["competition_id"] for row in existing_fixtures}
    existing_teams = {row["team_id"]: row for row in store.read("teams")}
    existing_competition_rows = {row["competition_id"]: row for row in store.read("competitions")}
    existing_season_rows = {row["season_id"]: row for row in store.read("seasons")}

    grouped: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for row in store.read("source_observations"):
        source_id = _text(row.get("source_id"))
        source_record_id = _text(row.get("source_record_id"))
        if source_id not in allowed_sources or not source_record_id:
            continue
        if _text(row.get("dataset")) not in {"fixtures", "results"}:
            continue
        grouped[(source_id, source_record_id)].append(row)

    entities_by_competition: dict[str, list[dict[str, Any]]] = defaultdict(list)
    rejections: list[dict[str, str]] = []
    for (source_id, source_record_id), rows in grouped.items():
        try:
            selected = _selected_fields(rows)
        except BootstrapError as error:
            rejections.append({
                "source_id": source_id,
                "source_record_id": source_record_id,
                "competition_id": "",
                "reason": str(error),
            })
            continue
        values = {field: _text(row.get("observed_value")) for field, row in selected.items()}
        competition_id = values.get("competition_id", "")
        if competition_id not in allowed_competitions:
            continue
        if competition_id in existing_competitions:
            continue
        profile = profiles[source_id]
        try:
            entity, reason = _build_entity(
                source_id=source_id,
                source_record_id=source_record_id,
                selected=selected,
                profile=profile,
            )
        except BootstrapError as error:
            entity, reason = None, str(error)
        if entity is None:
            rejections.append({
                "source_id": source_id,
                "source_record_id": source_record_id,
                "competition_id": competition_id,
                "reason": reason,
            })
            continue
        entities_by_competition[competition_id].append(entity)

    rejections_by_competition: dict[str, int] = defaultdict(int)
    for item in rejections:
        rejections_by_competition[item.get("competition_id", "")] += 1

    competition_reports: list[dict[str, Any]] = []
    teams_to_write: dict[str, dict[str, str]] = {}
    team_aliases_to_write: dict[tuple[str, str, str, str], dict[str, str]] = {}
    competitions_to_write: dict[str, dict[str, str]] = {}
    seasons_to_write: dict[str, dict[str, str]] = {}
    fixtures_to_write: list[dict[str, str]] = []
    results_to_write: list[dict[str, str]] = []
    provenance_rows = store.read("fixture_field_provenance")
    provenance_before = len(provenance_rows)
    seen_fixture_keys: set[tuple[str, str, str, str, str]] = set()

    for competition_id in sorted(allowed_competitions):
        entities = entities_by_competition.get(competition_id, [])
        report = {
            "competition_id": competition_id,
            "source_ids": sorted({entity["source_id"] for entity in entities}),
            "fixtures_candidates": len(entities),
            "fixtures_accepted": 0,
            "results_accepted": 0,
            "rejected": rejections_by_competition.get(competition_id, 0),
            "status": "NO_ELIGIBLE_RECORDS",
        }
        if competition_id in existing_competitions:
            report["status"] = "SKIPPED_EXISTING_CANONICAL_FIXTURES"
            competition_reports.append(report)
            continue

        accepted_for_competition: list[dict[str, Any]] = []
        for entity in sorted(entities, key=lambda item: item["fixture"]["kickoff_date"]):
            fixture = entity["fixture"]
            fixture_key = (
                fixture["competition_id"],
                fixture["season_id"],
                fixture["kickoff_date"],
                fixture["home_team_id"],
                fixture["away_team_id"],
            )
            if fixture_key in seen_fixture_keys:
                rejections.append({
                    "source_id": entity["source_id"],
                    "source_record_id": entity["source_record_id"],
                    "competition_id": entity["competition_id"],
                    "reason": "DUPLICATE_FIXTURE_IDENTITY",
                })
                report["rejected"] += 1
                continue
            seen_fixture_keys.add(fixture_key)

            team_conflict = False
            for team_id, name in (
                (entity["home_team_id"], entity["home_name"]),
                (entity["away_team_id"], entity["away_name"]),
            ):
                previous = existing_teams.get(team_id) or teams_to_write.get(team_id)
                if previous and _text(previous.get("name")) != name:
                    rejections.append({
                        "source_id": entity["source_id"],
                        "source_record_id": entity["source_record_id"],
                        "competition_id": entity["competition_id"],
                        "reason": "TEAM_NAME_CONFLICT",
                    })
                    report["rejected"] += 1
                    team_conflict = True
                    break
            if team_conflict:
                continue
            for team_id, name, source_team_id in (
                (
                    entity["home_team_id"],
                    entity["home_name"],
                    entity["selected"].get("home_team_id", {}).get("observed_value", ""),
                ),
                (
                    entity["away_team_id"],
                    entity["away_name"],
                    entity["selected"].get("away_team_id", {}).get("observed_value", ""),
                ),
            ):
                if team_id not in existing_teams and team_id not in teams_to_write:
                    teams_to_write[team_id] = _team_row(
                        team_id=team_id,
                        name=name,
                        source_record_id=entity["source_record_id"],
                        evidence=entity["evidence"],
                    )
                if _text(source_team_id):
                    alias_key = (
                        team_id,
                        _text(source_team_id),
                        entity["competition_id"],
                        entity["season_id"],
                    )
                    team_aliases_to_write[alias_key] = _team_alias_row(
                        team_id=team_id,
                        source_team_id=_text(source_team_id),
                        alias=name,
                        competition_id=entity["competition_id"],
                        season_id=entity["season_id"],
                        evidence=entity["evidence"],
                    )
            accepted_for_competition.append(entity)
            report["fixtures_accepted"] += 1
            if entity["result"] is not None:
                report["results_accepted"] += 1

        if not accepted_for_competition:
            competition_reports.append(report)
            continue

        source_id = accepted_for_competition[0]["source_id"]
        profile = profiles[source_id]
        evidence = accepted_for_competition[0]["evidence"]
        competition = existing_competition_rows.get(competition_id)
        if competition is None:
            competitions_to_write[competition_id] = _competition_row(
                competition_id=competition_id,
                name=profile.publisher or competition_id,
                evidence=evidence,
            )
        season_id = accepted_for_competition[0]["season_id"]
        if season_id not in existing_season_rows and season_id not in seasons_to_write:
            dates = [entity["fixture"]["kickoff_date"] for entity in accepted_for_competition]
            seasons_to_write[season_id] = _season_row(
                season_id=season_id,
                competition_id=competition_id,
                start_date=min(dates),
                end_date=max(dates),
                evidence=evidence,
            )

        for entity in accepted_for_competition:
            fixture = entity["fixture"]
            fixtures_to_write.append(fixture)
            if entity["result"] is not None:
                results_to_write.append(entity["result"])
            for field in FIXTURE_FIELDS:
                value = _text(fixture.get(field))
                if not value:
                    continue
                field_evidence = _evidence_for(field, entity["selected"])
                if not field_evidence:
                    field_evidence = entity["evidence"]
                provenance_rows = record_promotion_provenance(
                    provenance_rows,
                    fixture_id=fixture["fixture_id"],
                    field_name=field,
                    value=value,
                    source_id=entity["source_id"],
                    source_url=_text(field_evidence.get("source_url")),
                    source_record_id=entity["source_record_id"],
                    evidence_observation_id=_text(field_evidence.get("observation_id")),
                    promotion_id=_stable_id(
                        "official-bootstrap", fixture["fixture_id"], field
                    ),
                    authority_class=AUTHORITY_OFFICIAL,
                    verified_at_utc=_iso(now),
                )
        report["status"] = "BOOTSTRAPPED" if apply else "READY"
        competition_reports.append(report)

    summary = {
        "applied": bool(apply),
        "source_ids": sorted(allowed_sources),
        "competitions_considered": len(allowed_competitions),
        "competitions_ready": sum(
            1
            for report in competition_reports
            if report["status"] in {"READY", "BOOTSTRAPPED"}
        ),
        "competitions_bootstrapped": sum(
            1 for report in competition_reports if report["status"] == "BOOTSTRAPPED"
        ),
        "competitions_skipped_existing": sum(
            1
            for report in competition_reports
            if report["status"] == "SKIPPED_EXISTING_CANONICAL_FIXTURES"
        ),
        "fixtures_candidates": sum(report["fixtures_candidates"] for report in competition_reports),
        "fixtures_ready": len(fixtures_to_write),
        "results_ready": len(results_to_write),
        "fixtures_written": len(fixtures_to_write) if apply else 0,
        "results_written": len(results_to_write) if apply else 0,
        "teams_written": len(teams_to_write) if apply else 0,
        "team_aliases_written": len(team_aliases_to_write) if apply else 0,
        "competitions_written": len(competitions_to_write) if apply else 0,
        "seasons_written": len(seasons_to_write) if apply else 0,
        "provenance_rows_written": (
            len(provenance_rows) - provenance_before if apply else 0
        ),
        "rejected_records": len(rejections),
        "canonical_writes": bool(apply and fixtures_to_write),
    }
    report = {
        "schema_version": REPORT_VERSION,
        "generated_at_utc": _iso(now),
        "summary": summary,
        "competitions": competition_reports,
        "rejections": rejections[:500],
    }

    if apply and fixtures_to_write:
        datasets: dict[str, Iterable[Mapping[str, object]]] = {
            "fixtures": [*existing_fixtures, *fixtures_to_write],
            "fixture_field_provenance": provenance_rows,
        }
        if results_to_write:
            datasets["results"] = [*store.read("results"), *results_to_write]
        if teams_to_write:
            datasets["teams"] = [*store.read("teams"), *teams_to_write.values()]
        if team_aliases_to_write:
            datasets["team_aliases"] = [
                *store.read("team_aliases"), *team_aliases_to_write.values()
            ]
        if competitions_to_write:
            datasets["competitions"] = [
                *store.read("competitions"), *competitions_to_write.values()
            ]
        if seasons_to_write:
            datasets["seasons"] = [*store.read("seasons"), *seasons_to_write.values()]
        store.write_many_atomic(datasets)
    return report


def write_bootstrap_report(report: Mapping[str, Any], output_dir: str | Path) -> tuple[Path, Path]:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    json_path = directory / "official_fixture_bootstrap.json"
    markdown_path = directory / "official_fixture_bootstrap.md"
    json_path.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    markdown_path.write_text(render_bootstrap_report(report), encoding="utf-8")
    return json_path, markdown_path


def render_bootstrap_report(report: Mapping[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Official fixture bootstrap",
        "",
        f"- Applied: {summary['applied']}",
        f"- Competitions ready: {summary['competitions_ready']}",
        f"- Competitions bootstrapped: {summary['competitions_bootstrapped']}",
        f"- Competitions skipped because canonical fixtures exist: {summary['competitions_skipped_existing']}",
        f"- Fixture candidates: {summary['fixtures_candidates']}",
        f"- Fixtures ready: {summary['fixtures_ready']}",
        f"- Results ready: {summary['results_ready']}",
        f"- Fixtures written: {summary['fixtures_written']}",
        f"- Results written: {summary['results_written']}",
        f"- Teams written: {summary['teams_written']}",
        f"- Team aliases written: {summary['team_aliases_written']}",
        f"- Rejected records: {summary['rejected_records']}",
        "",
        "| Competition | Status | Candidates | Accepted | Results | Rejected |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for item in report["competitions"]:
        lines.append(
            f"| {item['competition_id']} | {item['status']} | {item['fixtures_candidates']} "
            f"| {item['fixtures_accepted']} | {item['results_accepted']} | {item['rejected']} |"
        )
    if report["rejections"]:
        lines.extend(["", "## Rejections", ""])
        for item in report["rejections"][:50]:
            competition = f"`{item['competition_id']}` / " if item.get("competition_id") else ""
            lines.append(
                f"- {competition}`{item['source_id']}` / `{item['source_record_id']}`: {item['reason']}"
            )
    lines.append("")
    return "\n".join(lines)
