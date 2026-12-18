"""Fail-closed ingestion of Highlightly quarantine records.

Fixture/result records enter the shared observation ledger through the normal
contract. Statistics, standings and lineups are promoted only when an exact
canonical fixture or team match exists. Ambiguous or conflicting records stay
in quarantine and are reported; they are never guessed or overwritten.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import tempfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from . import source_control
from .csv_store import CsvStore
from .observation_contract import (
    observation_rows,
    validate_observation,
    load_observation_records,
)

SOURCE_ID = "highlightly"
REPORT_VERSION = "provider-ingestion-v1"
PARSER_VERSION = "highlightly-canonical-v1"
AVAILABILITY_FIELDS = (
    "fixture_id",
    "team_id",
    "player_id",
    "player_name",
    "availability",
    "starting_xi",
    "goalkeeper",
    "source_id",
    "source_record_id",
    "source_url",
    "retrieved_at_utc",
    "record_hash",
    "parser_version",
)


def _clean(value: Any) -> str:
    return str(value or "").strip()


def _name_key(value: Any) -> str:
    import re
    import unicodedata

    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    tokens = re.sub(r"[^a-z0-9]+", " ", text.casefold()).split()
    if not tokens:
        return ""
    prefixes = {"fc", "afc", "cf", "sc", "ac"}
    suffixes = {"fc", "afc", "cf", "sc", "ac", "club"}
    while len(tokens) > 1 and tokens[0] in prefixes:
        tokens.pop(0)
    while len(tokens) > 1 and tokens[-1] in suffixes:
        tokens.pop()
    return " ".join(tokens)


def _read_json(path: Path) -> Any:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _hash(value: Mapping[str, Any]) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _canonical_context(
    store: CsvStore,
) -> tuple[
    dict[str, dict[str, str]],
    dict[tuple[str, str, str], list[dict[str, str]]],
    dict[tuple[str, str, str, str], list[dict[str, str]]],
]:
    teams = {
        _clean(row.get("team_id")): row
        for row in store.read("teams")
        if _clean(row.get("team_id"))
    }
    index: dict[tuple[str, str, str], list[dict[str, str]]] = defaultdict(list)
    pair_index: dict[tuple[str, str, str, str], list[dict[str, str]]] = defaultdict(list)
    for fixture in store.read("fixtures"):
        home = teams.get(_clean(fixture.get("home_team_id")), {})
        away = teams.get(_clean(fixture.get("away_team_id")), {})
        date_value = _clean(fixture.get("kickoff_date"))[:10]
        home_name = _clean(home.get("name"))
        away_name = _clean(away.get("name"))
        if not (home_name and away_name):
            continue
        home_key = _name_key(home_name)
        away_key = _name_key(away_name)
        if date_value:
            index[(date_value, home_key, away_key)].append(fixture)
        pair_index[(
            _clean(fixture.get("competition_id")),
            _clean(fixture.get("season_id")),
            home_key,
            away_key,
        )].append(fixture)
    return teams, index, pair_index


def _load_target_coverage_ids() -> dict[str, list[str]]:
    import tomllib

    path = Path(__file__).resolve().parents[2] / "config" / "target_competitions.toml"
    if not path.is_file():
        return {}
    payload = tomllib.loads(path.read_text(encoding="utf-8"))
    return {
        _clean(item.get("competition_id")): [
            _clean(value) for value in item.get("coverage_ids", []) if _clean(value)
        ]
        for item in payload.get("competitions", [])
        if _clean(item.get("competition_id"))
    }


def _canonical_identity_resolver(store: CsvStore):
    canonical_competitions = {
        _clean(row.get("competition_id"))
        for dataset in ("competitions", "fixtures", "standings")
        for row in store.read(dataset)
        if _clean(row.get("competition_id"))
    }
    canonical_seasons = {
        _clean(row.get("season_id")): _clean(row.get("competition_id"))
        for dataset in ("seasons", "fixtures")
        for row in store.read(dataset)
        if _clean(row.get("season_id"))
    }
    coverage = _load_target_coverage_ids()

    def competition_id(value: str) -> str:
        value = _clean(value)
        if value in canonical_competitions:
            return value
        for candidate in coverage.get(value, []):
            if candidate in canonical_competitions:
                return candidate
        return value

    def season_id(value: str, competition: str) -> str:
        value = _clean(value)
        if value in canonical_seasons:
            return value
        for candidate, candidate_competition in canonical_seasons.items():
            if candidate_competition == competition and (
                "2026-27" in candidate or "2026/27" in candidate or candidate.endswith(":2026")
            ):
                return candidate
        return value

    return competition_id, season_id


def _fixture_for_record(
    record: Mapping[str, Any],
    index: Mapping[tuple[str, str, str], list[dict[str, str]]],
    pair_index: Mapping[tuple[str, str, str, str], list[dict[str, str]]] | None = None,
) -> tuple[dict[str, str] | None, str]:
    kickoff = _clean(record.get("kickoff_utc"))
    home = record.get("home_team") if isinstance(record.get("home_team"), dict) else {}
    away = record.get("away_team") if isinstance(record.get("away_team"), dict) else {}
    date_value = kickoff[:10]
    home_name = _clean(home.get("name"))
    away_name = _clean(away.get("name"))
    if not (date_value and home_name and away_name):
        return None, "missing_fixture_identity"
    home_key = _name_key(home_name)
    away_key = _name_key(away_name)
    candidates = index.get((date_value, home_key, away_key), [])
    if len(candidates) == 1:
        return candidates[0], "matched"
    if len(candidates) > 1:
        return None, "ambiguous_fixture"
    if pair_index:
        pair = pair_index.get((
            _clean(record.get("competition_id")),
            _clean(record.get("season_id")),
            home_key,
            away_key,
        ), [])
        if len(pair) == 1:
            return pair[0], "matched_team_pair_kickoff_conflict"
        if len(pair) > 1:
            return None, "ambiguous_team_pair"
    return None, "no_exact_fixture_match"


def _existing_statistics(store: CsvStore) -> dict[tuple[str, str, str], dict[str, str]]:
    return {
        (
            _clean(row.get("fixture_id")),
            _clean(row.get("team_id")),
            _clean(row.get("statistic")),
        ): row
        for row in store.read("match_statistics")
    }


def _statistic_rows(
    record: Mapping[str, Any],
    fixture: Mapping[str, str],
    existing: Mapping[tuple[str, str, str], Mapping[str, str]],
    *,
    source_id: str,
    parser_version: str,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    rows: list[dict[str, str]] = []
    conflicts: list[dict[str, str]] = []
    fixture_id = _clean(fixture.get("fixture_id"))
    home_id = _clean(fixture.get("home_team_id"))
    away_id = _clean(fixture.get("away_team_id"))
    provider_teams = {
        _clean(team.get("team_id")): team
        for team in (record.get("teams") or [])
        if isinstance(team, dict)
    }
    for side, team_id, provider_id in (
        ("home", home_id, _clean((record.get("home_team") or {}).get("id"))),
        ("away", away_id, _clean((record.get("away_team") or {}).get("id"))),
    ):
        team = record.get(side)
        if not isinstance(team, dict):
            team = provider_teams.get(provider_id)
        if not isinstance(team, dict) or not team_id:
            continue
        for name, metric in (team.get("metrics") or {}).items():
            if not isinstance(metric, dict):
                continue
            value = _clean(metric.get("value"))
            if not value:
                continue
            key = (fixture_id, team_id, name)
            previous = existing.get(key)
            if previous is not None and _clean(previous.get("value")) != value:
                conflicts.append({
                    "fixture_id": fixture_id,
                    "team_id": team_id,
                    "statistic": name,
                    "existing_value": _clean(previous.get("value")),
                    "highlightly_value": value,
                    "reason": "canonical_statistic_conflict",
                })
                continue
            if previous is not None:
                continue
            row = {
                "fixture_id": fixture_id,
                "team_id": team_id,
                "statistic": name,
                "value": value,
                "unit": _clean(metric.get("unit")),
                "source_id": source_id,
                "source_url": _clean(record.get("source_url")),
                "retrieved_at_utc": _clean(record.get("retrieved_at_utc")),
                "parser_version": parser_version,
                "source_record_id": f"{_clean(record.get('provider_event_id'))}:{side}:{name}",
            }
            row["record_hash"] = _hash(row)
            rows.append(row)
    return rows, conflicts


def _standings_rows(
    record: Mapping[str, Any],
    teams: Mapping[str, dict[str, str]],
    existing: Mapping[tuple[str, str, str], Mapping[str, str]],
    *,
    source_id: str,
    parser_version: str,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    competition_id = _clean(record.get("competition_id"))
    season_id = _clean(record.get("season_id"))
    rows: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    if not competition_id or not season_id:
        return rows, [{"reason": "missing_competition_or_season"}]
    by_name = {
        _name_key(row.get("name")): team_id
        for team_id, row in teams.items()
        if _clean(row.get("name"))
    }
    for item in record.get("rows") or []:
        if not isinstance(item, dict):
            continue
        team_id = by_name.get(_name_key(item.get("team_name")))
        if not team_id:
            skipped.append({
                "reason": "unmatched_canonical_team",
                "team_name": _clean(item.get("team_name")),
            })
            continue
        key = (competition_id, season_id, team_id)
        previous = existing.get(key)
        if previous is not None:
            same = all(
                _clean(previous.get(field)) == _clean(item.get(field))
                for field in ("position", "points", "played", "won", "drawn", "lost", "goals_for", "goals_against")
            )
            if not same:
                skipped.append({
                    "reason": "canonical_standings_conflict",
                    "team_id": team_id,
                })
            continue
        row = {
            "competition_id": competition_id,
            "season_id": season_id,
            "team_id": team_id,
            "position": _clean(item.get("position")),
            "played": _clean(item.get("played")),
            "won": _clean(item.get("won")),
            "drawn": _clean(item.get("drawn")),
            "lost": _clean(item.get("lost")),
            "goals_for": _clean(item.get("goals_for")),
            "goals_against": _clean(item.get("goals_against")),
            "goal_difference": _clean(item.get("goal_difference")),
            "points": _clean(item.get("points")),
            "ranking_method": "provider_table",
            "is_official": "false",
            "source_id": source_id,
            "source_url": _clean(record.get("source_url")),
            "retrieved_at_utc": _clean(record.get("retrieved_at_utc")),
            "parser_version": parser_version,
            "source_record_id": f"{_clean(record.get('league_id'))}:{_clean(item.get('team_id'))}",
        }
        row["record_hash"] = _hash(row)
        rows.append(row)
    if skipped:
        rows = []
    return rows, skipped


def _availability_rows(
    record: Mapping[str, Any],
    fixture: Mapping[str, str],
    existing: Mapping[tuple[str, str, str], Mapping[str, str]],
    *,
    source_id: str,
    parser_version: str,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    rows: list[dict[str, str]] = []
    conflicts: list[dict[str, str]] = []
    fixture_id = _clean(fixture.get("fixture_id"))
    for side, team_id_field in (("home", "home_team_id"), ("away", "away_team_id")):
        team_id = _clean(fixture.get(team_id_field))
        lineup = record.get(f"{side}_lineup")
        if not team_id or not isinstance(lineup, dict):
            continue
        players = [
            *((player, "true") for player in lineup.get("starters") or []),
            *((player, "false") for player in lineup.get("substitutes") or []),
        ]
        for player, starting in players:
            if not isinstance(player, dict):
                continue
            player_id = _clean(player.get("player_id"))
            if not player_id:
                continue
            key = (fixture_id, team_id, player_id)
            previous = existing.get(key)
            if previous is not None:
                if _clean(previous.get("starting_xi")) != starting:
                    conflicts.append({
                        "fixture_id": fixture_id,
                        "team_id": team_id,
                        "player_id": player_id,
                        "reason": "lineup_role_conflict",
                    })
                continue
            row = {
                "fixture_id": fixture_id,
                "team_id": team_id,
                "player_id": player_id,
                "player_name": _clean(player.get("player_name")),
                "availability": "available",
                "starting_xi": starting,
                "goalkeeper": "true" if _clean(player.get("position")).casefold() == "goalkeeper" else "false",
                "source_id": source_id,
                "source_record_id": f"{_clean(record.get('provider_event_id'))}:{side}:{player_id}",
                "source_url": _clean(record.get("source_url")),
                "retrieved_at_utc": _clean(record.get("retrieved_at_utc")),
                "parser_version": parser_version,
            }
            row["record_hash"] = _hash(row)
            rows.append(row)
    return rows, conflicts


def _read_availability(path: Path) -> dict[tuple[str, str, str], dict[str, str]]:
    if not path.is_file():
        return {}
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return {
            (
                _clean(row.get("fixture_id")),
                _clean(row.get("team_id")),
                _clean(row.get("player_id")),
            ): row
            for row in csv.DictReader(handle)
        }


def _write_availability(path: Path, rows: Iterable[Mapping[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=AVAILABILITY_FIELDS)
            writer.writeheader()
            for row in rows:
                writer.writerow({field: _clean(row.get(field)) for field in AVAILABILITY_FIELDS})
        os.replace(temporary, path)
    except Exception:
        Path(temporary).unlink(missing_ok=True)
        raise


def ingest_highlightly(
    store: CsvStore,
    artifact_dir: str | Path,
    *,
    output_dir: str | Path = "data/processed",
    dry_run: bool = False,
    control_path: str | Path | None = None,
    source_id: str = SOURCE_ID,
    parser_version: str | None = None,
) -> dict[str, Any]:
    if parser_version is None:
        parser_version = (
            PARSER_VERSION if source_id == SOURCE_ID else f"{source_id}-canonical-v1"
        )
    source_control.require_source_operation(
        source_id, "canonical_ingestion", path=control_path
    )
    artifact = Path(artifact_dir)
    output = Path(output_dir)
    canonical_competition_id, canonical_season_id = _canonical_identity_resolver(store)
    teams, fixture_index, fixture_pair_index = _canonical_context(store)
    existing_statistics = _existing_statistics(store)
    existing_standings = {
        (
            _clean(row.get("competition_id")),
            _clean(row.get("season_id")),
            _clean(row.get("team_id")),
        ): row
        for row in store.read("standings")
    }
    availability_path = output / "availability.csv"
    existing_availability = _read_availability(availability_path)

    observations, failures = load_observation_records(
        [artifact / "fixtures.json"], source_hint=source_id
    )
    valid_observations = []
    for observation in observations:
        competition = canonical_competition_id(observation.get("competition_id"))
        observation["competition_id"] = competition
        observation["season_id"] = canonical_season_id(observation.get("season_id"), competition)
        reasons = validate_observation(observation)
        if reasons:
            failures.append({
                "source_record_id": _clean(observation.get("source_record_id")),
                "reason": ";".join(reasons),
            })
        else:
            valid_observations.append(observation)
    observation_ledger_rows = {
        row["observation_id"]: row
        for observation in valid_observations
        for row in observation_rows(observation)
    }

    statistics_records = _read_json(artifact / "statistics.json") or []
    statistics_rows: list[dict[str, str]] = []
    statistics_conflicts: list[dict[str, str]] = []
    statistics_unmatched: list[dict[str, str]] = []
    statistics_kickoff_conflicts: list[dict[str, str]] = []
    for record in statistics_records if isinstance(statistics_records, list) else []:
        competition = canonical_competition_id(record.get("competition_id"))
        record = {
            **record,
            "competition_id": competition,
            "season_id": canonical_season_id(record.get("season_id"), competition),
        }
        fixture, status = _fixture_for_record(record, fixture_index, fixture_pair_index)
        if fixture is not None and status == "matched_team_pair_kickoff_conflict":
            statistics_kickoff_conflicts.append({
                "provider_event_id": _clean(record.get("provider_event_id")),
                "fixture_id": _clean(fixture.get("fixture_id")),
                "provider_kickoff_utc": _clean(record.get("kickoff_utc")),
                "canonical_kickoff_date": _clean(fixture.get("kickoff_date")),
            })
        if fixture is None:
            statistics_unmatched.append({
                "provider_event_id": _clean(record.get("provider_event_id")),
                "reason": status,
            })
            continue
        rows, conflicts = _statistic_rows(
            record,
            fixture,
            existing_statistics,
            source_id=source_id,
            parser_version=parser_version,
        )
        statistics_rows.extend(rows)
        statistics_conflicts.extend(conflicts)
        for row in rows:
            existing_statistics[(row["fixture_id"], row["team_id"], row["statistic"])] = row

    standings_records = _read_json(artifact / "standings.json") or []
    standings_rows: list[dict[str, str]] = []
    standings_skipped: list[dict[str, str]] = []
    for record in standings_records if isinstance(standings_records, list) else []:
        competition = canonical_competition_id(record.get("competition_id"))
        record = {
            **record,
            "competition_id": competition,
            "season_id": canonical_season_id(record.get("season_id"), competition),
        }
        rows, skipped = _standings_rows(
            record,
            teams,
            existing_standings,
            source_id=source_id,
            parser_version=parser_version,
        )
        standings_rows.extend(rows)
        standings_skipped.extend(skipped)
        for row in rows:
            existing_standings[(row["competition_id"], row["season_id"], row["team_id"])] = row

    lineup_records = _read_json(artifact / "lineups.json") or []
    availability_rows: list[dict[str, str]] = []
    availability_conflicts: list[dict[str, str]] = []
    lineup_unmatched: list[dict[str, str]] = []
    lineup_kickoff_conflicts: list[dict[str, str]] = []
    lineup_quarantine: list[dict[str, Any]] = []
    for record in lineup_records if isinstance(lineup_records, list) else []:
        competition = canonical_competition_id(record.get("competition_id"))
        record = {
            **record,
            "competition_id": competition,
            "season_id": canonical_season_id(record.get("season_id"), competition),
        }
        fixture, status = _fixture_for_record(record, fixture_index, fixture_pair_index)
        if fixture is not None and status == "matched_team_pair_kickoff_conflict":
            lineup_kickoff_conflicts.append({
                "provider_event_id": _clean(record.get("provider_event_id")),
                "fixture_id": _clean(fixture.get("fixture_id")),
                "provider_kickoff_utc": _clean(record.get("kickoff_utc")),
                "canonical_kickoff_date": _clean(fixture.get("kickoff_date")),
            })
        if fixture is None:
            lineup_unmatched.append({
                "provider_event_id": _clean(record.get("provider_event_id")),
                "reason": status,
            })
            lineup_quarantine.append(record)
            continue
        rows, conflicts = _availability_rows(
            record,
            fixture,
            existing_availability,
            source_id=source_id,
            parser_version=parser_version,
        )
        availability_rows.extend(rows)
        availability_conflicts.extend(conflicts)
        for row in rows:
            existing_availability[(row["fixture_id"], row["team_id"], row["player_id"])] = row

    if not dry_run:
        if observation_ledger_rows:
            store.append("source_observations", observation_ledger_rows.values())
        if statistics_rows:
            store.append("match_statistics", statistics_rows)
        if standings_rows:
            store.append("standings", standings_rows)
        if availability_rows:
            _write_availability(
                availability_path,
                [*existing_availability.values()],
            )

    _write_json(output / f"{source_id}_lineups_quarantine.json", lineup_quarantine)
    report = {
        "report_version": REPORT_VERSION,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "source_id": source_id,
        "dry_run": dry_run,
        "fixture_observations_accepted": len(valid_observations),
        "fixture_observation_rows": len(observation_ledger_rows),
        "fixture_observation_failures": failures,
        "statistics_records_seen": len(statistics_records) if isinstance(statistics_records, list) else 0,
        "statistics_rows_written": len(statistics_rows),
        "statistics_unmatched": statistics_unmatched,
        "statistics_kickoff_conflicts": statistics_kickoff_conflicts,
        "statistics_conflicts": statistics_conflicts,
        "standings_records_seen": len(standings_records) if isinstance(standings_records, list) else 0,
        "standings_rows_written": len(standings_rows),
        "standings_skipped": standings_skipped,
        "lineup_records_seen": len(lineup_records) if isinstance(lineup_records, list) else 0,
        "availability_rows_written": len(availability_rows),
        "availability_unmatched": lineup_unmatched,
        "availability_kickoff_conflicts": lineup_kickoff_conflicts,
        "availability_conflicts": availability_conflicts,
        "lineup_quarantine_count": len(lineup_quarantine),
        "canonical_writes": not dry_run and bool(
            observation_ledger_rows or statistics_rows or standings_rows or availability_rows
        ),
        "prediction_use": False,
        "training_use": False,
    }
    _write_json(output / f"{source_id}_ingestion_report.json", report)
    lines = [
        f"# {source_id} canonical ingestion",
        "",
        f"- Fixture observations accepted: {report['fixture_observations_accepted']}",
        f"- Observation rows: {report['fixture_observation_rows']}",
        f"- Statistics rows written: {report['statistics_rows_written']}",
        f"- Statistics unmatched: {len(report['statistics_unmatched'])}",
        f"- Statistics team-pair kickoff conflicts: {len(report['statistics_kickoff_conflicts'])}",
        f"- Statistics conflicts: {len(report['statistics_conflicts'])}",
        f"- Standings rows written: {report['standings_rows_written']}",
        f"- Standings skipped: {len(report['standings_skipped'])}",
        f"- Availability rows written: {report['availability_rows_written']}",
        f"- Availability unmatched: {len(report['availability_unmatched'])}",
        f"- Availability team-pair kickoff conflicts: {len(report['availability_kickoff_conflicts'])}",
        f"- Lineup quarantine records: {report['lineup_quarantine_count']}",
        "",
        "Only exact canonical fixture and team matches were promoted. Ambiguous or conflicting records remain quarantined.",
    ]
    (output / f"{source_id}_ingestion_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", default="quarantine-inputs/highlightly")
    parser.add_argument("--data-dir", default="data/processed")
    parser.add_argument("--output", default="data/processed")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--source-id", default=SOURCE_ID)
    parser.add_argument("--parser-version", default=None)
    args = parser.parse_args()
    report = ingest_highlightly(
        CsvStore(args.data_dir),
        args.artifact,
        output_dir=args.output,
        dry_run=args.dry_run,
        source_id=args.source_id,
        parser_version=args.parser_version,
    )
    print(json.dumps({
        "status": "DRY_RUN" if args.dry_run else "INGESTED",
        "fixture_observations_accepted": report["fixture_observations_accepted"],
        "statistics_rows_written": report["statistics_rows_written"],
        "standings_rows_written": report["standings_rows_written"],
        "availability_rows_written": report["availability_rows_written"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
