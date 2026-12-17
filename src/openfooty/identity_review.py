"""Build read-only identity-review dispositions for provider observations.

A team-name match is not a fixture identity. This module produces candidates
and explicit dispositions; it never approves a link or writes canonical data.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from typing import Any, Iterable, Mapping

EXACT_IDENTITY_ESTABLISHED = "EXACT_IDENTITY_ESTABLISHED"
DOCUMENTED_ALIAS_REQUIRED = "DOCUMENTED_ALIAS_REQUIRED"
ELIGIBLE_FOR_LINK_REVIEW = "ELIGIBLE_FOR_LINK_REVIEW"
MULTIPLE_CANDIDATES = "MULTIPLE_CANDIDATES"
COMPETITION_OR_SEASON_CONFLICT = "COMPETITION_OR_SEASON_CONFLICT"
NO_RELIABLE_IDENTITY_EVIDENCE = "NO_RELIABLE_IDENTITY_EVIDENCE"

MAX_ADJACENT_DAYS = 4


def _text(value: object) -> str:
    return str(value or "").strip()


def _name_key(value: object) -> str:
    return "".join(ch for ch in _text(value).casefold() if ch.isalnum())


def _club_key(value: object) -> str:
    key = _name_key(value)
    for prefix in ("afc", "fc", "cf", "sc", "ac", "club"):
        if key.startswith(prefix) and len(key) > len(prefix):
            key = key[len(prefix):]
            break
    for suffix in ("footballclub", "fc", "cf", "sc", "afc", "ac", "club"):
        if key.endswith(suffix) and len(key) > len(suffix):
            return key[: -len(suffix)]
    return key


def club_key(value: object) -> str:
    """Normalize a club name for candidate review; never for automatic linking."""
    return _club_key(value)


COMPETITION_ALIASES = {
    "engpremierleague": "engpl",
    "eslaliga": "eslaliga",
    "laliga": "eslaliga",
    "itseriea": "itseriea",
    "seriea": "itseriea",
    "frligue1": "frligue1",
    "ligue1": "frligue1",
    "ptprimeiraliga": "ptprimeiraliga",
    "primeiraliga": "ptprimeiraliga",
    "engchampionship": "engchampionship",
}


def _competition_key(value: object) -> str:
    key = _name_key(value)
    return COMPETITION_ALIASES.get(key, key)


def _date(value: object) -> date | None:
    try:
        return date.fromisoformat(_text(value)[:10])
    except ValueError:
        return None


def _candidate_index(
    fixtures: Iterable[Mapping[str, Any]],
    teams: Iterable[Mapping[str, Any]],
) -> tuple[
    dict[tuple[str, str, str, str], list[str]],
    dict[tuple[str, str, str], list[str]],
]:
    names = {_text(row.get("team_id")): _club_key(row.get("name")) for row in teams}
    index: dict[tuple[str, str, str, str], list[str]] = defaultdict(list)
    team_date_index: dict[tuple[str, str, str], list[str]] = defaultdict(list)
    for fixture in fixtures:
        home = names.get(_text(fixture.get("home_team_id")), "")
        away = names.get(_text(fixture.get("away_team_id")), "")
        kickoff_date = _text(fixture.get("kickoff_date"))[:10]
        if not (home and away and kickoff_date):
            continue
        key = (
            _competition_key(fixture.get("competition_id")),
            kickoff_date,
            home,
            away,
        )
        index[key].append(_text(fixture.get("fixture_id")))
        team_date_index[(kickoff_date, home, away)].append(
            _text(fixture.get("fixture_id"))
        )
    return index, team_date_index


def _candidates(
    observation: Mapping[str, Any],
    index: Mapping[tuple[str, str, str, str], list[str]],
    aliases: Mapping[str, str],
) -> tuple[list[str], str]:
    home = _club_key(aliases.get(_text(observation.get("home_team")), observation.get("home_team")))
    away = _club_key(aliases.get(_text(observation.get("away_team")), observation.get("away_team")))
    kickoff_date = _text(observation.get("kickoff_date"))[:10] or _text(
        observation.get("kickoff_utc")
    )[:10]
    competition = _competition_key(observation.get("competition_id"))
    if not (home and away and kickoff_date):
        return [], "MISSING_IDENTITY_FIELDS"
    exact = index.get((competition, kickoff_date, home, away), [])
    if exact:
        return sorted(set(exact)), "EXACT_COMPETITION_DATE_TEAMS"
    date_value = _date(kickoff_date)
    if date_value is None:
        return [], "INVALID_DATE"
    adjacent: list[str] = []
    for days in range(1, MAX_ADJACENT_DAYS + 1):
        for offset in (-days, days):
            candidate_date = date.fromordinal(date_value.toordinal() + offset).isoformat()
            adjacent.extend(index.get((competition, candidate_date, home, away), []))
    if adjacent:
        return sorted(set(adjacent)), "ADJACENT_DATE_TEAMS"
    return [], "NO_CANDIDATE"


def _event_key(observation: Mapping[str, Any]) -> tuple[str, str, str]:
    return (
        _text(observation.get("source_id")),
        _text(observation.get("source_record_id") or observation.get("entity_key")),
        _text(observation.get("fixture_identity_key")),
    )


def build_identity_review(
    fixtures: Iterable[Mapping[str, Any]],
    teams: Iterable[Mapping[str, Any]],
    observations: Iterable[Mapping[str, Any]],
    *,
    aliases: Mapping[str, str] | None = None,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    alias_map = aliases or {}
    index, team_date_index = _candidate_index(fixtures, teams)
    grouped: dict[tuple[str, str, str], list[Mapping[str, Any]]] = defaultdict(list)
    for observation in observations:
        grouped[_event_key(observation)].append(observation)

    rows: list[dict[str, Any]] = []
    for event_key, event_rows in grouped.items():
        observation = event_rows[0]
        candidates, reason = _candidates(observation, index, alias_map)
        home_raw = _text(observation.get("home_team"))
        away_raw = _text(observation.get("away_team"))
        alias_used = any(
            alias_map.get(name, name) != name for name in (home_raw, away_raw)
        )
        has_official_context = bool(
            _text(observation.get("source_url"))
            and _text(observation.get("retrieved_at_utc"))
            and (
                _text(observation.get("source_record_id"))
                or _text(observation.get("fixture_identity_key"))
                or _text(observation.get("entity_key"))
            )
        )
        home = _club_key(alias_map.get(home_raw, home_raw))
        away = _club_key(alias_map.get(away_raw, away_raw))
        kickoff_date = _text(observation.get("kickoff_date"))[:10] or _text(
            observation.get("kickoff_utc")
        )[:10]
        if len(candidates) > 1:
            disposition = MULTIPLE_CANDIDATES
        elif len(candidates) == 1 and has_official_context and alias_used:
            disposition = DOCUMENTED_ALIAS_REQUIRED
        elif len(candidates) == 1 and has_official_context:
            disposition = ELIGIBLE_FOR_LINK_REVIEW
        elif len(candidates) == 1:
            disposition = NO_RELIABLE_IDENTITY_EVIDENCE
        elif reason == "NO_CANDIDATE" and team_date_index.get(
            (kickoff_date, home, away)
        ):
            disposition = COMPETITION_OR_SEASON_CONFLICT
        else:
            disposition = NO_RELIABLE_IDENTITY_EVIDENCE
        rows.append({
            "source_id": event_key[0],
            "source_record_id": event_key[1],
            "fixture_identity_key": event_key[2] or event_key[1],
            "home_team": _text(observation.get("home_team")),
            "away_team": _text(observation.get("away_team")),
            "competition_id": _text(observation.get("competition_id")),
            "season_id": _text(observation.get("season_id")),
            "round": _text(observation.get("round")),
            "kickoff_date": _text(observation.get("kickoff_date"))[:10],
            "kickoff_utc": _text(observation.get("kickoff_utc")),
            "source_url": _text(observation.get("source_url")),
            "retrieved_at_utc": _text(observation.get("retrieved_at_utc")),
            "has_official_kickoff": bool(_text(observation.get("kickoff_utc"))),
            "candidate_fixture_ids": candidates,
            "candidate_count": len(candidates),
            "matching_reason": reason,
            "disposition": disposition,
            "alias_required": disposition
            in {DOCUMENTED_ALIAS_REQUIRED, NO_RELIABLE_IDENTITY_EVIDENCE},
        })
    counts = Counter(row["disposition"] for row in rows)
    return {
        "schema_version": "identity-review-v1",
        "generated_at_utc": (now_utc or datetime.now(timezone.utc))
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z"),
        "summary": {
            "source_events": len(rows),
            "field_observations": sum(len(value) for value in grouped.values()),
            **dict(sorted(counts.items())),
        },
        "by_source": dict(sorted(Counter(row["source_id"] for row in rows).items())),
        "by_competition": dict(
            sorted(Counter(row["competition_id"] or "unknown" for row in rows).items())
        ),
        "events": rows,
    }
