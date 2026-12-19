"""Promote retained quarantine provider artifacts into canonical datasets.

Every provider is normalized into the shared provider-fixture export contract
before promotion. Identity, score and statistic conflicts are reported and are
never overwritten. Aggregate-only FPL snapshots are written to a separate
team-availability dataset; FPL player rows use the existing availability.csv
contract without names or free-text news.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import tomllib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from .csv_store import CsvStore
from .provider_fixture_contract import (
    EXPORT_VERSION,
    canonical_status,
    clean,
    identity_key,
    iso_now,
    name_key,
)
from .provider_fixture_ingestion import ingest_provider_export, render_markdown

AVAILABILITY_FIELDS = (
    "fixture_id", "team_id", "player_id", "player_name", "availability",
    "starting_xi", "goalkeeper", "source_id", "source_record_id", "source_url",
    "retrieved_at_utc", "record_hash", "parser_version",
)
TEAM_AVAILABILITY_FIELDS = (
    "team_id", "competition_id", "season_id", "as_of_utc", "player_count",
    "available_count", "doubtful_count", "injured_count", "suspended_count",
    "unavailable_count", "unknown_count", "chance_this_round_json",
    "source_id", "source_url", "retrieved_at_utc", "parser_version",
    "source_record_id", "record_hash",
)
FOOTBALL_CHARTS_COMPETITIONS = {
    "premier": "eng-premier-league",
    "cha": "eng-championship",
    "spain1": "esp-la-liga",
    "spain2": "esp-segunda-division",
    "germany1": "de-bundesliga",
    "germany2": "de-2-bundesliga",
    "italy1": "it-serie-a",
    "italy2": "it-serie-b",
    "france1": "fr-ligue-1",
    "france2": "fr-ligue-2",
    "holland1": "nl-eredivisie",
    "portugal1": "pt-primeira-liga",
    "scot-premier": "sco-premiership",
    "turkey1": "tr-super-lig",
    "saudi1": "saudi-pro-league",
}
FPL_TEAM_ALIASES = {
    "Spurs": "Tottenham Hotspur",
    "Nott'm Forest": "Nottingham Forest",
    "Leeds": "Leeds United",
    "Newcastle": "Newcastle United",
}
API_NINJAS_COMPETITIONS = {
    "epl": "eng-premier-league",
    "championship": "eng-championship",
    "laliga": "esp-la-liga",
    "laliga2": "esp-segunda-division",
    "bundesliga": "de-bundesliga",
    "bundesliga2": "de-2-bundesliga",
    "seriea": "it-serie-a",
    "serieb": "it-serie-b",
    "ligue1": "fr-ligue-1",
    "ligue2": "fr-ligue-2",
    "ucl": "uefa-champions-league",
    "uel": "uefa-europa-league",
    "uecl": "uefa-conference-league",
    "eredivisie": "nl-eredivisie",
    "primeiraliga": "pt-primeira-liga",
    "scottishpremiership": "sco-premiership",
    "superlig": "tr-super-lig",
    "saudiproleague": "saudi-pro-league",
    "worldcup": "fifa-world-cup",
    "afcon": "afcon",
}


def _now() -> str:
    return iso_now()


def _json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _find(root: Path, name: str) -> Path | None:
    matches = sorted(root.rglob(name))
    return matches[-1] if matches else None


def _target_map() -> dict[str, dict[str, Any]]:
    path = Path(__file__).resolve().parents[2] / "config" / "target_competitions.toml"
    payload = tomllib.loads(path.read_text(encoding="utf-8"))
    return {
        clean(row.get("competition_id")): {
            "name": clean(row.get("name")),
            "season_id": clean(row.get("season_id")),
            "season_label": clean(row.get("season_label")),
            "coverage_ids": [clean(value) for value in row.get("coverage_ids", [])],
        }
        for row in payload.get("competitions", [])
        if clean(row.get("competition_id"))
    }


def _target_for(competition_id: str) -> dict[str, Any]:
    targets = _target_map()
    if competition_id in targets:
        return targets[competition_id]
    for target in targets.values():
        if competition_id in target["coverage_ids"]:
            return target
    return {}


def _competition_counts(store: CsvStore) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in store.read("fixtures"):
        competition_id = clean(row.get("competition_id"))
        if competition_id:
            counts[competition_id] = counts.get(competition_id, 0) + 1
    return counts


def _canonical_competition_id(target_id: str, counts: Mapping[str, int]) -> str:
    target = _target_map().get(target_id, {})
    candidates = [target_id, *target.get("coverage_ids", [])]
    populated = [candidate for candidate in candidates if counts.get(candidate, 0)]
    if not populated:
        return target_id
    return max(populated, key=lambda candidate: (counts.get(candidate, 0), candidate == target_id))


def _competition(provider_value: object, mapping: Mapping[str, str] | None = None) -> str:
    value = clean(provider_value)
    if mapping and value.casefold() in mapping:
        return mapping[value.casefold()]
    targets = _target_map()
    if value in targets:
        return value
    for competition_id, target in targets.items():
        aliases = {target["name"].casefold(), *[alias.casefold() for alias in target["coverage_ids"]]}
        if value.casefold() in aliases:
            return competition_id
    return value


def _season(competition_id: str, value: object) -> str:
    target = _target_for(competition_id)
    label = clean(value)
    if ":" in label:
        label = label.rsplit(":", 1)[-1]
    normalized = label.replace("/", "-")
    if normalized == "2026-2027":
        normalized = "2026-27"
    if not normalized:
        normalized = "2026-27"
    if competition_id == target.get("competition_id") and target.get("season_id"):
        return target["season_id"]
    return f"{competition_id}:{normalized}"


def _kickoff(value: object) -> tuple[str, str, str]:
    text = clean(value)
    if not text:
        return "", "", ""
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return "", "", ""
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return "", "", ""
    utc = parsed.astimezone(timezone.utc)
    return utc.date().isoformat(), utc.strftime("%H:%M"), "UTC"


def _date_only(value: object) -> str:
    text = clean(value)
    return text[:10] if len(text) >= 10 and text[4] == "-" and text[7] == "-" else ""


def _observation(
    *,
    source_id: str,
    source_record_id: object,
    competition_id: str,
    season_id: str,
    home_team: object,
    away_team: object,
    kickoff_date: str,
    home_team_id: object = "",
    away_team_id: object = "",
    kickoff_time_local: str = "",
    kickoff_timezone: str = "",
    status: object = "",
    home_score: object = None,
    away_score: object = None,
    half_time_home_score: object = None,
    half_time_away_score: object = None,
    venue: object = "",
    round_value: object = "",
    source_url: object = "",
    retrieved_at_utc: object = "",
) -> dict[str, Any]:
    return {
        "source_record_id": clean(source_record_id),
        "competition_id": competition_id,
        "season_id": season_id,
        "home_team": clean(home_team),
        "away_team": clean(away_team),
        "home_team_id": clean(home_team_id),
        "away_team_id": clean(away_team_id),
        "kickoff_date": kickoff_date,
        "kickoff_time_local": kickoff_time_local,
        "kickoff_timezone": kickoff_timezone,
        "status": canonical_status(status),
        "home_score": clean(home_score) or None,
        "away_score": clean(away_score) or None,
        "half_time_home_score": clean(half_time_home_score),
        "half_time_away_score": clean(half_time_away_score),
        "venue": clean(venue),
        "round": clean(round_value),
        "source_url": clean(source_url),
        "retrieved_at_utc": clean(retrieved_at_utc) or _now(),
    }


def _export(
    source_id: str,
    observations: list[dict[str, Any]],
    *,
    create_missing: bool = True,
    standings: list[dict[str, Any]] | None = None,
    statistics: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "export_version": EXPORT_VERSION,
        "source_id": source_id,
        "generated_at_utc": _now(),
        "create_missing_fixtures": create_missing,
        "observations": observations,
        "standings": standings or [],
        "statistics": statistics or [],
    }


def _api_ninjas(artifact: Path, counts: Mapping[str, int]) -> dict[str, Any]:
    path = _find(artifact, "api_ninjas_daily_snapshot.json")
    if path is None:
        raise FileNotFoundError("API Ninjas snapshot not found")
    payload = _json(path)
    probe = payload.get("api_ninjas", payload)
    retrieved = clean(payload.get("generated_at_utc")) or _now()
    observations = []
    for row in probe.get("observations") or []:
        raw = row.get("raw_provider_row") if isinstance(row.get("raw_provider_row"), dict) else {}
        competition_id = _canonical_competition_id(
            _competition(row.get("league"), API_NINJAS_COMPETITIONS), counts
        )
        kickoff_date, kickoff_time, timezone_name = _kickoff(row.get("start_time"))
        if not (competition_id and kickoff_date and row.get("home_team") and row.get("away_team")):
            continue
        venue = raw.get("venue") if isinstance(raw.get("venue"), dict) else {}
        observations.append(_observation(
            source_id="api-ninjas",
            source_record_id=row.get("game_id"),
            competition_id=competition_id,
            season_id=_season(competition_id, raw.get("season_label")),
            home_team=row.get("home_team"),
            away_team=row.get("away_team"),
            home_team_id=row.get("home_team_id"),
            away_team_id=row.get("away_team_id"),
            kickoff_date=kickoff_date,
            kickoff_time_local=kickoff_time,
            kickoff_timezone=timezone_name,
            status=row.get("status"),
            venue=venue.get("name"),
            round_value=raw.get("round"),
            source_url="https://api.api-ninjas.com/v1/soccermatches",
            retrieved_at_utc=raw.get("updated_at") or retrieved,
        ))
    return _export("api-ninjas", observations)


def _goal_api(artifact: Path, counts: Mapping[str, int]) -> dict[str, Any]:
    path = _find(artifact, "report.json")
    if path is None:
        raise FileNotFoundError("GOAL API report not found")
    payload = _json(path)
    observations = []
    for row in payload.get("fixture_observations") or []:
        kickoff_date, kickoff_time, timezone_name = _kickoff(row.get("kickoff_utc"))
        competition_id = _canonical_competition_id(clean(row.get("target_competition_id")), counts)
        if not (competition_id and kickoff_date and row.get("home_team_name") and row.get("away_team_name")):
            continue
        observations.append(_observation(
            source_id="goal-api",
            source_record_id=row.get("provider_fixture_id"),
            competition_id=competition_id,
            season_id=_season(competition_id, row.get("target_season_id")),
            home_team=row.get("home_team_name"),
            away_team=row.get("away_team_name"),
            home_team_id=row.get("home_team_id"),
            away_team_id=row.get("away_team_id"),
            kickoff_date=kickoff_date,
            kickoff_time_local=kickoff_time,
            kickoff_timezone=timezone_name,
            status=row.get("status_raw"),
            source_url=row.get("source_url"),
            retrieved_at_utc=row.get("retrieved_at_utc"),
        ))
    return _export("goal-api", observations)


def _football_charts(artifact: Path, counts: Mapping[str, int]) -> dict[str, Any]:
    observations: list[dict[str, Any]] = []
    retrieved = _now()
    for path in sorted(artifact.rglob("football-charts-results/raw/*.json")):
        if "headers" in path.name:
            continue
        payload = _json(path)
        competition_id = _canonical_competition_id(
            _competition(payload.get("league"), FOOTBALL_CHARTS_COMPETITIONS), counts
        )
        season_id = _season(competition_id, payload.get("season"))
        target_season = _target_for(competition_id).get("season_id", "")
        if target_season and season_id.rsplit(":", 1)[-1] != target_season.rsplit(":", 1)[-1]:
            continue
        for row in payload.get("matches") or []:
            if not (row.get("homeTeam") and row.get("awayTeam")):
                continue
            score = clean(row.get("score")).split(":", 1)
            if len(score) != 2 or not all(part.isdigit() for part in score):
                continue
            kickoff_date, kickoff_time, timezone_name = _kickoff(row.get("kickoff_utc"))
            half_time = clean(row.get("ht_result")).split(":", 1)
            observations.append(_observation(
                source_id="football-charts-free-api",
                source_record_id=f"result:{row.get('id')}",
                competition_id=competition_id,
                season_id=season_id,
                home_team=row.get("homeTeam"),
                away_team=row.get("awayTeam"),
                kickoff_date=kickoff_date or _date_only(row.get("date")),
                kickoff_time_local=kickoff_time,
                kickoff_timezone=timezone_name,
                status="completed",
                home_score=score[0],
                away_score=score[1],
                half_time_home_score=half_time[0] if len(half_time) == 2 else "",
                half_time_away_score=half_time[1] if len(half_time) == 2 else "",
                source_url=payload.get("source_url"),
                retrieved_at_utc=retrieved,
            ))
    for path in sorted(artifact.rglob("football-charts-fixtures/raw/*.json")):
        if "headers" in path.name:
            continue
        payload = _json(path)
        competition_id = _canonical_competition_id(
            _competition(payload.get("league"), FOOTBALL_CHARTS_COMPETITIONS), counts
        )
        for row in payload.get("matches") or []:
            if not (row.get("home_team") and row.get("away_team")):
                continue
            observations.append(_observation(
                source_id="football-charts-free-api",
                source_record_id=f"fixture:{row.get('slug')}",
                competition_id=competition_id,
                season_id=_season(competition_id, "2026-27"),
                home_team=row.get("home_team"),
                away_team=row.get("away_team"),
                kickoff_date=_date_only(row.get("match_date")),
                kickoff_time_local=clean(row.get("time")),
                status=row.get("status") or "scheduled",
                source_url=payload.get("source_url"),
                retrieved_at_utc=retrieved,
            ))
    return _export("football-charts-free-api", observations, create_missing=False)


def _sportsapipro(artifact: Path, counts: Mapping[str, int]) -> dict[str, Any]:
    path = _find(artifact, "sportsapipro_statistics.json")
    if path is None:
        raise FileNotFoundError("SportsAPI Pro statistics export not found")
    payload = _json(path)
    retrieved = clean(payload.get("generated_at_utc")) or _now()
    observations: list[dict[str, Any]] = []
    statistics: list[dict[str, Any]] = []
    for row in payload.get("observations") or []:
        competition_id = _canonical_competition_id(clean(row.get("competition_id")), counts)
        kickoff_date, kickoff_time, timezone_name = _kickoff(row.get("kickoff_utc"))
        if not (competition_id and kickoff_date and row.get("home_team") and row.get("away_team")):
            continue
        source_record_id = "|".join([
            competition_id, kickoff_date, clean(row.get("home_team_id")),
            clean(row.get("away_team_id")),
        ])
        observations.append(_observation(
            source_id="sportsapipro",
            source_record_id=source_record_id,
            competition_id=competition_id,
            season_id=_season(competition_id, payload.get("season")),
            home_team=row.get("home_team"),
            away_team=row.get("away_team"),
            home_team_id=row.get("home_team_id"),
            away_team_id=row.get("away_team_id"),
            kickoff_date=kickoff_date,
            kickoff_time_local=kickoff_time,
            kickoff_timezone=timezone_name,
            status="completed",
            home_score=row.get("home_goals"),
            away_score=row.get("away_goals"),
            source_url="https://v2.football.sportsapipro.com",
            retrieved_at_utc=retrieved,
        ))
        for metric in row.get("metrics") or []:
            statistic = clean(metric.get("statistic"))
            if not statistic:
                continue
            for side, value_key in (("home", "home_value"), ("away", "away_value")):
                value = metric.get(value_key)
                if value is None:
                    continue
                statistics.append({
                    "source_record_id": source_record_id,
                    "competition_id": competition_id,
                    "team_id": row.get(f"{side}_team_id"),
                    "team_name": row.get(f"{side}_team"),
                    "statistic": statistic,
                    "value": str(value),
                    "unit": clean(metric.get("unit")),
                    "source_url": "https://v2.football.sportsapipro.com",
                    "retrieved_at_utc": retrieved,
                })
    return _export("sportsapipro", observations, statistics=statistics)


def _football_data_co_uk(artifact: Path, counts: Mapping[str, int]) -> dict[str, Any]:
    path = _find(artifact, "football_data_co_uk_observations.json")
    if path is None:
        raise FileNotFoundError("football-data.co.uk observations not found")
    payload = _json(path)
    observations = []
    for row in payload if isinstance(payload, list) else []:
        competition_id = _canonical_competition_id(_competition(row.get("competition_id")), counts)
        kickoff_date = clean(row.get("kickoff_date"))
        if not (competition_id and kickoff_date and row.get("home_team") and row.get("away_team")):
            continue
        observations.append(_observation(
            source_id="football-data-co-uk",
            source_record_id=row.get("source_record_id"),
            competition_id=competition_id,
            season_id=_season(competition_id, "2026-27"),
            home_team=row.get("home_team"),
            away_team=row.get("away_team"),
            home_team_id=row.get("home_team_id"),
            away_team_id=row.get("away_team_id"),
            kickoff_date=kickoff_date,
            kickoff_time_local=clean(row.get("kickoff_time_local")),
            kickoff_timezone=clean(row.get("kickoff_timezone")),
            status=row.get("result_status") or row.get("status") or "completed",
            home_score=row.get("home_score"),
            away_score=row.get("away_score"),
            half_time_home_score=row.get("half_time_home_score"),
            half_time_away_score=row.get("half_time_away_score"),
            source_url=row.get("source_url"),
            retrieved_at_utc=row.get("retrieved_at_utc"),
        ))
    return _export("football-data-co-uk", observations, create_missing=False)


def _premier_league(artifact: Path, counts: Mapping[str, int]) -> dict[str, Any]:
    fixtures_path = _find(artifact, "fixtures.json")
    statistics_path = _find(artifact, "statistics.json")
    if fixtures_path is None or statistics_path is None:
        raise FileNotFoundError("Premier League fixtures/statistics export not found")
    fixtures = _json(fixtures_path)
    statistics_payload = _json(statistics_path)
    observations = []
    for row in fixtures if isinstance(fixtures, list) else []:
        kickoff_date, kickoff_time, timezone_name = _kickoff(row.get("kickoff_utc"))
        home = row.get("home_team") if isinstance(row.get("home_team"), dict) else {}
        away = row.get("away_team") if isinstance(row.get("away_team"), dict) else {}
        if not (kickoff_date and home.get("name") and away.get("name")):
            continue
        observations.append(_observation(
            source_id="premier-league-pulselive",
            source_record_id=row.get("provider_event_id"),
            competition_id=_canonical_competition_id(clean(row.get("competition_id")), counts),
            season_id=_season(_canonical_competition_id(clean(row.get("competition_id")), counts), row.get("season_id")),
            home_team=home.get("name"),
            away_team=away.get("name"),
            home_team_id=home.get("id"),
            away_team_id=away.get("id"),
            kickoff_date=kickoff_date,
            kickoff_time_local=kickoff_time,
            kickoff_timezone=timezone_name,
            status=row.get("status"),
            home_score=row.get("home_score"),
            away_score=row.get("away_score"),
            source_url=row.get("source_url"),
            retrieved_at_utc=row.get("retrieved_at_utc"),
        ))
    statistics = []
    for row in statistics_payload if isinstance(statistics_payload, list) else []:
        for team in row.get("teams") or []:
            for metric, value in (team.get("metrics") or {}).items():
                if not isinstance(value, dict) or value.get("value") in (None, ""):
                    continue
                statistics.append({
                    "source_record_id": row.get("provider_event_id"),
                    "competition_id": clean(row.get("competition_id")),
                    "team_id": team.get("team_id"),
                    "team_name": team.get("team_name"),
                    "statistic": clean(metric),
                    "value": clean(value.get("value")),
                    "unit": clean(value.get("unit")),
                    "source_url": row.get("source_url"),
                    "retrieved_at_utc": row.get("retrieved_at_utc"),
                })
    return _export("premier-league-pulselive", observations, statistics=statistics)


def _availability_hash(row: Mapping[str, Any]) -> str:
    payload = "|".join(clean(row.get(field)) for field in AVAILABILITY_FIELDS if field != "record_hash")
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _team_availability_hash(row: Mapping[str, Any]) -> str:
    payload = "|".join(clean(row.get(field)) for field in TEAM_AVAILABILITY_FIELDS if field != "record_hash")
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _read_csv(path: Path, fields: tuple[str, ...]) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return [{field: clean(row.get(field)) for field in fields} for row in csv.DictReader(handle)]


def _write_csv(path: Path, fields: tuple[str, ...], rows: Iterable[Mapping[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    materialized = list(rows)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in materialized:
            writer.writerow({field: clean(row.get(field)) for field in fields})
    return len(materialized)


def _team_index(store: CsvStore) -> tuple[dict[str, str], dict[str, str]]:
    by_name: dict[str, str] = {}
    by_identity: dict[str, str] = {}
    for row in store.read("teams"):
        team_id = clean(row.get("team_id"))
        name = clean(row.get("name"))
        if not team_id or not name:
            continue
        by_name.setdefault(name_key(name), team_id)
        identity = identity_key(name)
        if identity:
            by_identity.setdefault(identity, team_id)
    return by_name, by_identity


def _resolve_team(name: object, by_name: Mapping[str, str], by_identity: Mapping[str, str]) -> str:
    key = name_key(name)
    if key in by_name:
        return by_name[key]
    identity = identity_key(name)
    return by_identity.get(identity, "") if identity else ""


def _next_fixture_id(store: CsvStore, team_id: str, as_of: str) -> str:
    candidates = []
    for row in store.read("fixtures"):
        if team_id not in {clean(row.get("home_team_id")), clean(row.get("away_team_id"))}:
            continue
        if clean(row.get("status")).casefold() not in {"scheduled", "unknown", ""}:
            continue
        date = clean(row.get("kickoff_date"))
        if date and date >= as_of[:10]:
            candidates.append((date, clean(row.get("kickoff_time_local")), clean(row.get("fixture_id"))))
    if not candidates:
        return ""
    candidates.sort()
    earliest = candidates[0][:2]
    matches = [row for row in candidates if row[:2] == earliest]
    return matches[0][2] if len(matches) == 1 else ""


def _fpl(artifact: Path, store: CsvStore, output: Path, counts: Mapping[str, int]) -> dict[str, Any]:
    path = _find(artifact, "fpl_availability_snapshot.json")
    if path is None:
        raise FileNotFoundError("FPL availability snapshot not found")
    snapshot = _json(path)
    retrieved = clean(snapshot.get("retrieved_at_utc")) or _now()
    competition_id = _canonical_competition_id("eng-premier-league", counts)
    season_id = _season(competition_id, "2026-27")
    by_name, by_identity = _team_index(store)
    team_names = {
        int(row.get("team_id")): clean(row.get("team_name"))
        for row in snapshot.get("team_summaries") or []
        if str(row.get("team_id", "")).isdigit()
    }
    availability_rows = []
    team_rows = []
    unmatched = []
    for row in snapshot.get("players") or []:
        try:
            team_number = int(row.get("team_id"))
        except (TypeError, ValueError):
            continue
        team_name = FPL_TEAM_ALIASES.get(team_names.get(team_number, ""), team_names.get(team_number, ""))
        team_id = _resolve_team(team_name, by_name, by_identity)
        if not team_id:
            unmatched.append({"team_name": team_name, "reason": "unresolved_team"})
            continue
        status = clean(row.get("status")).casefold()
        availability = "available" if status == "a" else "doubtful" if status == "d" else "unavailable" if status in {"i", "s", "u", "n"} else "unknown"
        record = {
            "fixture_id": _next_fixture_id(store, team_id, retrieved),
            "team_id": team_id,
            "player_id": f"fpl:{row.get('element_id')}",
            "player_name": "",
            "availability": availability,
            "starting_xi": "",
            "goalkeeper": "true" if row.get("element_type") == 1 else "false",
            "source_id": "fpl",
            "source_record_id": f"fpl:{snapshot.get('snapshot_id')}:{row.get('element_id')}",
            "source_url": "https://fantasy.premierleague.com/api/bootstrap-static/",
            "retrieved_at_utc": retrieved,
            "parser_version": "fpl-canonical-availability-v1",
        }
        record["record_hash"] = _availability_hash(record)
        availability_rows.append(record)
    for row in snapshot.get("team_summaries") or []:
        team_name = FPL_TEAM_ALIASES.get(clean(row.get("team_name")), clean(row.get("team_name")))
        team_id = _resolve_team(team_name, by_name, by_identity)
        if not team_id:
            unmatched.append({"team_name": team_name, "reason": "unresolved_team"})
            continue
        status_counts = row.get("status_counts") if isinstance(row.get("status_counts"), dict) else {}
        available = int(status_counts.get("a", 0))
        doubtful = int(status_counts.get("d", 0))
        injured = int(status_counts.get("i", 0))
        suspended = int(status_counts.get("s", 0))
        unavailable = int(status_counts.get("u", 0)) + int(status_counts.get("n", 0))
        total = int(row.get("player_records", 0))
        record = {
            "team_id": team_id,
            "competition_id": competition_id,
            "season_id": season_id,
            "as_of_utc": retrieved,
            "player_count": str(total),
            "available_count": str(available),
            "doubtful_count": str(doubtful),
            "injured_count": str(injured),
            "suspended_count": str(suspended),
            "unavailable_count": str(unavailable),
            "unknown_count": str(max(0, total - available - doubtful - injured - suspended - unavailable)),
            "chance_this_round_json": json.dumps(row.get("chance_this_round_counts") or {}, sort_keys=True, separators=(",", ":")),
            "source_id": "fpl",
            "source_url": "https://fantasy.premierleague.com/api/bootstrap-static/",
            "retrieved_at_utc": retrieved,
            "parser_version": "fpl-canonical-team-availability-v1",
            "source_record_id": f"fpl:team:{row.get('team_id')}:{snapshot.get('snapshot_id')}",
        }
        record["record_hash"] = _team_availability_hash(record)
        team_rows.append(record)
    availability_path = output / "availability.csv"
    existing = _read_csv(availability_path, AVAILABILITY_FIELDS)
    by_key = {
        (row.get("fixture_id"), row.get("team_id"), row.get("player_id")): row
        for row in existing
    }
    for row in availability_rows:
        key = (row.get("fixture_id"), row.get("team_id"), row.get("player_id"))
        previous = by_key.get(key)
        if previous is None or previous.get("source_id") == "fpl":
            by_key[key] = row
    availability_written = _write_csv(availability_path, AVAILABILITY_FIELDS, by_key.values())
    team_path = output / "team_availability.csv"
    existing_team = _read_csv(team_path, TEAM_AVAILABILITY_FIELDS)
    team_by_key = {
        (row.get("team_id"), row.get("as_of_utc"), row.get("source_id")): row
        for row in existing_team
    }
    for row in team_rows:
        team_by_key[(row.get("team_id"), row.get("as_of_utc"), row.get("source_id"))] = row
    team_written = _write_csv(team_path, TEAM_AVAILABILITY_FIELDS, team_by_key.values())
    return {
        "source_id": "fpl",
        "report_type": "provider_ingestion",
        "generated_at_utc": _now(),
        "artifact": str(path),
        "rows_written": len(availability_rows) + len(team_rows),
        "availability_rows_written": len(availability_rows),
        "team_availability_rows_written": len(team_rows),
        "availability_total_rows": availability_written,
        "team_availability_total_rows": team_written,
        "unmatched_count": len(unmatched),
        "unmatched": unmatched,
        "canonical_writes": ["availability", "team_availability"],
        "prediction_use": False,
        "training_use": False,
    }


def _render_simple(report: Mapping[str, Any]) -> str:
    lines = [
        f"# {report.get('source_id')} canonical ingestion",
        "",
        f"- Rows written: {report.get('rows_written', 0)}",
        f"- Availability rows: {report.get('availability_rows_written', 0)}",
        f"- Team availability rows: {report.get('team_availability_rows_written', 0)}",
        f"- Unmatched: {report.get('unmatched_count', 0)}",
        "",
        "Existing canonical rows are never overwritten.",
    ]
    return "\n".join(lines) + "\n"


def _write_report(report: Mapping[str, Any], output: Path) -> Path:
    output.mkdir(parents=True, exist_ok=True)
    stamp = clean(report.get("generated_at_utc")).replace("-", "").replace(":", "")
    path = output / f"{report['source_id']}_fixture_ingestion_{stamp}.json"
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    text = render_markdown(report) if "observation_count" in report else _render_simple(report)
    path.with_suffix(".md").write_text(text, encoding="utf-8")
    return path


def ingest(provider: str, artifact: str | Path, data_dir: str | Path, output_dir: str | Path, *, dry_run: bool = False) -> dict[str, Any]:
    artifact_path = Path(artifact)
    output = Path(output_dir)
    store = CsvStore(data_dir)
    if provider == "highlightly":
        from .highlightly_ingestion import ingest_highlightly
        report = ingest_highlightly(store, artifact_path, output_dir=output, dry_run=dry_run)
        if not dry_run:
            canonical_report = {
                **report,
                "report_type": "provider_fixture_ingestion",
                "rows_written": (
                    report.get("statistics_rows_written", 0)
                    + report.get("standings_rows_written", 0)
                    + report.get("availability_rows_written", 0)
                    + report.get("fixture_observation_rows", 0)
                ),
                "unmatched_count": len(report.get("statistics_unmatched", []))
                + len(report.get("standings_skipped", []))
                + len(report.get("availability_unmatched", [])),
                "conflict_count": len(report.get("statistics_conflicts", []))
                + len(report.get("availability_conflicts", [])),
            }
            _write_report(canonical_report, output)
        return report
    counts = _competition_counts(store)
    if provider == "fpl":
        report = _fpl(artifact_path, store, output, counts)
        if not dry_run:
            _write_report(report, output)
        return report
    builders = {
        "api-ninjas": _api_ninjas,
        "goal-api": _goal_api,
        "football-charts-free-api": _football_charts,
        "sportsapipro": _sportsapipro,
        "football-data-co-uk": _football_data_co_uk,
        "premier-league-pulselive": _premier_league,
    }
    if provider not in builders:
        raise ValueError(f"Unsupported provider: {provider}")
    export = builders[provider](artifact_path, counts)
    output.mkdir(parents=True, exist_ok=True)
    export_path = output / f"{export['source_id']}_provider_export.json"
    export_path.write_text(json.dumps(export, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    report = ingest_provider_export(store, export_path, dry_run=dry_run)
    if not dry_run:
        _write_report(report, output)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", required=True, choices=(
        "highlightly", "api-ninjas", "goal-api", "football-charts-free-api",
        "sportsapipro", "fpl", "football-data-co-uk", "premier-league-pulselive",
    ))
    parser.add_argument("--artifact", required=True)
    parser.add_argument("--data-dir", default="data/processed")
    parser.add_argument("--output", default="data/processed")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    report = ingest(args.provider, args.artifact, args.data_dir, args.output, dry_run=args.dry_run)
    print(json.dumps({
        "status": "DRY_RUN" if args.dry_run else "INGESTED",
        "source_id": report.get("source_id", args.provider),
        "rows_written": report.get("rows_written", 0),
        "unmatched": report.get("unmatched_count", 0),
        "ambiguous": report.get("ambiguous_count", 0),
        "conflicts": report.get("conflict_count", 0),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
