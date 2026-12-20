"""Deterministic field-level queue of incomplete or conflicting football records.

The queue is an offline inventory. It never writes canonical fixtures/results and
it never invents a value: a missing timezone stays missing, an absent result
stays absent, and a status is never inferred from the calendar.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from datetime import date, datetime, time as dt_time, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .csv_store import CsvStore
from .observation_contract import (
    load_observation_records,
    name_key,
    observation_id_for,
    observations_from_ledger,
)

QUEUE_VERSION = "completion-queue-v1"
BLOCKED_IDENTITY_UNRESOLVED = "BLOCKED_IDENTITY_UNRESOLVED"

CURRENT_SEASON_ALIASES = {"2026-27", "2026/27", "2026", "2627"}

FIXTURE_FIELDS = (
    "kickoff_utc",
    "kickoff_time_local",
    "kickoff_timezone",
    "venue",
    "venue_id",
    "venue_name",
    "venue_classification",
    "venue_owner_team_id",
    "is_neutral_venue",
    "round",
    "status",
)
RESULT_FIELDS = (
    "home_score",
    "away_score",
    "half_time_home_score",
    "half_time_away_score",
    "result_status",
)
TEAM_HOME_VENUE_FIELDS = (
    "team_id",
    "season_id",
    "venue_id",
    "venue_name",
    "ground_type",
    "valid_from",
    "valid_to",
)
AVAILABILITY_FIELDS = (
    "player_name",
    "availability",
    "starting_xi",
    "goalkeeper",
    "importance",
    "reason",
)

# These fields cannot be inferred from the local calendar alone. They remain
# eligible for grounded investigation; the warning tells the operator (and the
# evidence contract) that a date-only or local-time-only answer is not enough.
LOCAL_INFERENCE_PROHIBITED = {
    ("fixtures", "kickoff_timezone"): "TIMEZONE_NOT_INFERABLE_FROM_LOCAL_TIME",
    ("fixtures", "status"): "STATUS_NOT_INFERABLE_FROM_DATE",
    ("results", "result_status"): "RESULT_STATUS_NOT_INFERABLE_FROM_DATE",
}

# A provider can never supply these fields even if an older ledger row used the
# field name. Football Charts documents its bare clock as UTC, so a historical
# kickoff_time_local row from that source is a mislabelled UTC clock.
UNSUPPORTED_OBSERVATION_FIELDS = {
    ("football-charts-free-api", "fixtures", "kickoff_time_local"),
}

UNVERIFIED_REASON = "PRESENT_WITHOUT_SOURCE_URL"

DEFAULT_TEAM_ALIAS_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "identity" / "team_aliases_2026-27.json"
)
OFFICIAL_NAME_VARIANTS_GLOB = "official_competition_source_catalog_*.json"


def canonical_sha256(payload: Any) -> str:
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _is_current(value: object, aliases: set[str]) -> bool:
    text = str(value or "").strip()
    return text in aliases or any(
        text.endswith(separator + alias)
        for alias in aliases
        for separator in (":", "/", "_")
    )


def _clean(value: object) -> str:
    return str(value or "").strip()


def _team_key(value: object) -> str:
    tokens = name_key(value).split()
    if not tokens:
        return ""
    prefixes = {"fc", "afc", "cf", "sc", "ac", "club"}
    suffixes = {"fc", "afc", "cf", "sc", "ac", "club", "kv"}
    while len(tokens) > 1 and tokens[0] in prefixes:
        tokens.pop(0)
    while len(tokens) > 1 and tokens[-1] in suffixes:
        tokens.pop()
    return " ".join(tokens)


def _derived_kickoff_utc(row: Mapping[str, Any]) -> str:
    """Return UTC only from an unambiguous local clock and IANA timezone."""
    source_date = _clean(row.get("kickoff_date"))[:10]
    source_time = _clean(row.get("kickoff_time_local"))
    timezone_name = _clean(row.get("kickoff_timezone"))
    if not (source_date and source_time and timezone_name):
        return ""
    try:
        local_date = date.fromisoformat(source_date)
        local_time = dt_time.fromisoformat(source_time)
        zone = ZoneInfo(timezone_name)
        if local_time.tzinfo is not None:
            return ""
    except (ValueError, ZoneInfoNotFoundError):
        return ""
    naive = datetime.combine(local_date, local_time)
    first = naive.replace(tzinfo=zone, fold=0)
    second = naive.replace(tzinfo=zone, fold=1)
    if first.utcoffset() != second.utcoffset():
        return ""
    if first.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None) != naive:
        return ""
    return first.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _local_clock_from_utc(
    utc_value: str, timezone_name: str, kickoff_date: str
) -> str:
    """Return the local clock for a UTC instant in the canonical fixture zone."""
    if not (utc_value and timezone_name and kickoff_date):
        return ""
    try:
        instant = datetime.fromisoformat(utc_value.replace("Z", "+00:00"))
        if instant.tzinfo is None or instant.utcoffset() is None:
            return ""
        local = instant.astimezone(ZoneInfo(timezone_name))
    except (ValueError, ZoneInfoNotFoundError):
        return ""
    if local.date().isoformat() != kickoff_date:
        return ""
    return local.strftime("%H:%M")


def _canonical_field_value(row: Mapping[str, Any], field_name: str) -> str:
    value = _clean(row.get(field_name))
    if not value and field_name == "kickoff_utc":
        value = _derived_kickoff_utc(row)
    if field_name in {"status", "result_status"} and name_key(value) == "unknown":
        return ""
    return value


def _current_season_ids(seasons: Iterable[Mapping[str, str]], aliases: set[str]) -> set[str]:
    ids = set()
    for row in seasons:
        # Only the explicitly requested season (and its aliases) is scanned.
        # A stale is_current flag must not override the caller's season.
        if _is_current(row.get("season_name"), aliases) or _is_current(
            row.get("season_id"), aliases
        ):
            season_id = _clean(row.get("season_id"))
            if season_id:
                ids.add(season_id)
    return ids


def _fixture_context(
    fixture: Mapping[str, str],
    teams: Mapping[str, str],
) -> dict[str, str]:
    home_id = _clean(fixture.get("home_team_id"))
    away_id = _clean(fixture.get("away_team_id"))
    return {
        "fixture_id": _clean(fixture.get("fixture_id")),
        "home_team_id": home_id,
        "away_team_id": away_id,
        "home_team": teams.get(home_id, ""),
        "away_team": teams.get(away_id, ""),
        "kickoff_date": _clean(fixture.get("kickoff_date"))[:10],
        "kickoff_utc": _clean(fixture.get("kickoff_utc")) or _derived_kickoff_utc(fixture),
        "venue": _clean(fixture.get("venue")),
        "competition_id": _clean(fixture.get("competition_id")),
        "season_id": _clean(fixture.get("season_id")),
    }


def _identity_resolved(entity: Mapping[str, str]) -> bool:
    return all(
        _clean(entity.get(key))
        for key in ("home_team_id", "away_team_id", "home_team", "away_team")
    )


def _item(
    dataset: str,
    entity_key: str,
    field_name: str,
    state: str,
    *,
    current_value: str = "",
    competition_id: str = "",
    season_id: str = "",
    source_id: str = "",
    observed_values: tuple[str, ...] = (),
    observations: tuple[dict[str, str], ...] = (),
    abstain_reason: str = "",
    inference_warning: str = "",
    entity: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    identity = {
        "dataset": dataset,
        "entity_key": entity_key,
        "field_name": field_name,
        "state": state,
    }
    context = dict(entity or {})
    if not abstain_reason and context and not _identity_resolved(context):
        abstain_reason = BLOCKED_IDENTITY_UNRESOLVED
    return {
        "item_id": canonical_sha256(identity),
        **identity,
        "current_value": current_value,
        "competition_id": competition_id,
        "season_id": season_id,
        "source_id": source_id,
        "observed_values": list(observed_values),
        "observations": list(observations),
        "abstain_reason": abstain_reason,
        "inference_warning": inference_warning,
        "entity": context,
    }


def _conflict_items(
    observations: Iterable[Mapping[str, str]],
    *,
    season_ids: set[str],
    stale_fixture_ids: set[str],
    fixtures_by_id: Mapping[str, Mapping[str, str]],
    teams: Mapping[str, str],
) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str], dict[str, Any]] = defaultdict(
        lambda: {
            "values": set(), "sources": set(), "competitions": set(),
            "seasons": set(), "observations": [], "fixture": {},
        }
    )
    for row in observations:
        dataset = _clean(row.get("dataset"))
        field_name = _clean(row.get("field_name"))
        if dataset == "fixtures":
            relevant = FIXTURE_FIELDS
        elif dataset == "results":
            relevant = RESULT_FIELDS
        else:
            continue
        if field_name not in relevant:
            continue
        value = _clean(row.get("observed_value"))
        if not value:
            continue
        if field_name in {"status", "result_status"} and name_key(value) == "unknown":
            continue
        entity_key = _clean(row.get("entity_key"))
        if not entity_key:
            continue
        season = _clean(row.get("season_id"))
        if season:
            if season_ids and season not in season_ids:
                continue
        elif entity_key in stale_fixture_ids:
            # A known fixture outside the requested season is stale evidence.
            continue
        fixture = fixtures_by_id.get(entity_key, {})
        if dataset == "fixtures" and field_name == "kickoff_utc":
            local = _local_clock_from_utc(
                value,
                _clean(fixture.get("kickoff_timezone")),
                _clean(fixture.get("kickoff_date"))[:10],
            )
            if local:
                field_name = "kickoff_time_local"
                value = local
        group = grouped[(dataset, entity_key, field_name)]
        group["fixture"] = fixture
        group["values"].add(value)
        source = _clean(row.get("source_id"))
        if source:
            group["sources"].add(source)
        group["observations"].append({
            "source_id": source,
            "source_url": _clean(row.get("source_url")),
            "retrieved_at_utc": _clean(row.get("retrieved_at_utc")),
            "observed_value": value,
        })
        competition = _clean(row.get("competition_id") or fixture.get("competition_id"))
        if competition:
            group["competitions"].add(competition)
        season_value = season or _clean(fixture.get("season_id"))
        if season_value:
            group["seasons"].add(season_value)

    items = []
    for (dataset, entity_key, field_name), group in sorted(grouped.items()):
        if len(group["values"]) < 2:
            continue
        items.append(_item(
            dataset,
            entity_key,
            field_name,
            "CONFLICTING",
            current_value=(
                _canonical_field_value(group["fixture"], field_name)
                if dataset == "fixtures" else ""
            ),
            competition_id=",".join(sorted(group["competitions"])),
            season_id=",".join(sorted(group["seasons"])),
            source_id=",".join(sorted(group["sources"])),
            observed_values=tuple(sorted(group["values"])),
            observations=tuple(group["observations"]),
            entity=_fixture_context(group["fixture"], teams),
        ))
    return items


def _official_name_variant_aliases() -> dict[str, str]:
    """Reverse the reviewed canonical-to-official name variants for matching."""
    directory = DEFAULT_TEAM_ALIAS_PATH.parent
    catalogs = sorted(directory.glob(OFFICIAL_NAME_VARIANTS_GLOB))
    if not catalogs:
        return {}
    try:
        payload = json.loads(catalogs[-1].read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    aliases: dict[str, str] = {}
    for variants in (payload.get("explicit_name_variants") or {}).values():
        if not isinstance(variants, Mapping):
            continue
        for canonical_name, official_name in variants.items():
            official = name_key(official_name)
            canonical = name_key(canonical_name)
            if official and canonical:
                aliases[official] = canonical
                aliases[canonical] = canonical
    return aliases


def _load_team_aliases(path: str | Path | None) -> dict[str, str]:
    """Load reviewed provider-name aliases, including explicit official variants."""
    alias_path = Path(path) if path is not None else DEFAULT_TEAM_ALIAS_PATH
    aliases: dict[str, str] = {}
    if alias_path.is_file():
        try:
            payload = json.loads(alias_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            payload = {}
        for row in payload.get("aliases", []) or []:
            if not isinstance(row, Mapping):
                continue
            provider_name = name_key(row.get("provider_name"))
            canonical_name = name_key(row.get("canonical_display_name"))
            if provider_name and canonical_name:
                aliases[provider_name] = canonical_name
    if alias_path == DEFAULT_TEAM_ALIAS_PATH:
        aliases.update(_official_name_variant_aliases())
    return aliases


def _name_resolver(aliases: Mapping[str, str]):
    """Follow alias chains until they settle or repeat."""

    def resolve(value: object) -> str:
        key = name_key(value)
        seen: set[str] = set()
        while key in aliases and aliases[key] != key and key not in seen:
            seen.add(key)
            key = aliases[key]
        return key

    return resolve


def _fuzzy_name_match(provider: str, canonical: str) -> bool:
    left = provider.split()
    right = canonical.split()
    if not left or not right:
        return False
    if left == right:
        return True
    if set(left).issubset(right) or set(right).issubset(left):
        return True
    if len(left) != len(right):
        return False
    return all(
        first == second or first.startswith(second) or second.startswith(first)
        for first, second in zip(left, right)
    )


def _fuzzy_fixture_match(
    by_date: Mapping[str, list[tuple[str, str, str, str]]],
    competition: str,
    date_value: str,
    home: str,
    away: str,
    *,
    max_days: int = 1,
) -> str | None:
    if not (date_value and home and away):
        return None
    try:
        base_date = date.fromisoformat(date_value)
    except ValueError:
        return None
    offsets = [0]
    for delta in range(1, max_days + 1):
        offsets.extend((-delta, delta))
    competition_filters = (competition, "") if competition else ("",)
    for competition_filter in competition_filters:
        for offset in offsets:
            candidate_date = (base_date + timedelta(days=offset)).isoformat()
            matches = [
                fixture_id
                for fixture_id, fixture_competition, fixture_home, fixture_away
                in by_date.get(candidate_date, [])
                if (not competition_filter or fixture_competition == competition_filter)
                and _fuzzy_name_match(home, fixture_home)
                and _fuzzy_name_match(away, fixture_away)
            ]
            if len(matches) == 1:
                return matches[0]
            if len(matches) > 1:
                return None
    return None


def _fixture_match_index(
    store: CsvStore,
    fixtures: Iterable[Mapping[str, str]],
    aliases: Mapping[str, str],
) -> tuple[
    dict[tuple[str, str, str, str], str],
    dict[tuple[str, str, str], str | None],
    dict[tuple[str, str], list[tuple[str, str]]],
    dict[str, list[tuple[str, str, str, str]]],
]:
    teams = {
        _clean(row.get("team_id")): _clean(row.get("name"))
        for row in store.read("teams")
        if _clean(row.get("team_id"))
    }
    resolve = _name_resolver(aliases)
    with_competition: dict[tuple[str, str, str, str], str] = {}
    without_competition: dict[tuple[str, str, str], str | None] = {}
    by_teams: dict[tuple[str, str], list[tuple[str, str]]] = defaultdict(list)
    by_date: dict[str, list[tuple[str, str, str, str]]] = defaultdict(list)
    for fixture in fixtures:
        fixture_id = _clean(fixture.get("fixture_id"))
        if not fixture_id:
            continue
        home = teams.get(_clean(fixture.get("home_team_id")), "")
        away = teams.get(_clean(fixture.get("away_team_id")), "")
        home = _team_key(resolve(home))
        away = _team_key(resolve(away))
        date_value = _clean(fixture.get("kickoff_date"))[:10]
        if not (home and away and date_value):
            continue
        competition = name_key(fixture.get("competition_id"))
        with_competition[(competition, date_value, home, away)] = fixture_id
        key = (date_value, home, away)
        if key in without_competition and without_competition[key] != fixture_id:
            without_competition[key] = None
        else:
            without_competition[key] = fixture_id
        by_teams[(home, away)].append((date_value, fixture_id))
        by_date[date_value].append((fixture_id, competition, home, away))
    return with_competition, without_competition, by_teams, by_date


def _adjacent_fixture_match(
    by_teams: Mapping[tuple[str, str], list[tuple[str, str]]],
    date_value: str,
    home: str,
    away: str,
    *,
    max_days: int = 1,
) -> str | None:
    """Return a unique fixture within the provider date window."""
    try:
        provider_date = date.fromisoformat(date_value)
    except ValueError:
        return None
    candidates = []
    for fixture_date, fixture_id in by_teams.get((home, away), []):
        try:
            delta = abs((date.fromisoformat(fixture_date) - provider_date).days)
        except ValueError:
            continue
        if 0 < delta <= max_days:
            candidates.append(fixture_id)
    return candidates[0] if len(candidates) == 1 else None


def _dedupe_mapped_observations(
    observations: Iterable[Mapping[str, str]],
) -> list[dict[str, str]]:
    unique: dict[tuple[str, ...], dict[str, str]] = {}
    for observation in observations:
        key = tuple(
            _clean(observation.get(name))
            for name in (
                "entity_key",
                "dataset",
                "field_name",
                "source_id",
                "source_url",
                "retrieved_at_utc",
                "observed_value",
            )
        )
        unique.setdefault(key, dict(observation))
    return list(unique.values())


def _map_external_observations(
    store: CsvStore,
    fixtures: list[Mapping[str, str]],
    observations: Iterable[Mapping[str, Any]],
    *,
    aliases: Mapping[str, str],
    max_date_shift_days: int = 1,
    unmatched_out: list[dict[str, str]] | None = None,
) -> tuple[list[dict[str, str]], dict[tuple[str, str, str], dict[str, set[str]]], dict[str, int]]:
    """Map provider observations onto canonical fixtures for investigation only.

    Matching uses reviewed provider aliases, the source-supplied competition,
    kickoff date and normalized team names. It is a reconciliation aid, not an
    approved canonical identity and never a promotion decision.
    """
    with_competition, without_competition, by_teams, by_date = _fixture_match_index(
        store, fixtures, aliases
    )
    resolve = _name_resolver(aliases)
    fixtures_by_id = {_clean(row.get("fixture_id")): row for row in fixtures}
    mapped: list[dict[str, str]] = []
    values: dict[tuple[str, str, str], dict[str, set[str]]] = defaultdict(
        lambda: {"values": set(), "sources": set()}
    )
    stats = {
        "external_observations": 0,
        "matched": 0,
        "unmatched": 0,
        "missing_identity": 0,
        "missing_source_url": 0,
        "missing_retrieved_at_utc": 0,
        "date_shifted": 0,
        "fuzzy_matched": 0,
    }
    for observation in observations:
        stats["external_observations"] += 1
        if not _clean(observation.get("source_url")):
            stats["missing_source_url"] += 1
        if not _clean(observation.get("retrieved_at_utc")):
            stats["missing_retrieved_at_utc"] += 1
        home = _team_key(resolve(observation.get("home_team")))
        away = _team_key(resolve(observation.get("away_team")))
        date_value = _clean(observation.get("kickoff_date"))[:10]
        if not date_value:
            date_value = _clean(observation.get("kickoff_utc"))[:10]
        if not (home and away and date_value):
            stats["missing_identity"] += 1
            if unmatched_out is not None:
                unmatched_out.append(dict(observation))
            continue
        competition = name_key(observation.get("competition_id"))
        fixture_id = with_competition.get((competition, date_value, home, away))
        if fixture_id is None:
            fixture_id = without_competition.get((date_value, home, away))
        if fixture_id is None:
            fixture_id = _adjacent_fixture_match(
                by_teams, date_value, home, away, max_days=max_date_shift_days
            )
            if fixture_id is not None:
                stats["date_shifted"] += 1
        if fixture_id is None:
            fixture_id = _fuzzy_fixture_match(
                by_date, competition, date_value, home, away,
                max_days=max_date_shift_days,
            )
            if fixture_id is not None:
                stats["fuzzy_matched"] += 1
        if fixture_id is None:
            stats["unmatched"] += 1
            if unmatched_out is not None:
                unmatched_out.append(dict(observation))
            continue
        stats["matched"] += 1
        fixture = fixtures_by_id.get(fixture_id, {})
        source_id = _clean(observation.get("source_id"))
        for field_name in (*FIXTURE_FIELDS, *RESULT_FIELDS):
            value = _clean(observation.get(field_name))
            if not value:
                continue
            dataset = "results" if field_name in RESULT_FIELDS else "fixtures"
            if (source_id, dataset, field_name) in UNSUPPORTED_OBSERVATION_FIELDS:
                continue
            values[(fixture_id, dataset, field_name)]["values"].add(value)
            if source_id:
                values[(fixture_id, dataset, field_name)]["sources"].add(source_id)
            source_record_id = _clean(observation.get("source_record_id"))
            retrieved_at_utc = _clean(observation.get("retrieved_at_utc"))
            mapped.append({
                "dataset": dataset,
                "entity_key": fixture_id,
                "field_name": field_name,
                "observed_value": value,
                "source_id": source_id,
                "source_url": _clean(observation.get("source_url")),
                "retrieved_at_utc": retrieved_at_utc,
                "source_record_id": source_record_id,
                "source_entity_key": _clean(observation.get("entity_key")),
                "evidence_observation_id": observation_id_for(
                    source_id, source_record_id, field_name, value, retrieved_at_utc
                ),
                "season_id": _clean(fixture.get("season_id")),
                "competition_id": _clean(fixture.get("competition_id")),
            })
    return mapped, values, stats


_FIELD_INVESTIGATION_PRIORITY = {
    "kickoff_time_local": 0,
    "kickoff_utc": 0,
    "status": 0,
    "result_status": 0,
    "home_score": 1,
    "away_score": 1,
    "half_time_home_score": 1,
    "half_time_away_score": 1,
    "round": 2,
    "venue": 3,
}


def investigation_priority(item: Mapping[str, Any], today: str) -> tuple[int, int, int]:
    """Rank a queue item by prediction impact before provider evidence."""
    if item.get("state") == "CONFLICTING":
        state_priority = 0
    elif item.get("observations"):
        state_priority = 1
    elif item.get("state") == "UNVERIFIED":
        state_priority = 2
    else:
        state_priority = 3
    kickoff_date = _clean((item.get("entity") or {}).get("kickoff_date"))[:10]
    # Future fixtures are the only ones whose completion can still be used for
    # a pre-kickoff prediction; past fixtures follow for historical backfill.
    future_rank = 0 if kickoff_date and kickoff_date >= today else 1
    field_priority = _FIELD_INVESTIGATION_PRIORITY.get(
        _clean(item.get("field_name")), 2
    )
    return (future_rank, field_priority, state_priority)


def _investigation_order(
    item: Mapping[str, Any], today: str
) -> tuple[int, int, int, str, str, str, str, str]:
    kickoff_date = _clean((item.get("entity") or {}).get("kickoff_date"))[:10]
    return (
        *investigation_priority(item, today),
        _clean(item.get("dataset")),
        kickoff_date or "9999-12-31",
        _clean(item.get("entity_key")),
        _clean(item.get("field_name")),
        _clean(item.get("state")),
    )


def _observation_source_and_path(
    entry: str | Path | tuple[str, str | Path] | list[str | Path],
) -> tuple[str, str | Path]:
    if isinstance(entry, (tuple, list)) and len(entry) == 2:
        return _clean(entry[0]), entry[1]
    return "", entry


def build_completion_queue(
    store: CsvStore,
    *,
    current_season: str = "2026-27",
    generated_at_utc: str | None = None,
    observation_paths: Iterable[str | Path | tuple[str, str | Path]] = (),
    observations: Iterable[Mapping[str, Any]] = (),
    team_alias_path: str | Path | None = None,
) -> dict[str, Any]:
    """Build a deterministic queue of missing, conflicting or unverified fields.

    Only the current season and its canonical fixture/result rows are scanned.
    Canonical values and mapped provider observations are inspected together for
    contradictory values. Provider observations are matched with reviewed team
    aliases plus date and team names; that match is a reconciliation aid for
    investigation, not an approved canonical identity or a promotion decision.
    """
    aliases = {current_season}
    if current_season in CURRENT_SEASON_ALIASES:
        aliases |= set(CURRENT_SEASON_ALIASES)
    seasons = store.read("seasons")
    season_ids = _current_season_ids(seasons, aliases)

    all_fixtures = store.read("fixtures")
    all_fixtures_by_id = {
        _clean(row.get("fixture_id")): row
        for row in all_fixtures
        if _clean(row.get("fixture_id"))
    }
    fixtures = [
        row for row in all_fixtures
        if _clean(row.get("season_id")) in season_ids
        or _is_current(row.get("season_id"), aliases)
    ]
    fixtures_by_id = {
        _clean(row.get("fixture_id")): row
        for row in fixtures
        if _clean(row.get("fixture_id"))
    }
    teams = {
        _clean(row.get("team_id")): _clean(row.get("name"))
        for row in store.read("teams")
        if _clean(row.get("team_id"))
    }
    fixture_ids = set(fixtures_by_id)
    stale_fixture_ids = set(all_fixtures_by_id) - fixture_ids
    results = [
        row for row in store.read("results")
        if _clean(row.get("fixture_id")) in fixture_ids
    ]

    ledger_observations = observations_from_ledger(store.read("source_observations"))
    external_observations = [*ledger_observations, *observations]
    observation_load_failures: list[dict[str, str]] = []
    if observation_paths:
        for entry in observation_paths:
            source_hint, path = _observation_source_and_path(entry)
            loaded, failures = load_observation_records(
                [path], source_hint=source_hint
            )
            observation_load_failures.extend(failures)
            external_observations.extend(loaded)
    alias_map = _load_team_aliases(team_alias_path)
    mapped_external, external_values, external_stats = _map_external_observations(
        store, fixtures, external_observations, aliases=alias_map
    )
    mapped_external = _dedupe_mapped_observations(mapped_external)

    canonical_result_count = len(results)
    result_fixture_ids = {_clean(row.get("fixture_id")) for row in results}
    observed_result_fixture_ids = {
        fixture_id
        for (fixture_id, dataset, field_name) in external_values
        if dataset == "results" and field_name in RESULT_FIELDS
    } - result_fixture_ids
    if observed_result_fixture_ids:
        results.extend(
            {"fixture_id": fixture_id}
            for fixture_id in sorted(observed_result_fixture_ids)
        )

    canonical_observations: list[dict[str, str]] = []
    for dataset, rows, fields in (
        ("fixtures", fixtures, FIXTURE_FIELDS),
        ("results", results, RESULT_FIELDS),
    ):
        for row in rows:
            entity_key = _clean(row.get("fixture_id"))
            if not entity_key:
                continue
            linked = fixtures_by_id.get(entity_key, {})
            for field_name in fields:
                value = _canonical_field_value(row, field_name)
                if not value:
                    continue
                canonical_observations.append({
                    "dataset": dataset,
                    "entity_key": entity_key,
                    "field_name": field_name,
                    "observed_value": value,
                    "source_id": "canonical",
                    "source_url": _clean(row.get("source_url")),
                    "retrieved_at_utc": _clean(row.get("retrieved_at_utc")),
                    "season_id": _clean(row.get("season_id") or linked.get("season_id")),
                    "competition_id": _clean(
                        row.get("competition_id") or linked.get("competition_id")
                    ),
                })

    conflict_items = _conflict_items(
        [*canonical_observations, *store.read("source_observations"), *mapped_external],
        season_ids=season_ids,
        stale_fixture_ids=stale_fixture_ids,
        fixtures_by_id=fixtures_by_id,
        teams=teams,
    )
    # A conflicting field is reported once, as CONFLICTING. It is not also
    # queued as missing or unverified under the same entity key.
    conflicting = {
        (item["dataset"], item["entity_key"], item["field_name"])
        for item in conflict_items
    }

    observations_by_key: dict[tuple[str, str, str], list[dict[str, str]]] = defaultdict(list)
    for observation in mapped_external:
        observations_by_key[(
            observation["entity_key"], observation["dataset"], observation["field_name"]
        )].append({
            "source_id": _clean(observation.get("source_id")),
            "source_url": _clean(observation.get("source_url")),
            "retrieved_at_utc": _clean(observation.get("retrieved_at_utc")),
            "observed_value": _clean(observation.get("observed_value")),
        })

    items: list[dict[str, Any]] = []
    for dataset, rows, fields in (
        ("fixtures", fixtures, FIXTURE_FIELDS),
        ("results", results, RESULT_FIELDS),
    ):
        for row in rows:
            entity_key = (
                _clean(row.get("fixture_id")) if dataset == "fixtures"
                else _clean(row.get("fixture_id"))
            )
            if not entity_key:
                continue
            linked = fixtures_by_id.get(entity_key, {})
            competition_id = _clean(row.get("competition_id") or linked.get("competition_id"))
            season_id = _clean(row.get("season_id") or linked.get("season_id"))
            for field_name in fields:
                if field_name == "kickoff_utc":
                    # Canonical fixtures store local clock plus timezone; UTC is
                    # derived at prediction time and has no promotion column.
                    continue
                if (dataset, entity_key, field_name) in conflicting:
                    continue
                value = _canonical_field_value(row, field_name)
                external = external_values.get((entity_key, dataset, field_name), {})
                observed_values = tuple(sorted(external.get("values", set())))
                observed_sources = ",".join(sorted(external.get("sources", set())))
                if not value:
                    items.append(_item(
                        dataset,
                        entity_key,
                        field_name,
                        "MISSING",
                        competition_id=competition_id,
                        season_id=season_id,
                        source_id=observed_sources,
                        observed_values=observed_values,
                        observations=tuple(observations_by_key.get(
                            (entity_key, dataset, field_name), []
                        )),
                        inference_warning=LOCAL_INFERENCE_PROHIBITED.get(
                            (dataset, field_name), ""
                        ),
                        entity=_fixture_context(linked, teams),
                    ))
                elif not _clean(row.get("source_url")):
                    row_source = _clean(row.get("source_id"))
                    sources = ",".join(
                        sorted({item for item in (row_source, observed_sources) if item})
                    )
                    items.append(_item(
                        dataset,
                        entity_key,
                        field_name,
                        "UNVERIFIED",
                        current_value=value,
                        competition_id=competition_id,
                        season_id=season_id,
                        source_id=sources,
                        observed_values=observed_values,
                        observations=tuple(observations_by_key.get(
                            (entity_key, dataset, field_name), []
                        )),
                        inference_warning=UNVERIFIED_REASON,
                        entity=_fixture_context(linked, teams),
                    ))

    items.extend(conflict_items)

    # Deduplicate exact repeats while keeping deterministic ordering. Within a
    # field class, items with provider evidence precede plain missing values.
    unique: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for item in items:
        key = (item["dataset"], item["entity_key"], item["field_name"], item["state"])
        unique.setdefault(key, item)
    generated = (generated_at_utc or datetime.now(timezone.utc).isoformat()).replace("+00:00", "Z")
    today = generated[:10]
    ordered = sorted(unique.values(), key=lambda item: _investigation_order(item, today))

    state_counts = Counter(item["state"] for item in ordered)
    dataset_counts = Counter(item["dataset"] for item in ordered)
    field_counts = Counter(f"{item['dataset']}.{item['field_name']}" for item in ordered)
    inference_warnings = Counter(
        item["inference_warning"] for item in ordered if item.get("inference_warning")
    )
    abstain_reasons = Counter(
        item["abstain_reason"] for item in ordered if item.get("abstain_reason")
    )
    queue_sha256 = canonical_sha256({
        "queue_version": QUEUE_VERSION,
        "current_season": current_season,
        "items": ordered,
    })
    return {
        "queue_version": QUEUE_VERSION,
        "generated_at_utc": generated,
        "current_season": current_season,
        "summary": {
            "total_items": len(ordered),
            "by_state": dict(sorted(state_counts.items())),
            "by_dataset": dict(sorted(dataset_counts.items())),
            "by_field": dict(sorted(field_counts.items())),
            "by_abstain_reason": dict(sorted(abstain_reasons.items())),
            "by_inference_warning": dict(sorted(inference_warnings.items())),
            "current_season_fixtures": len(fixtures),
            "current_season_results": canonical_result_count,
            "ledger_observation_inputs": len(ledger_observations),
            "external_observation_inputs": len(external_observations),
            "external_observation_match": dict(sorted(external_stats.items())),
            "external_observation_load_failures": len(observation_load_failures),
            "external_observation_load_failure_reasons": dict(sorted(Counter(
                _clean(row.get("reason")) or "unknown"
                for row in observation_load_failures
            ).items())),
            "note": (
                "MISSING means the canonical field is empty in this snapshot. "
                "UNVERIFIED means a value is present without a row-level source_url. "
                "CONFLICTING means canonical or provider observations disagree. "
                "Provider observations are matched with reviewed aliases for "
                "investigation only; the queue never promotes a value and never "
                "infers a missing timezone, status or result from a date."
            ),
        },
        "items": ordered,
        "queue_sha256": queue_sha256,
    }


def write_completion_queue(queue: Mapping[str, Any], output_dir: str | Path) -> Path:
    """Write an idempotent, content-addressed queue file; never overwrite a different queue."""
    digest = str(queue.get("queue_sha256") or "")
    if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
        raise ValueError("Completion queue is missing its SHA-256 digest")
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"completion_queue_{digest[:16]}.json"
    payload = json.dumps(queue, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists():
        existing = json.loads(path.read_text(encoding="utf-8"))
        if existing.get("queue_sha256") != digest:
            raise FileExistsError(f"Refusing to overwrite a different completion queue: {path}")
        return path
    path.write_text(payload, encoding="utf-8")
    return path


def load_team_aliases(path: str | Path | None = None) -> dict[str, str]:
    """Public alias loader for read-only recovery and audit commands."""
    return _load_team_aliases(path)


def map_external_observations(
    store: CsvStore,
    fixtures: list[Mapping[str, str]],
    observations: Iterable[Mapping[str, Any]],
    *,
    aliases: Mapping[str, str],
    max_date_shift_days: int = 1,
    unmatched_out: list[dict[str, str]] | None = None,
) -> tuple[list[dict[str, str]], dict[tuple[str, str, str], dict[str, set[str]]], dict[str, int]]:
    """Public read-only wrapper; mapping is never a canonical promotion."""
    return _map_external_observations(
        store,
        fixtures,
        observations,
        aliases=aliases,
        max_date_shift_days=max_date_shift_days,
        unmatched_out=unmatched_out,
    )
