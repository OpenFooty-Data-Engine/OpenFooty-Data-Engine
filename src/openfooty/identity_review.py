"""Build read-only identity-review dispositions for provider observations.

A team-name match is not a fixture identity. This module produces candidates
and explicit dispositions; it never approves a link or writes canonical data.
"""

from __future__ import annotations

import hashlib
import json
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


def _season_key(value: object) -> str:
    return _name_key(value)


def _candidate_index(
    fixtures: Iterable[Mapping[str, Any]],
    teams: Iterable[Mapping[str, Any]],
) -> tuple[
    dict[tuple[str, str, str, str], list[str]],
    dict[tuple[str, str, str], list[str]],
    dict[tuple[str, str, str, str, str], list[str]],
    dict[tuple[str, str, str, str], list[str]],
]:
    names = {_text(row.get("team_id")): _club_key(row.get("name")) for row in teams}
    index: dict[tuple[str, str, str, str], list[str]] = defaultdict(list)
    team_date_index: dict[tuple[str, str, str], list[str]] = defaultdict(list)
    season_index: dict[tuple[str, str, str, str, str], list[str]] = defaultdict(list)
    native_index: dict[tuple[str, str, str, str], list[str]] = defaultdict(list)
    for fixture in fixtures:
        home = names.get(_text(fixture.get("home_team_id")), "")
        away = names.get(_text(fixture.get("away_team_id")), "")
        kickoff_date = _text(fixture.get("kickoff_date"))[:10]
        if not (home and away and kickoff_date):
            continue
        competition = _competition_key(fixture.get("competition_id"))
        season = _season_key(fixture.get("season_id"))
        fixture_id = _text(fixture.get("fixture_id"))
        index[(competition, kickoff_date, home, away)].append(fixture_id)
        team_date_index[(kickoff_date, home, away)].append(fixture_id)
        if season:
            season_index[(competition, season, kickoff_date, home, away)].append(fixture_id)
        home_id = _text(fixture.get("home_team_id"))
        away_id = _text(fixture.get("away_team_id"))
        if season and home_id and away_id:
            native_index[(season, home_id, away_id, kickoff_date)].append(fixture_id)
    return index, team_date_index, season_index, native_index


def _candidates(
    observation: Mapping[str, Any],
    index: Mapping[tuple[str, str, str, str], list[str]],
    aliases: Mapping[str, str],
    *,
    season_index: Mapping[tuple[str, str, str, str, str], list[str]] | None = None,
    native_index: Mapping[tuple[str, str, str, str], list[str]] | None = None,
    team_crosswalk: Mapping[tuple[str, str], str] | None = None,
    event_crosswalk: Mapping[tuple[str, str], str] | None = None,
) -> tuple[list[str], str]:
    source_id = _text(observation.get("source_id"))
    source_record_id = _text(
        observation.get("source_record_id") or observation.get("entity_key")
    )
    if event_crosswalk and (source_id, source_record_id) in event_crosswalk:
        return [event_crosswalk[(source_id, source_record_id)]], "NATIVE_EVENT_CROSSWALK"

    home = _club_key(aliases.get(_text(observation.get("home_team")), observation.get("home_team")))
    away = _club_key(aliases.get(_text(observation.get("away_team")), observation.get("away_team")))
    kickoff_date = _text(observation.get("kickoff_date"))[:10] or _text(
        observation.get("kickoff_utc")
    )[:10]
    competition = _competition_key(observation.get("competition_id"))
    season = _season_key(
        observation.get("season_id") or observation.get("source_season_id")
    )
    if not (home and away and kickoff_date):
        return [], "MISSING_IDENTITY_FIELDS"

    source_home_id = _text(
        observation.get("source_home_team_id") or observation.get("home_team_id")
    )
    source_away_id = _text(
        observation.get("source_away_team_id") or observation.get("away_team_id")
    )
    if team_crosswalk and native_index and season and source_home_id and source_away_id:
        canonical_home = team_crosswalk.get((source_id, source_home_id))
        canonical_away = team_crosswalk.get((source_id, source_away_id))
        if canonical_home and canonical_away:
            native = native_index.get((season, canonical_home, canonical_away, kickoff_date), [])
            if native:
                return sorted(set(native)), "NATIVE_TEAM_IDS_SEASON_DATE"

    if season and season_index:
        exact = season_index.get((competition, season, kickoff_date, home, away), [])
        if exact:
            return sorted(set(exact)), "EXACT_COMPETITION_SEASON_DATE_TEAMS"
        date_value = _date(kickoff_date)
        if date_value is None:
            return [], "INVALID_DATE"
        adjacent: list[str] = []
        for days in range(1, MAX_ADJACENT_DAYS + 1):
            for offset in (-days, days):
                candidate_date = date.fromordinal(date_value.toordinal() + offset).isoformat()
                adjacent.extend(
                    season_index.get((competition, season, candidate_date, home, away), [])
                )
        if adjacent:
            return sorted(set(adjacent)), "ADJACENT_DATE_TEAMS_SEASON"
        return [], "NO_CANDIDATE_IN_SEASON"

    exact = index.get((competition, kickoff_date, home, away), [])
    if exact:
        return sorted(set(exact)), "EXACT_COMPETITION_DATE_TEAMS"
    date_value = _date(kickoff_date)
    if date_value is None:
        return [], "INVALID_DATE"
    adjacent = []
    for days in range(1, MAX_ADJACENT_DAYS + 1):
        for offset in (-days, days):
            candidate_date = date.fromordinal(date_value.toordinal() + offset).isoformat()
            adjacent.extend(index.get((competition, candidate_date, home, away), []))
    if adjacent:
        return sorted(set(adjacent)), "ADJACENT_DATE_TEAMS"
    return [], "NO_CANDIDATE"


def _event_hash(rows: Iterable[Mapping[str, Any]]) -> str:
    payload = json.dumps(
        [dict(row) for row in rows], ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _review_id(source_id: str, source_event_id: str, evidence_hash: str) -> str:
    payload = f"{source_id}|{source_event_id}|{evidence_hash}".encode("utf-8")
    return f"identity:{hashlib.sha256(payload).hexdigest()[:20]}"


def _fixture_details(
    fixture_ids: Iterable[str], fixtures: Iterable[Mapping[str, Any]]
) -> list[dict[str, Any]]:
    wanted = set(fixture_ids)
    return [
        {
            "fixture_id": _text(fixture.get("fixture_id")),
            "competition_id": _text(fixture.get("competition_id")),
            "season_id": _text(fixture.get("season_id")),
            "home_team_id": _text(fixture.get("home_team_id")),
            "away_team_id": _text(fixture.get("away_team_id")),
            "kickoff_date": _text(fixture.get("kickoff_date"))[:10],
            "kickoff_time_local": _text(fixture.get("kickoff_time_local")),
            "kickoff_timezone": _text(fixture.get("kickoff_timezone")),
        }
        for fixture in fixtures
        if _text(fixture.get("fixture_id")) in wanted
    ]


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
    team_crosswalk: Mapping[tuple[str, str], str] | None = None,
    event_crosswalk: Mapping[tuple[str, str], str] | None = None,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    alias_map = aliases or {}
    index, team_date_index, season_index, native_index = _candidate_index(fixtures, teams)
    fixture_rows = [dict(row) for row in fixtures]
    grouped: dict[tuple[str, str, str], list[Mapping[str, Any]]] = defaultdict(list)
    for observation in observations:
        grouped[_event_key(observation)].append(observation)

    rows: list[dict[str, Any]] = []
    for event_key, event_rows in grouped.items():
        observation = event_rows[0]
        candidates, reason = _candidates(
            observation,
            index,
            alias_map,
            season_index=season_index,
            native_index=native_index,
            team_crosswalk=team_crosswalk,
            event_crosswalk=event_crosswalk,
        )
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
        season_value = _text(
            observation.get("season_id") or observation.get("source_season_id")
        )
        if len(candidates) > 1:
            disposition = MULTIPLE_CANDIDATES
        elif len(candidates) == 1 and has_official_context and reason in {
            "NATIVE_EVENT_CROSSWALK", "NATIVE_TEAM_IDS_SEASON_DATE"
        }:
            disposition = EXACT_IDENTITY_ESTABLISHED
        elif len(candidates) == 1 and has_official_context and alias_used:
            disposition = DOCUMENTED_ALIAS_REQUIRED
        elif len(candidates) == 1 and has_official_context:
            disposition = ELIGIBLE_FOR_LINK_REVIEW
        elif len(candidates) == 1:
            disposition = NO_RELIABLE_IDENTITY_EVIDENCE
        elif reason in {"NO_CANDIDATE", "NO_CANDIDATE_IN_SEASON"} and team_date_index.get(
            (kickoff_date, home, away)
        ):
            disposition = COMPETITION_OR_SEASON_CONFLICT
        else:
            disposition = NO_RELIABLE_IDENTITY_EVIDENCE
        evidence_hash = _event_hash(event_rows)
        source_event_id = event_key[1] or event_key[2]
        rows.append({
            "review_id": _review_id(event_key[0], source_event_id, evidence_hash),
            "source_id": event_key[0],
            "source_record_id": event_key[1],
            "source_event_id": source_event_id,
            "source_competition_id": _text(
                observation.get("source_competition_id") or observation.get("competition_id")
            ),
            "source_season_id": _text(
                observation.get("source_season_id") or observation.get("season_id")
            ),
            "fixture_identity_key": event_key[2] or event_key[1],
            "official_home_team_id": _text(observation.get("home_team_id")),
            "official_away_team_id": _text(observation.get("away_team_id")),
            "official_home_name": _text(observation.get("home_team")),
            "official_away_name": _text(observation.get("away_team")),
            "official_kickoff_utc": _text(observation.get("kickoff_utc")),
            "home_team": _text(observation.get("home_team")),
            "away_team": _text(observation.get("away_team")),
            "competition_id": _text(observation.get("competition_id")),
            "season_id": season_value,
            "source_home_team_id": _text(
                observation.get("source_home_team_id") or observation.get("home_team_id")
            ),
            "source_away_team_id": _text(
                observation.get("source_away_team_id") or observation.get("away_team_id")
            ),
            "season_evidence": "PRESENT" if season_value else "MISSING",
            "matching_evidence": reason,
            "round": _text(observation.get("round")),
            "kickoff_date": _text(observation.get("kickoff_date"))[:10],
            "kickoff_utc": _text(observation.get("kickoff_utc")),
            "source_url": _text(observation.get("source_url")),
            "retrieved_at_utc": _text(observation.get("retrieved_at_utc")),
            "has_official_kickoff": bool(_text(observation.get("kickoff_utc"))),
            "candidate_fixture_ids": candidates,
            "canonical_candidates": _fixture_details(candidates, fixture_rows),
            "candidate_count": len(candidates),
            "matching_reason": reason,
            "identity_reason": reason,
            "review_status": disposition,
            "evidence_hash": evidence_hash,
            "field_observation_count": len(event_rows),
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
            "published_time_review_packets": sum(
                1 for row in rows if row["has_official_kickoff"]
            ),
            **dict(sorted(counts.items())),
        },
        "packets": rows,
        "published_time_packets": [row for row in rows if row["has_official_kickoff"]],
        "by_source": dict(sorted(Counter(row["source_id"] for row in rows).items())),
        "by_competition": dict(
            sorted(Counter(row["competition_id"] or "unknown" for row in rows).items())
        ),
        "events": rows,
    }


def build_identity_review_queue(
    packets: Iterable[Mapping[str, Any]],
    audit: Mapping[str, Any],
    *,
    fixtures: Iterable[Mapping[str, Any]] = (),
    teams: Iterable[Mapping[str, Any]] = (),
    classifications: Iterable[str] = (
        "IDENTITY_UNRESOLVED_OFFICIAL_PUBLICATION",
        "OFFICIAL_TIME_PUBLISHED_UNMATCHED",
        "OFFICIAL_TIME_PUBLISHED_UNPROMOTED",
    ),
) -> dict[str, Any]:
    """Build one review packet per audited fixture with candidate official events."""
    wanted = set(classifications)
    fixture_by_id = {
        _text(row.get("fixture_id")): dict(row)
        for row in fixtures
        if _text(row.get("fixture_id"))
    }
    team_names = {
        _text(row.get("team_id")): _text(row.get("name"))
        for row in teams
    }
    packet_rows = [dict(row) for row in packets if isinstance(row, Mapping)]
    by_event = {
        (_text(row.get("source_id")), _text(row.get("source_event_id"))): row
        for row in packet_rows
    }
    queue = []
    for audit_row in audit.get("fixtures", []):
        if not isinstance(audit_row, Mapping) or audit_row.get("classification") not in wanted:
            continue
        fixture_id = _text(audit_row.get("fixture_id"))
        fixture = fixture_by_id.get(fixture_id, {})
        competition_id = _text(audit_row.get("competition_id"))
        fixture_date = _date(audit_row.get("kickoff_date"))
        home_name = team_names.get(_text(fixture.get("home_team_id")), "")
        away_name = team_names.get(_text(fixture.get("away_team_id")), "")
        home_key = _club_key(home_name)
        away_key = _club_key(away_name)
        exact_event = audit_row.get("official_event") or {}
        exact_key = (
            _text(exact_event.get("source_id")),
            _text(exact_event.get("source_record_id")),
        )
        candidates = []
        seen = set()
        exact_packet = by_event.get(exact_key)
        if exact_packet:
            candidates.append(exact_packet)
            seen.add(_text(exact_packet.get("review_id")))
        for packet in packet_rows:
            review_id = _text(packet.get("review_id"))
            if review_id in seen:
                continue
            packet_date = _date(packet.get("kickoff_date"))
            if fixture_date is None or packet_date is None:
                continue
            if abs((packet_date - fixture_date).days) > MAX_ADJACENT_DAYS:
                continue
            if _competition_key(packet.get("competition_id")) != _competition_key(competition_id):
                continue
            packet_home = _club_key(packet.get("official_home_name"))
            packet_away = _club_key(packet.get("official_away_name"))
            same_teams = packet_home == home_key and packet_away == away_key
            if same_teams or packet_date == fixture_date:
                candidates.append(packet)
                seen.add(review_id)
            if len(candidates) >= 20:
                break
        official_kickoff = _text(exact_event.get("kickoff_utc")) or next(
            (
                _text(item.get("official_kickoff_utc"))
                for item in candidates
                if _text(item.get("official_kickoff_utc"))
            ),
            "",
        )
        evidence_payload = json.dumps(
            {"audit": dict(audit_row), "candidates": candidates},
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        queue.append({
            "review_id": f"fixture-identity:{hashlib.sha256(evidence_payload).hexdigest()[:20]}",
            "fixture_id": fixture_id,
            "competition_id": competition_id,
            "season_id": _text(audit_row.get("season_id")),
            "fixture_date": _text(audit_row.get("kickoff_date"))[:10],
            "canonical_home_team_id": _text(fixture.get("home_team_id")),
            "canonical_away_team_id": _text(fixture.get("away_team_id")),
            "canonical_home_name": home_name,
            "canonical_away_name": away_name,
            "official_kickoff_utc": official_kickoff,
            "audit_classification": _text(audit_row.get("classification")),
            "identity_reason": _text(audit_row.get("classification")),
            "review_status": (
                "OFFICIAL_TIME_PUBLISHED_IDENTITY_REVIEW"
                if official_kickoff
                else "OFFICIAL_PUBLICATION_IDENTITY_REVIEW"
                if candidates
                else "NO_OFFICIAL_EVENT_MATCH"
            ),
            "candidate_official_events": [
                {
                    "review_id": _text(item.get("review_id")),
                    "source_id": _text(item.get("source_id")),
                    "source_event_id": _text(item.get("source_event_id")),
                    "source_competition_id": _text(item.get("source_competition_id")),
                    "source_season_id": _text(item.get("source_season_id")),
                    "official_home_team_id": _text(item.get("official_home_team_id")),
                    "official_away_team_id": _text(item.get("official_away_team_id")),
                    "official_home_name": _text(item.get("official_home_name")),
                    "official_away_name": _text(item.get("official_away_name")),
                    "official_kickoff_utc": _text(item.get("official_kickoff_utc")),
                    "kickoff_date": _text(item.get("kickoff_date"))[:10],
                    "disposition": _text(item.get("disposition")),
                    "evidence_hash": _text(item.get("evidence_hash")),
                }
                for item in candidates
            ],
            "candidate_count": len(candidates),
            "evidence_hash": hashlib.sha256(evidence_payload).hexdigest(),
        })
    return {
        "schema_version": "identity-review-queue-v1",
        "summary": {
            "queue_items": len(queue),
            "by_classification": dict(sorted(Counter(
                _text(item.get("audit_classification")) for item in queue
            ).items())),
            "by_review_status": dict(sorted(Counter(
                _text(item.get("review_status")) for item in queue
            ).items())),
            "with_published_time": sum(1 for item in queue if item.get("official_kickoff_utc")),
            "without_candidate_event": sum(
                1 for item in queue if not item.get("candidate_official_events")
            ),
        },
        "packets": queue,
    }
