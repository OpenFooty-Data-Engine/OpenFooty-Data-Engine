"""Promote approved provider fixture exports into canonical datasets.

Promotion is append-only and fail-closed. A provider may create a canonical
fixture only when no existing fixture matches the same competition, season,
team pairing and nearby date. Existing fixtures, results and standings are
never overwritten; disagreements are reported as conflicts.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from . import source_control
from .csv_store import CsvStore
from .provider_fixture_contract import (
    clean,
    ensure_export,
    identity_key,
    kickoff_date,
    name_key,
    provenance,
    record_hash,
    score,
    stable_id,
)

PARSER_VERSION = "provider-fixture-ingestion-v1"
FIXTURE_FIELDS = (
    "fixture_id", "competition_id", "season_id", "home_team_id", "away_team_id",
    "kickoff_date", "kickoff_time_local", "kickoff_timezone", "status", "venue", "round",
)
RESULT_FIELDS = (
    "fixture_id", "home_score", "away_score", "half_time_home_score",
    "half_time_away_score", "result_status",
)
STANDING_FIELDS = (
    "competition_id", "season_id", "team_id", "position", "played", "won", "drawn",
    "lost", "goals_for", "goals_against", "goal_difference", "points",
    "ranking_method", "is_official",
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _within_days(left: str, right: str, days: int = 3) -> bool:
    try:
        delta = datetime.fromisoformat(left) - datetime.fromisoformat(right)
    except ValueError:
        return False
    return abs(delta.days) <= days


def _load_aliases(store: CsvStore, source_id: str) -> dict[tuple[str, str], str]:
    aliases: dict[tuple[str, str], str] = {}
    for row in store.read("team_aliases"):
        if clean(row.get("source_id")) != source_id:
            continue
        team_id = clean(row.get("team_id"))
        competition_id = clean(row.get("competition_id"))
        alias = clean(row.get("alias") or row.get("source_team_name"))
        if team_id and alias:
            aliases[(name_key(alias), competition_id)] = team_id
    return aliases


def _team_lookup(
    teams: Mapping[str, Mapping[str, str]],
) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    by_name: dict[str, list[str]] = defaultdict(list)
    by_identity: dict[str, list[str]] = defaultdict(list)
    for team_id, row in teams.items():
        key = name_key(row.get("name"))
        if key:
            by_name[key].append(team_id)
        identity = identity_key(row.get("name"))
        if identity:
            by_identity[identity].append(team_id)
    return by_name, by_identity


def _resolve_team(
    *,
    source_id: str,
    source_team_id: object,
    source_name: object,
    competition_id: str,
    teams: dict[str, dict[str, str]],
    by_name: Mapping[str, list[str]],
    by_identity: Mapping[str, list[str]],
    aliases: Mapping[tuple[str, str], str],
    create: bool,
    source_url: str,
    retrieved_at_utc: str,
    competition_teams: Mapping[str, set[str]] | None = None,
) -> tuple[str, str]:
    key = name_key(source_name)
    alias = aliases.get((key, competition_id)) or aliases.get((key, ""))
    if alias and alias in teams:
        return alias, "reviewed_alias"
    in_competition = (competition_teams or {}).get(competition_id, set())
    matches = by_name.get(key, [])
    if len(matches) == 1:
        return matches[0], "exact_name"
    if len(matches) > 1:
        scoped = [team_id for team_id in matches if team_id in in_competition]
        if len(scoped) == 1:
            return scoped[0], "competition_scoped_exact_name"
    identity = identity_key(source_name)
    identity_matches = by_identity.get(identity, []) if identity else []
    if len(identity_matches) == 1:
        return identity_matches[0], "normalized_name"
    if len(identity_matches) > 1:
        scoped = [team_id for team_id in identity_matches if team_id in in_competition]
        if len(scoped) == 1:
            return scoped[0], "competition_scoped_normalized_name"
    if not create:
        return "", "unresolved_team"
    provider_team_id = clean(source_team_id) or key
    team_id = stable_id(f"{source_id}:team", provider_team_id)
    if team_id in teams:
        return team_id, "provider_id"
    teams[team_id] = {
        "team_id": team_id,
        "name": clean(source_name),
        "country": "",
        "gender": "",
        "age_group": "",
        **provenance(
            source_id,
            source_url=source_url,
            retrieved_at_utc=retrieved_at_utc,
            parser_version=PARSER_VERSION,
            source_record_id=provider_team_id,
        ),
    }
    by_name.setdefault(key, []).append(team_id)
    if identity:
        by_identity.setdefault(identity, []).append(team_id)
    return team_id, "created_team"


def _match_fixture(
    observation: Mapping[str, Any],
    fixtures: list[dict[str, str]],
) -> tuple[dict[str, str] | None, str]:
    competition_id = clean(observation.get("competition_id"))
    season_id = clean(observation.get("season_id"))
    date = kickoff_date(observation.get("kickoff_date"))
    home_key = name_key(observation.get("home_team"))
    away_key = name_key(observation.get("away_team"))
    home_identity = identity_key(observation.get("home_team"))
    away_identity = identity_key(observation.get("away_team"))
    same_teams = [
        fixture for fixture in fixtures
        if clean(fixture.get("competition_id")) == competition_id
        and clean(fixture.get("season_id")) == season_id
        and (
            (
                fixture.get("_home_key") == home_key
                and fixture.get("_away_key") == away_key
            )
            or (
                home_identity
                and away_identity
                and fixture.get("_home_identity") == home_identity
                and fixture.get("_away_identity") == away_identity
            )
        )
    ]
    exact = [fixture for fixture in same_teams if clean(fixture.get("kickoff_date")) == date]
    if len(exact) == 1:
        return exact[0], "exact_date_and_teams"
    if len(exact) > 1:
        return None, "ambiguous_canonical_fixture"
    nearby = [
        fixture for fixture in same_teams
        if _within_days(clean(fixture.get("kickoff_date")), date)
    ]
    if len(nearby) == 1:
        return nearby[0], "nearby_date_and_teams"
    if len(nearby) > 1:
        return None, "ambiguous_canonical_fixture"
    return None, "no_canonical_fixture"


def _ensure_competition(
    competitions: dict[str, dict[str, str]],
    observation: Mapping[str, Any],
    source_id: str,
    source_url: str,
    retrieved_at_utc: str,
) -> bool:
    competition_id = clean(observation.get("competition_id"))
    if not competition_id or competition_id in competitions:
        return False
    competitions[competition_id] = {
        "competition_id": competition_id,
        "name": clean(observation.get("competition_name")) or competition_id,
        "country": clean(observation.get("country")),
        "competition_type": clean(observation.get("competition_type")) or "domestic_league",
        "gender": clean(observation.get("gender")),
        "age_group": clean(observation.get("age_group")),
        "is_active": "",
        **provenance(
            source_id,
            source_url=source_url,
            retrieved_at_utc=retrieved_at_utc,
            parser_version=PARSER_VERSION,
            source_record_id=competition_id,
        ),
    }
    return True


def _ensure_season(
    seasons: dict[str, dict[str, str]],
    observation: Mapping[str, Any],
    source_id: str,
    source_url: str,
    retrieved_at_utc: str,
) -> bool:
    season_id = clean(observation.get("season_id"))
    if not season_id or season_id in seasons:
        return False
    seasons[season_id] = {
        "season_id": season_id,
        "competition_id": clean(observation.get("competition_id")),
        "season_name": clean(observation.get("season_name")) or season_id.rsplit(":", 1)[-1],
        "start_date": clean(observation.get("season_start_date")),
        "end_date": clean(observation.get("season_end_date")),
        "is_current": "",
        **provenance(
            source_id,
            source_url=source_url,
            retrieved_at_utc=retrieved_at_utc,
            parser_version=PARSER_VERSION,
            source_record_id=season_id,
        ),
    }
    return True


def _fixture_row(
    *,
    fixture_id: str,
    observation: Mapping[str, Any],
    home_team_id: str,
    away_team_id: str,
    source_id: str,
) -> dict[str, str]:
    row = {
        "fixture_id": fixture_id,
        "competition_id": clean(observation.get("competition_id")),
        "season_id": clean(observation.get("season_id")),
        "home_team_id": home_team_id,
        "away_team_id": away_team_id,
        "kickoff_date": kickoff_date(observation.get("kickoff_date")),
        "kickoff_time_local": clean(observation.get("kickoff_time_local")),
        "kickoff_timezone": clean(observation.get("kickoff_timezone")),
        "status": clean(observation.get("status")) or "unknown",
        "venue": clean(observation.get("venue")),
        "round": clean(observation.get("round")),
        **provenance(
            source_id,
            source_url=clean(observation.get("source_url")),
            retrieved_at_utc=clean(observation.get("retrieved_at_utc")),
            parser_version=PARSER_VERSION,
            source_record_id=clean(observation.get("source_record_id")),
        ),
    }
    row["record_hash"] = record_hash(row, FIXTURE_FIELDS + (
        "source_id", "source_url", "retrieved_at_utc", "parser_version", "source_record_id",
    ))
    return row


def _result_row(
    fixture_id: str,
    observation: Mapping[str, Any],
    source_id: str,
) -> dict[str, str] | None:
    home = score(observation.get("home_score"))
    away = score(observation.get("away_score"))
    if home is None or away is None:
        return None
    row = {
        "fixture_id": fixture_id,
        "home_score": str(home),
        "away_score": str(away),
        "half_time_home_score": clean(observation.get("half_time_home_score")),
        "half_time_away_score": clean(observation.get("half_time_away_score")),
        "result_status": "final",
        **provenance(
            source_id,
            source_url=clean(observation.get("source_url")),
            retrieved_at_utc=clean(observation.get("retrieved_at_utc")),
            parser_version=PARSER_VERSION,
            source_record_id=clean(observation.get("source_record_id")),
        ),
    }
    row["record_hash"] = record_hash(row, RESULT_FIELDS + (
        "source_id", "source_url", "retrieved_at_utc", "parser_version", "source_record_id",
    ))
    return row


def _standing_row(
    standing: Mapping[str, Any],
    team_id: str,
    source_id: str,
) -> dict[str, str]:
    row = {
        "competition_id": clean(standing.get("competition_id")),
        "season_id": clean(standing.get("season_id")),
        "team_id": team_id,
        "position": clean(standing.get("position")),
        "played": clean(standing.get("played")),
        "won": clean(standing.get("won")),
        "drawn": clean(standing.get("drawn")),
        "lost": clean(standing.get("lost")),
        "goals_for": clean(standing.get("goals_for")),
        "goals_against": clean(standing.get("goals_against")),
        "goal_difference": clean(standing.get("goal_difference")),
        "points": clean(standing.get("points")),
        "ranking_method": clean(standing.get("ranking_method")) or "provider_table",
        "is_official": "false",
        **provenance(
            source_id,
            source_url=clean(standing.get("source_url")),
            retrieved_at_utc=clean(standing.get("retrieved_at_utc")),
            parser_version=PARSER_VERSION,
            source_record_id=clean(standing.get("source_record_id")),
        ),
    }
    row["record_hash"] = record_hash(row, STANDING_FIELDS + (
        "source_id", "source_url", "retrieved_at_utc", "parser_version", "source_record_id",
    ))
    return row


def _same_values(left: Mapping[str, str], right: Mapping[str, str], fields: tuple[str, ...]) -> bool:
    return all(clean(left.get(field)) == clean(right.get(field)) for field in fields)


def ingest_provider_export(
    store: CsvStore,
    export_path: str | Path,
    *,
    dry_run: bool = False,
) -> dict[str, Any]:
    path = Path(export_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    source_id = clean(payload.get("source_id"))
    if not source_id:
        raise ValueError(f"{path} has no source_id")
    export = ensure_export(payload, source_id)
    source_control.require_source_operation(source_id, "canonical_ingestion")

    competitions = {clean(row.get("competition_id")): dict(row) for row in store.read("competitions")}
    seasons = {clean(row.get("season_id")): dict(row) for row in store.read("seasons")}
    teams = {clean(row.get("team_id")): dict(row) for row in store.read("teams")}
    fixtures = [dict(row) for row in store.read("fixtures")]
    fixtures_by_id = {clean(fixture.get("fixture_id")): fixture for fixture in fixtures}
    results = {clean(row.get("fixture_id")): dict(row) for row in store.read("results")}
    standings = {
        (clean(row.get("competition_id")), clean(row.get("season_id")), clean(row.get("team_id"))): dict(row)
        for row in store.read("standings")
    }
    statistics = {
        (clean(row.get("fixture_id")), clean(row.get("team_id")), clean(row.get("statistic"))): dict(row)
        for row in store.read("match_statistics")
    }
    by_name, by_identity = _team_lookup(teams)
    aliases = _load_aliases(store, source_id)
    for fixture in fixtures:
        home_name = teams.get(clean(fixture.get("home_team_id")), {}).get("name")
        away_name = teams.get(clean(fixture.get("away_team_id")), {}).get("name")
        fixture["_home_key"] = name_key(home_name)
        fixture["_away_key"] = name_key(away_name)
        fixture["_home_identity"] = identity_key(home_name)
        fixture["_away_identity"] = identity_key(away_name)

    competition_teams: dict[str, set[str]] = {}
    for fixture in fixtures:
        competition_id = clean(fixture.get("competition_id"))
        for key in ("home_team_id", "away_team_id"):
            team_id = clean(fixture.get(key))
            if competition_id and team_id:
                competition_teams.setdefault(competition_id, set()).add(team_id)

    create_missing = bool(export.get("create_missing_fixtures"))
    observations = export["observations"]
    matched = 0
    created_fixtures = 0
    results_written = 0
    standings_written = 0
    statistics_written = 0
    teams_created = 0
    competitions_created = 0
    seasons_created = 0
    already_present = 0
    fixture_id_by_source: dict[str, str] = {}
    unmatched: list[dict[str, str]] = []
    ambiguous: list[dict[str, str]] = []
    conflicts: list[dict[str, str]] = []
    identity_matches: list[dict[str, str]] = []
    created_fixtures_detail: list[dict[str, str]] = []
    updated_fixtures: set[str] = set()

    for observation in observations:
        competition_id = clean(observation.get("competition_id"))
        season_id = clean(observation.get("season_id"))
        if create_missing:
            competitions_created += int(_ensure_competition(
                competitions, observation, source_id,
                clean(observation.get("source_url")), clean(observation.get("retrieved_at_utc")),
            ))
            seasons_created += int(_ensure_season(
                seasons, observation, source_id,
                clean(observation.get("source_url")), clean(observation.get("retrieved_at_utc")),
            ))

        home_id, home_rule = _resolve_team(
            source_id=source_id,
            source_team_id=observation.get("home_team_id"),
            source_name=observation.get("home_team"),
            competition_id=competition_id,
            teams=teams,
            by_name=by_name,
            by_identity=by_identity,
            aliases=aliases,
            create=create_missing,
            source_url=clean(observation.get("source_url")),
            retrieved_at_utc=clean(observation.get("retrieved_at_utc")),
            competition_teams=competition_teams,
        )
        teams_created += int(home_rule == "created_team")
        away_id, away_rule = _resolve_team(
            source_id=source_id,
            source_team_id=observation.get("away_team_id"),
            source_name=observation.get("away_team"),
            competition_id=competition_id,
            teams=teams,
            by_name=by_name,
            by_identity=by_identity,
            aliases=aliases,
            create=create_missing,
            source_url=clean(observation.get("source_url")),
            retrieved_at_utc=clean(observation.get("retrieved_at_utc")),
            competition_teams=competition_teams,
        )
        teams_created += int(away_rule == "created_team")
        if not home_id or not away_id:
            unmatched.append({
                "source_record_id": clean(observation.get("source_record_id")),
                "reason": "unresolved_team_identity",
                "home_team": clean(observation.get("home_team")),
                "away_team": clean(observation.get("away_team")),
            })
            continue

        fixture, match_reason = _match_fixture(observation, fixtures)
        if fixture is None and match_reason == "no_canonical_fixture" and create_missing:
            fixture_id = stable_id(f"{source_id}:fixture", clean(observation.get("source_record_id")))
            fixture = fixtures_by_id.get(fixture_id)
            if fixture is not None:
                match_reason = "existing_provider_fixture_id"
            else:
                fixture = _fixture_row(
                    fixture_id=fixture_id,
                    observation=observation,
                    home_team_id=home_id,
                    away_team_id=away_id,
                    source_id=source_id,
                )
                fixture["_home_key"] = name_key(observation.get("home_team"))
                fixture["_away_key"] = name_key(observation.get("away_team"))
                fixture["_home_identity"] = identity_key(observation.get("home_team"))
                fixture["_away_identity"] = identity_key(observation.get("away_team"))
                fixtures.append(fixture)
                fixtures_by_id[fixture_id] = fixture
                created_fixtures += 1
                created_fixtures_detail.append({
                    "fixture_id": fixture_id,
                    "source_record_id": clean(observation.get("source_record_id")),
                    "kickoff_date": kickoff_date(observation.get("kickoff_date")),
                    "home_team": clean(observation.get("home_team")),
                    "away_team": clean(observation.get("away_team")),
                })
                match_reason = "created_fixture"
        if fixture is None:
            target = ambiguous if "ambiguous" in match_reason else unmatched
            target.append({
                "source_record_id": clean(observation.get("source_record_id")),
                "reason": match_reason,
                "competition_id": competition_id,
                "season_id": season_id,
                "kickoff_date": kickoff_date(observation.get("kickoff_date")),
                "home_team": clean(observation.get("home_team")),
                "away_team": clean(observation.get("away_team")),
            })
            continue
        matched += 1
        fixture_id = clean(fixture.get("fixture_id"))
        fixture_id_by_source[clean(observation.get("source_record_id"))] = fixture_id
        identity_matches.append({
            "fixture_id": fixture_id,
            "source_record_id": clean(observation.get("source_record_id")),
            "fixture_rule": match_reason,
            "home_rule": home_rule,
            "away_rule": away_rule,
        })
        before_values = {
            field: clean(fixture.get(field))
            for field in ("venue", "round", "kickoff_time_local", "kickoff_timezone", "status")
        }
        for field in ("venue", "round", "kickoff_time_local", "kickoff_timezone"):
            if not clean(fixture.get(field)) and clean(observation.get(field)):
                fixture[field] = clean(observation.get(field))
        observed_status = clean(observation.get("status"))
        if observed_status and clean(fixture.get("status")) in {"", "unknown"}:
            fixture["status"] = observed_status
        elif observed_status and observed_status != clean(fixture.get("status")):
            conflicts.append({
                "fixture_id": fixture_id,
                "field": "status",
                "canonical_value": clean(fixture.get("status")),
                "provider_value": observed_status,
                "reason": "fixture_status_conflict",
            })
        if any(clean(fixture.get(field)) != before_values[field] for field in before_values):
            updated_fixtures.add(fixture_id)

        result = _result_row(fixture_id, observation, source_id)
        if result is not None:
            previous = results.get(fixture_id)
            if previous is None:
                results[fixture_id] = result
                results_written += 1
            elif _same_values(previous, result, ("home_score", "away_score")):
                already_present += 1
            else:
                conflicts.append({
                    "fixture_id": fixture_id,
                    "field": "score",
                    "canonical_value": f"{previous.get('home_score')}-{previous.get('away_score')}",
                    "provider_value": f"{result.get('home_score')}-{result.get('away_score')}",
                    "reason": "result_conflict",
                })

    for standing in export.get("standings") or []:
        competition_id = clean(standing.get("competition_id"))
        season_id = clean(standing.get("season_id"))
        team_id, team_rule = _resolve_team(
            source_id=source_id,
            source_team_id=standing.get("team_id"),
            source_name=standing.get("team_name"),
            competition_id=competition_id,
            teams=teams,
            by_name=by_name,
            by_identity=by_identity,
            aliases=aliases,
            create=False,
            source_url=clean(standing.get("source_url")),
            retrieved_at_utc=clean(standing.get("retrieved_at_utc")),
            competition_teams=competition_teams,
        )
        if not team_id:
            unmatched.append({
                "source_record_id": clean(standing.get("source_record_id")),
                "reason": "unresolved_standing_team",
                "team_name": clean(standing.get("team_name")),
            })
            continue
        key = (competition_id, season_id, team_id)
        row = _standing_row(standing, team_id, source_id)
        previous = standings.get(key)
        if previous is None:
            standings[key] = row
            standings_written += 1
        elif _same_values(previous, row, ("position", "played", "won", "drawn", "lost", "goals_for", "goals_against", "goal_difference", "points")):
            already_present += 1
        else:
            conflicts.append({
                "competition_id": competition_id,
                "season_id": season_id,
                "team_id": team_id,
                "reason": "standing_conflict",
                "canonical_position": clean(previous.get("position")),
                "provider_position": clean(row.get("position")),
            })

    for statistic in export.get("statistics") or []:
        fixture_id = fixture_id_by_source.get(clean(statistic.get("source_record_id")))
        if not fixture_id:
            unmatched.append({
                "source_record_id": clean(statistic.get("source_record_id")),
                "reason": "unresolved_statistic_fixture",
                "statistic": clean(statistic.get("statistic")),
            })
            continue
        team_id, _ = _resolve_team(
            source_id=source_id,
            source_team_id=statistic.get("team_id"),
            source_name=statistic.get("team_name"),
            competition_id=clean(statistic.get("competition_id")),
            teams=teams,
            by_name=by_name,
            by_identity=by_identity,
            aliases=aliases,
            create=False,
            source_url=clean(statistic.get("source_url")),
            retrieved_at_utc=clean(statistic.get("retrieved_at_utc")),
            competition_teams=competition_teams,
        )
        if not team_id:
            unmatched.append({
                "source_record_id": clean(statistic.get("source_record_id")),
                "reason": "unresolved_statistic_team",
                "team_name": clean(statistic.get("team_name")),
            })
            continue
        metric = clean(statistic.get("statistic"))
        value = clean(statistic.get("value"))
        if not metric or not value:
            continue
        key = (fixture_id, team_id, metric)
        row = {
            "fixture_id": fixture_id,
            "team_id": team_id,
            "statistic": metric,
            "value": value,
            "unit": clean(statistic.get("unit")),
            **provenance(
                source_id,
                source_url=clean(statistic.get("source_url")),
                retrieved_at_utc=clean(statistic.get("retrieved_at_utc")),
                parser_version=PARSER_VERSION,
                source_record_id=clean(statistic.get("source_record_id")),
            ),
        }
        row["record_hash"] = record_hash(row, (
            "fixture_id", "team_id", "statistic", "value", "unit",
            "source_id", "source_url", "retrieved_at_utc", "parser_version", "source_record_id",
        ))
        previous = statistics.get(key)
        if previous is None:
            statistics[key] = row
            statistics_written += 1
        elif clean(previous.get("value")) == value:
            already_present += 1
        else:
            conflicts.append({
                "fixture_id": fixture_id,
                "team_id": team_id,
                "statistic": metric,
                "canonical_value": clean(previous.get("value")),
                "provider_value": value,
                "reason": "statistic_conflict",
            })

    updates: dict[str, list[Mapping[str, object]]] = {}
    if competitions_created:
        updates["competitions"] = list(competitions.values())
    if seasons_created:
        updates["seasons"] = list(seasons.values())
    if teams_created:
        updates["teams"] = list(teams.values())
    if created_fixtures or updated_fixtures:
        updates["fixtures"] = fixtures
    if results_written:
        updates["results"] = list(results.values())
    if standings_written:
        updates["standings"] = list(standings.values())
    if statistics_written:
        updates["match_statistics"] = list(statistics.values())
    if updates and not dry_run:
        store.write_many_atomic(updates)

    report = {
        "schema_version": 1,
        "report_type": "provider_fixture_ingestion",
        "source_id": source_id,
        "generated_at_utc": _now(),
        "artifact": str(path),
        "dry_run": dry_run,
        "export_version": export["export_version"],
        "observation_count": len(observations),
        "matched_observation_count": matched,
        "created_fixture_count": created_fixtures,
        "updated_fixture_count": len(updated_fixtures),
        "created_fixtures": created_fixtures_detail,
        "created_team_count": teams_created,
        "created_competition_count": competitions_created,
        "created_season_count": seasons_created,
        "results_written": results_written,
        "standings_written": standings_written,
        "statistics_written": statistics_written,
        "already_present": already_present,
        "unmatched_count": len(unmatched),
        "ambiguous_count": len(ambiguous),
        "conflict_count": len(conflicts),
        "rows_written": (
            results_written + standings_written + statistics_written
            + created_fixtures + teams_created
        ),
        "unmatched": unmatched,
        "ambiguous": ambiguous,
        "conflicts": conflicts,
        "identity_matches": identity_matches,
        "canonical_writes": sorted(updates),
        "prediction_use": False,
        "training_use": False,
    }
    return report


def render_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        f"# {report['source_id']} canonical fixture ingestion",
        "",
        f"- Generated UTC: {report['generated_at_utc']}",
        f"- Observations: {report['observation_count']}",
        f"- Matched observations: {report['matched_observation_count']}",
        f"- Created fixtures: {report['created_fixture_count']}",
        f"- Created teams: {report['created_team_count']}",
        f"- Results written: {report['results_written']}",
        f"- Standings written: {report['standings_written']}",
        f"- Statistics written: {report['statistics_written']}",
        f"- Already present: {report['already_present']}",
        f"- Unmatched: {report['unmatched_count']}",
        f"- Ambiguous: {report['ambiguous_count']}",
        f"- Conflicts: {report['conflict_count']}",
        "",
        "Existing canonical rows are never overwritten. Conflicts are retained in the report.",
    ]
    for key in ("unmatched", "ambiguous", "conflicts"):
        rows = report.get(key) or []
        if rows:
            lines.extend(["", f"## {key}", ""])
            lines.extend(f"- {json.dumps(row, sort_keys=True)}" for row in rows[:50])
    return "\n".join(lines) + "\n"


def write_report(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    stamp = clean(report["generated_at_utc"]).replace("-", "").replace(":", "")
    path = output / f"{report['source_id']}_fixture_ingestion_{stamp}.json"
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    path.with_suffix(".md").write_text(render_markdown(report), encoding="utf-8")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", required=True)
    parser.add_argument("--data-dir", default="data/processed")
    parser.add_argument("--output", default="data/processed")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    report = ingest_provider_export(CsvStore(args.data_dir), args.artifact, dry_run=args.dry_run)
    path = write_report(report, args.output)
    print(json.dumps({
        "status": "DRY_RUN" if args.dry_run else "INGESTED",
        "report": str(path),
        "rows_written": report["rows_written"],
        "unmatched": report["unmatched_count"],
        "ambiguous": report["ambiguous_count"],
        "conflicts": report["conflict_count"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
