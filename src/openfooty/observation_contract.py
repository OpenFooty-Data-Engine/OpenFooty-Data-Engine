"""Provider-neutral observation contract for quarantine and canonical ingestion.

Every provider collector produces a different payload shape. This module maps
those shapes onto one deterministic observation envelope and flattens it into
the shared ``source_observations`` dataset. It never writes canonical fixtures
or results and it never invents a value that the provider did not supply.

The contract is intentionally conservative: a field is emitted only when the
provider supplied a non-empty value. Missing values stay missing, and a
provider-specific status string is preserved separately from its normalized
form.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping
from urllib.parse import urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

CONTRACT_VERSION = "provider-observation-v1"

FIXTURE_FIELDS = (
    "kickoff_utc",
    "kickoff_date",
    "kickoff_time_local",
    "kickoff_timezone",
    "venue",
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
IDENTITY_FIELDS = (
    "competition_id",
    "season_id",
    "home_team",
    "away_team",
    "home_team_id",
    "away_team_id",
)
OBSERVATION_FIELDS = (*IDENTITY_FIELDS, *FIXTURE_FIELDS, *RESULT_FIELDS)

STATUS_MAP = {
    "scheduled": "scheduled",
    "not started": "scheduled",
    "notstarted": "scheduled",
    "upcoming": "scheduled",
    "prematch": "scheduled",
    "timed": "scheduled",
    "ns": "scheduled",
    "live": "live",
    "in play": "live",
    "inplay": "live",
    "1h": "live",
    "2h": "live",
    "ht": "live",
    "finished": "completed",
    "completed": "completed",
    "played": "completed",
    "ft": "completed",
    "full time": "completed",
    "full-time": "completed",
    "match finished": "completed",
    "match ended": "completed",
    "ended": "completed",
    "final": "completed",
    "postponed": "postponed",
    "cancelled": "cancelled",
    "canceled": "cancelled",
    "abandoned": "abandoned",
    "suspended": "postponed",
}

SOURCE_URL_FALLBACKS = {
    "datasportsapi": "https://datasportsapi.com/docs/fixtures/list/",
    "goal-api": "https://goal-api.com/documentation",
    "api-ninjas": "https://api-ninjas.com/api/football",
    "football-charts-free-api": "https://www.football-charts.com/",
    "highlightly": "https://soccer.highlightly.net/",
    "premier-league-pulselive": "https://www.premierleague.com/",
    "football-data-org": "https://www.football-data.org/",
    "openfootball": "https://github.com/openfootball",
}

SOURCE_ID_ALIASES = {
    "goal api": "goal-api",
    "goal-api": "goal-api",
    "goal_api": "goal-api",
    "football charts": "football-charts-free-api",
    "football-charts": "football-charts-free-api",
    "football_charts": "football-charts-free-api",
    "football charts free api": "football-charts-free-api",
    "api ninjas": "api-ninjas",
    "api-ninjas": "api-ninjas",
    "api_ninjas": "api-ninjas",
    "football data": "football-data-org",
    "football-data": "football-data-org",
    "football_data": "football-data-org",
    "football-data-org": "football-data-org",
    "datasportsapi": "datasportsapi",
    "data sports api": "datasportsapi",
    "highlightly": "highlightly",
    "premier league pulselive": "premier-league-pulselive",
    "premier-league-pulselive": "premier-league-pulselive",
    "openfootball": "openfootball",
}

# These providers document their bare ``time`` field as UTC. Treating that
# clock as local time creates false conflicts and can promote a UTC clock as a
# local kickoff. Sources without this marker keep the historical local-time
# interpretation of a bare ``time`` field.
UTC_CLOCK_SOURCES = frozenset({
    "football-charts-free-api",
    "datasportsapi",
    "highlightly",
    "goal-api",
    "api-ninjas",
})

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_SOURCE_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{0,79}$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_INTEGER = re.compile(r"^-?\d+$")
VALID_STATUSES = frozenset({
    "", "scheduled", "live", "completed", "postponed", "cancelled",
    "abandoned", "unknown",
})


class ObservationContractError(ValueError):
    """A provider record cannot be represented safely by the contract."""


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value).strip()


def _first(record: Mapping[str, Any], *keys: str) -> Any:
    for key in keys:
        value = record.get(key)
        if value not in (None, ""):
            return value
    return None


def name_key(value: Any) -> str:
    text = unicodedata.normalize("NFKD", _text(value))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.casefold()).split())


LEDGER_WIDE_FIELDS = frozenset((
    *FIXTURE_FIELDS,
    *RESULT_FIELDS,
    "home_team",
    "away_team",
    "competition_id",
))


def observations_from_ledger(
    rows: Iterable[Mapping[str, Any]],
) -> list[dict[str, str]]:
    """Pivot long-form fixture and result rows into one wide record per source entity.

    A field with multiple values for the same source entity is left blank: the
    provider supplied contradictory values, so it is not safe to map either one.
    """
    grouped: dict[tuple[str, str], dict[str, set[str]]] = defaultdict(
        lambda: defaultdict(set)
    )
    metadata: dict[tuple[str, str], dict[str, str]] = {}
    for row in rows:
        if _text(row.get("dataset")) not in {"fixtures", "results"}:
            continue
        source_id = _text(row.get("source_id"))
        entity_key = _text(row.get("entity_key"))
        field_name = _text(row.get("field_name"))
        if not (source_id and entity_key and field_name in LEDGER_WIDE_FIELDS):
            continue
        key = (source_id, entity_key)
        grouped[key][field_name].add(_text(row.get("observed_value")))
        meta = metadata.setdefault(key, {})
        for name in ("source_url", "retrieved_at_utc", "source_record_id"):
            value = _text(row.get(name))
            if value and name not in meta:
                meta[name] = value
    records: list[dict[str, str]] = []
    for key, fields in grouped.items():
        wide = {
            name: (next(iter(values)) if len(values) == 1 else "")
            for name, values in fields.items()
        }
        wide["source_id"] = key[0]
        wide["entity_key"] = key[1]
        wide.update(metadata[key])
        records.append(wide)
    return records


def source_id_for(value: Any, fallback: str = "") -> str:
    text = _text(value) or fallback
    key = name_key(text)
    return SOURCE_ID_ALIASES.get(key, text.casefold().replace(" ", "-"))


def _status_description(value: Any) -> str:
    if isinstance(value, dict):
        return _text(value.get("description") or value.get("name") or value.get("value"))
    text = _text(value)
    if text.startswith("{") and "'description'" in text:
        match = re.search(r"['\"]description['\"]\s*:\s*['\"]([^'\"]+)['\"]", text)
        if match:
            return match.group(1)
    return text


def normalize_status(value: Any) -> str:
    raw = _status_description(value)
    return STATUS_MAP.get(name_key(raw), "unknown") if raw else ""


def _team(value: Any, fallback_name: Any = None, fallback_id: Any = None) -> tuple[str, str]:
    if isinstance(value, dict):
        name = _text(value.get("name") or value.get("team_name"))
        team_id = _text(value.get("id") or value.get("team_id"))
        return name, team_id
    if value not in (None, ""):
        return _text(value), _text(fallback_id)
    return _text(fallback_name), _text(fallback_id)


def _score_pair(record: Mapping[str, Any]) -> tuple[str, str]:
    home = _first(record, "home_score", "homeScore", "home_goals", "homeGoals")
    away = _first(record, "away_score", "awayScore", "away_goals", "awayGoals")
    if home is not None or away is not None:
        return _text(home), _text(away)
    for key in ("score", "full_time_score", "fullTimeScore", "raw_full_time_score_json"):
        value = record.get(key)
        if isinstance(value, dict):
            current = value.get("current") or value.get("score")
            if current is not None:
                return _score_text(current)
        elif value not in (None, ""):
            return _score_text(value)
    return "", ""


def _score_text(value: Any) -> tuple[str, str]:
    text = _text(value)
    match = re.match(r"^\s*(-?\d+)\s*[-:]\s*(-?\d+)\s*$", text)
    if not match:
        return "", ""
    return match.group(1), match.group(2)


def _half_time_scores(record: Mapping[str, Any]) -> tuple[str, str]:
    home = _first(
        record, "half_time_home_score", "halftime_home_score", "ht_home_score"
    )
    away = _first(
        record, "half_time_away_score", "halftime_away_score", "ht_away_score"
    )
    if home is not None or away is not None:
        return _text(home), _text(away)
    for key in ("half_time_score", "halftime_score", "raw_half_time_score_json"):
        value = record.get(key)
        if isinstance(value, dict):
            current = value.get("current") or value.get("score")
            if current is not None:
                return _score_text(current)
        elif value not in (None, ""):
            return _score_text(value)
    return "", ""


def _utc_text(value: Any) -> str:
    text = _text(value)
    if not text:
        return ""
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return ""
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return ""
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _utc_from_date_and_time(date_value: str, time_value: str) -> str:
    clock = _text(time_value)
    if not clock or not date_value:
        return ""
    candidate = f"{date_value[:10]}T{clock}"
    if not candidate.endswith("Z") and "+" not in candidate[10:]:
        candidate += "Z"
    return _utc_text(candidate)


def _kickoff_parts(record: Mapping[str, Any], source_id: str = "") -> dict[str, str]:
    exact = _utc_text(
        _first(
            record,
            "kickoff_utc",
            "kickoffUtc",
            "kickoff_at_utc",
            "matchDateTimeUTC",
            "kickoff_time_utc",
            "start_time",
        )
    )
    date_value = _text(_first(record, "kickoff_date", "match_date", "date", "utcDate"))
    explicit_local = _text(_first(record, "kickoff_time_local"))
    generic_time = _text(_first(record, "time", "kickoffTime"))
    timezone_value = _text(
        _first(record, "kickoff_timezone", "timezone", "time_zone", "timeZone")
    )
    if source_id in UTC_CLOCK_SOURCES and generic_time:
        if not exact:
            exact = _utc_from_date_and_time(date_value, generic_time)
        local_time = explicit_local
    else:
        local_time = explicit_local or generic_time
    if exact and not date_value:
        date_value = exact[:10]
    return {
        "kickoff_utc": exact,
        "kickoff_date": date_value[:10] if len(date_value) >= 10 else date_value,
        "kickoff_time_local": local_time,
        "kickoff_timezone": timezone_value,
    }


def _record_hash(record: Mapping[str, Any]) -> str:
    supplied = _text(
        _first(record, "raw_payload_sha256", "payload_sha256", "source_record_hash", "record_hash")
    ).lower()
    if _SHA256.fullmatch(supplied):
        return supplied
    encoded = json.dumps(
        record, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def normalize_observation(
    record: Mapping[str, Any],
    *,
    source_hint: str = "",
    retrieved_at_utc: str = "",
    source_url: str = "",
    source_path: str = "",
) -> dict[str, Any]:
    """Map one provider record onto the shared observation envelope.

    Unknown fields are ignored. A record without a provider record ID is
    rejected because it cannot be joined back to its raw evidence.
    """
    if not isinstance(record, Mapping):
        raise ObservationContractError("provider record is not an object")
    source_id = source_id_for(
        _first(record, "source_id", "provider", "source", "provider_name"), source_hint
    )
    source_record_id = _text(
        _first(
            record,
            "source_record_id",
            "provider_event_id",
            "source_event_id",
            "provider_fixture_id",
            "provider_match_id",
            "match_id",
            "fixture_id",
            "game_id",
            "id",
            "slug",
        )
    )
    if not source_id:
        raise ObservationContractError("provider record has no source_id")
    if not source_record_id:
        raise ObservationContractError("provider record has no provider record ID")

    home_name, home_id = _team(
        _first(record, "home_team", "homeTeam", "home", "team1"),
        _first(record, "home_team_name", "team1_name", "homeTeamName"),
        _first(record, "home_team_id", "team1_id", "homeTeamId"),
    )
    away_name, away_id = _team(
        _first(record, "away_team", "awayTeam", "away", "team2"),
        _first(record, "away_team_name", "team2_name", "awayTeamName"),
        _first(record, "away_team_id", "team2_id", "awayTeamId"),
    )
    home_score, away_score = _score_pair(record)
    half_home, half_away = _half_time_scores(record)
    kickoff = _kickoff_parts(record, source_id)
    raw_status = _first(
        record, "status", "status_raw", "lifecycle_raw", "matchStatus", "match_status"
    )
    # Collector reports use ``status`` for the collection outcome. That is not a
    # fixture lifecycle and must never become a conflicting observation.
    if name_key(raw_status) in {"observed", "no statistic entries"}:
        raw_status = ""
    normalized_status = normalize_status(raw_status)
    raw_result_status = _first(
        record, "result_status", "lifecycle", "status", "status_raw", "lifecycle_raw"
    )
    if name_key(raw_result_status) in {"observed", "no statistic entries"}:
        raw_result_status = ""
    result_status = normalize_status(raw_result_status)
    competition = _first(
        record,
        "competition_id",
        "target_competition_id",
        "target_competition",
        "target_competition_name",
        "competition_name",
        "competition_slug",
        "competition",
        "league",
        "league_name",
        "league_code",
    )
    season = _first(
        record,
        "season_id",
        "target_season_id",
        "provider_season_id",
        "league_season",
        "season",
    )
    retrieved = _utc_text(
        _first(record, "retrieved_at_utc", "observed_at_utc", "fetched_at_utc")
    ) or _utc_text(retrieved_at_utc)
    url = (
        _text(_first(record, "source_url", "url"))
        or _text(source_url)
        or SOURCE_URL_FALLBACKS.get(source_id, "")
    )

    envelope = {
        "contract_version": CONTRACT_VERSION,
        "source_id": source_id,
        "source_record_id": source_record_id,
        "source_record_hash": _record_hash(record),
        "competition_id": _text(competition),
        "season_id": _text(season),
        "home_team": home_name,
        "away_team": away_name,
        "home_team_id": home_id,
        "away_team_id": away_id,
        "home_score": home_score,
        "away_score": away_score,
        "half_time_home_score": half_home,
        "half_time_away_score": half_away,
        "status": normalized_status,
        "raw_status": _status_description(raw_status),
        "result_status": result_status,
        "venue": _text(_first(record, "venue", "stadium", "ground")),
        "round": _text(_first(record, "round", "matchday", "round_number")),
        "source_url": url,
        "retrieved_at_utc": retrieved,
        **kickoff,
    }
    if source_path:
        envelope["_source_path"] = str(source_path)
    envelope["fixture_identity_key"] = natural_fixture_key(envelope)
    return envelope


def natural_fixture_key(observation: Mapping[str, Any]) -> str:
    """Return a deterministic, provider-neutral fixture identity key.

    The key uses only source-supplied competition, date and team names. It is a
    reconciliation key for investigation, not an approved canonical identity.
    """
    competition = name_key(
        _first(observation, "competition_id", "competition_name", "league") or "unknown"
    )
    date_value = _text(observation.get("kickoff_date"))
    if not date_value:
        date_value = _text(observation.get("kickoff_utc"))[:10]
    home = name_key(observation.get("home_team"))
    away = name_key(observation.get("away_team"))
    if date_value and home and away:
        return f"{competition or 'unknown'}|{date_value}|{home}|{away}"
    return (
        f"{_text(observation.get('source_id'))}|"
        f"{_text(observation.get('source_record_id'))}"
    )


def _valid_timestamp(value: Any) -> bool:
    text = _text(value)
    if not text:
        return False
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def _valid_timezone(value: Any) -> bool:
    text = _text(value)
    if not text:
        return True
    try:
        ZoneInfo(text)
    except (ZoneInfoNotFoundError, ValueError):
        return False
    return True


def _valid_score(value: Any) -> bool:
    text = _text(value)
    return bool(text) and bool(_INTEGER.fullmatch(text)) and int(text) >= 0


def validate_observation(observation: Mapping[str, Any]) -> list[str]:
    """Return contract violations; an empty list means the envelope is usable.

    This is deliberately fail-closed: malformed provenance, impossible scores,
    invalid timestamps and unknown lifecycle values are rejected rather than
    silently written into the observation ledger.
    """
    reasons: list[str] = []
    if observation.get("contract_version") != CONTRACT_VERSION:
        reasons.append("unsupported contract_version")
    source_id = _text(observation.get("source_id"))
    if not source_id:
        reasons.append("source_id is required")
    elif not _SOURCE_ID.fullmatch(source_id):
        reasons.append("source_id is not a valid provider slug")
    if not _text(observation.get("source_record_id")):
        reasons.append("source_record_id is required")
    if not _valid_timestamp(observation.get("retrieved_at_utc")):
        reasons.append("retrieved_at_utc must be an ISO-8601 timestamp with an offset")
    parsed_url = urlparse(_text(observation.get("source_url")))
    if parsed_url.scheme != "https" or not parsed_url.netloc:
        reasons.append("source_url must be an HTTPS URL")
    record_hash = _text(observation.get("source_record_hash")).lower()
    if record_hash and not _SHA256.fullmatch(record_hash):
        reasons.append("source_record_hash must be a SHA-256 hex digest")
    if not any(_text(observation.get(field)) for field in OBSERVATION_FIELDS):
        reasons.append("no contract fields were supplied")

    for field in ("home_score", "away_score", "half_time_home_score", "half_time_away_score"):
        value = _text(observation.get(field))
        if value and not _valid_score(value):
            reasons.append(f"{field} must be a non-negative integer")
    home, away = _text(observation.get("home_score")), _text(observation.get("away_score"))
    if bool(home) != bool(away):
        reasons.append("full-time scores must be supplied together")
    half_home = _text(observation.get("half_time_home_score"))
    half_away = _text(observation.get("half_time_away_score"))
    if bool(half_home) != bool(half_away):
        reasons.append("half-time scores must be supplied together")
    if home and half_home and _valid_score(home) and _valid_score(half_home):
        if int(half_home) > int(home) or int(half_away) > int(away):
            reasons.append("half-time score cannot exceed the full-time score")

    for field in ("status", "result_status"):
        value = _text(observation.get(field))
        if value not in VALID_STATUSES:
            reasons.append(f"{field} has an unknown lifecycle value")

    kickoff_utc = _text(observation.get("kickoff_utc"))
    kickoff_date = _text(observation.get("kickoff_date"))
    if kickoff_utc:
        if not _valid_timestamp(kickoff_utc):
            reasons.append("kickoff_utc must be an ISO-8601 timestamp with an offset")
        elif kickoff_date and kickoff_date != kickoff_utc[:10]:
            reasons.append("kickoff_date does not match kickoff_utc")
    if kickoff_date and not _DATE.fullmatch(kickoff_date):
        reasons.append("kickoff_date must be YYYY-MM-DD")
    if not _valid_timezone(observation.get("kickoff_timezone")):
        reasons.append("kickoff_timezone is not an IANA timezone")

    if (home or away) and not (
        _text(observation.get("home_team")) and _text(observation.get("away_team"))
    ):
        reasons.append("scored observation must include both team names")
    if _text(observation.get("home_team")) and _text(observation.get("home_team")) == _text(observation.get("away_team")):
        reasons.append("home_team and away_team must differ")
    return reasons


def observation_id_for(
    source_id: str,
    source_record_id: str,
    field_name: str,
    value: str,
    retrieved_at_utc: str,
) -> str:
    """Return the deterministic ledger ID for one observed field value."""
    identity = f"{source_id}|{source_record_id}|{field_name}|{value}|{retrieved_at_utc}"
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def observation_rows(observation: Mapping[str, Any]) -> list[dict[str, str]]:
    """Flatten one observation envelope into shared source-observation rows."""
    reasons = validate_observation(observation)
    if reasons:
        raise ObservationContractError("invalid observation: " + "; ".join(reasons))
    source_id = _text(observation.get("source_id"))
    source_record_id = _text(observation.get("source_record_id"))
    retrieved = _text(observation.get("retrieved_at_utc"))
    source_url = _text(observation.get("source_url"))
    entity_key = _text(observation.get("fixture_identity_key")) or natural_fixture_key(observation)
    rows: list[dict[str, str]] = []
    for field in OBSERVATION_FIELDS:
        value = _text(observation.get(field))
        if not value:
            continue
        dataset = "results" if field in RESULT_FIELDS else "fixtures"
        rows.append({
            "observation_id": observation_id_for(
                source_id, source_record_id, field, value, retrieved
            ),
            "dataset": dataset,
            "entity_key": entity_key,
            "field_name": field,
            "observed_value": value,
            "observed_at_utc": retrieved,
            "source_id": source_id,
            "source_url": source_url,
            "retrieved_at_utc": retrieved,
            "parser_version": CONTRACT_VERSION,
            "source_record_id": source_record_id,
            "record_hash": "",
        })
    return rows


def _context_retrieved(payload: Mapping[str, Any], path: Path) -> str:
    value = _utc_text(
        _first(payload, "generated_at_utc", "retrieved_at_utc", "generated_at")
    )
    if value:
        return value
    return datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat(
        timespec="seconds"
    ).replace("+00:00", "Z")


def _records_from_payload(
    payload: Any, *, path: Path, source_hint: str
) -> list[tuple[Mapping[str, Any], str, str, str]]:
    """Return (record, source_hint, retrieved_at_utc, source_url) tuples."""
    if isinstance(payload, list):
        retrieved = _context_retrieved({}, path)
        return [
            (row, source_hint, retrieved, "")
            for row in payload
            if isinstance(row, Mapping)
        ]
    if not isinstance(payload, Mapping):
        return []

    retrieved = _context_retrieved(payload, path)
    source_url = _text(
        _first(payload, "source_url", "canonical_source_url", "base_url")
    )
    records: list[tuple[Mapping[str, Any], str, str, str]] = []

    providers = payload.get("providers")
    if isinstance(providers, Mapping):
        for provider_name, provider in providers.items():
            if not isinstance(provider, Mapping):
                continue
            for key in (
                "records",
                "fixture_observations",
                "fixture_statistics",
                "fixtures",
                "observations",
                "matches",
                "results",
                "data",
            ):
                rows = provider.get(key)
                if isinstance(rows, list):
                    for row in rows:
                        if isinstance(row, Mapping):
                            records.append((row, str(provider_name), retrieved, source_url))
        if records:
            return records

    provider_hint = _text(_first(payload, "provider", "source_id", "source")) or source_hint
    for key in (
        "fixture_observations",
        "fixture_statistics",
        "fixtures",
        "observations",
        "records",
        "matches",
        "results",
        "data",
    ):
        rows = payload.get(key)
        if isinstance(rows, list):
            for row in rows:
                if isinstance(row, Mapping):
                    records.append((row, provider_hint, retrieved, source_url))
            if records:
                return records
    for key, value in payload.items():
        if not isinstance(value, Mapping):
            continue
        for nested_key in ("fixture_observations", "fixtures", "observations", "records", "matches"):
            rows = value.get(nested_key)
            if isinstance(rows, list):
                for row in rows:
                    if isinstance(row, Mapping):
                        records.append((row, str(key), retrieved, source_url))
                if records:
                    return records
    return records


def load_observation_records(
    paths: Iterable[str | Path],
    *,
    source_hint: str = "",
    retrieved_at_utc: str = "",
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Load provider records from quarantine files and normalize them.

    Returns ``(observations, failures)``. Directory inputs are scanned
    recursively for JSON files; header-only and manifest files are ignored
    unless they contain a recognised record list.
    """
    observations: list[dict[str, Any]] = []
    failures: list[dict[str, str]] = []
    for raw_path in paths:
        path = Path(raw_path)
        candidates = sorted(path.rglob("*.json")) if path.is_dir() else [path]
        for candidate in candidates:
            if not candidate.is_file():
                continue
            try:
                payload = json.loads(candidate.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
                failures.append({
                    "path": str(candidate),
                    "reason": type(error).__name__,
                })
                continue
            hint = source_hint or candidate.parent.name
            records = _records_from_payload(payload, path=candidate, source_hint=hint)
            for record, record_hint, record_retrieved, record_url in records:
                try:
                    observation = normalize_observation(
                        record,
                        source_hint=record_hint or hint,
                        retrieved_at_utc=record_retrieved or retrieved_at_utc,
                        source_url=record_url,
                        source_path=str(candidate),
                    )
                except ObservationContractError as error:
                    failures.append({
                        "path": str(candidate),
                        "reason": str(error),
                        "source_record_id": _text(
                            _first(record, "provider_event_id", "id", "slug")
                        ),
                    })
                    continue
                observations.append(observation)
    return observations, failures


def canonical_sha256(payload: Any) -> str:
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
