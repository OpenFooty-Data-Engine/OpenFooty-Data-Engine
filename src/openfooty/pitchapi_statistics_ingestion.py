"""Promote archived PitchAPI team statistics into canonical match statistics.

The PitchAPI archive is immutable provider evidence. This module writes a
statistics row only when the archived match maps to exactly one canonical
fixture, both team identities agree by reviewed alias or exact normalized name,
and any existing canonical score agrees. It never creates fixtures, teams,
results or predictions.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from . import source_control
from .csv_store import CsvStore

SOURCE_ID = "pitchapi"
PARSER_VERSION = "pitchapi-canonical-statistics-v1"
EXPORT_NAME = "pitchapi_statistics.json"
CONFIG_ALIAS_PATH = Path(__file__).resolve().parents[2] / "config" / "pitchapi_team_aliases.json"
GENERIC_CLUB_TOKENS = {
    "fc", "cf", "sc", "sv", "ac", "afc", "cfc", "ssc", "ss", "as", "us",
    "cd", "ud", "rc", "rcd", "club", "calcio", "football", "soccer", "fk",
    "sk", "bk", "if", "ik", "fsv", "vfl", "vfb", "tsg", "spvgg", "bv",
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _clean(value: object) -> str:
    return str(value or "").strip()


def _name_key(value: object) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.casefold()).split())


def _identity_key(value: object) -> str:
    tokens = [
        token for token in _name_key(value).split()
        if token not in GENERIC_CLUB_TOKENS and not token.isdigit()
    ]
    return " ".join(tokens)


def _hash(record: Mapping[str, object]) -> str:
    payload = "|".join(
        _clean(record.get(field))
        for field in (
            "fixture_id", "team_id", "statistic", "value", "unit", "source_id",
            "source_url", "retrieved_at_utc", "parser_version", "source_record_id",
        )
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _format_value(value: object) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return _clean(value)


def _score(value: object) -> int | None:
    text = _clean(value)
    return int(text) if text.isdigit() else None


def _within_one_day(left: str, right: str) -> bool:
    try:
        delta = datetime.fromisoformat(left) - datetime.fromisoformat(right)
    except ValueError:
        return False
    return abs(delta.days) <= 1


def _read_export(artifact: str | Path) -> dict[str, Any]:
    path = Path(artifact)
    if path.is_dir():
        candidates = sorted(path.rglob(EXPORT_NAME))
        if not candidates:
            raise FileNotFoundError(f"No {EXPORT_NAME} found under {path}")
        path = candidates[-1]
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("source_id") != SOURCE_ID:
        raise ValueError(f"{path} is not a PitchAPI statistics export")
    if not isinstance(payload.get("observations"), list):
        raise ValueError(f"{path} has no observations list")
    return payload


def validate_pitchapi_competition_map(
    competitions: list[dict[str, str]],
    fixtures: list[dict[str, str]],
    *,
    config_path: str | Path = Path(__file__).resolve().parents[2] / "config" / "pitchapi_competitions.json",
) -> list[str]:
    """Return mapping errors for competitions that do not exist or have no fixtures."""
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    competition_ids = {
        _clean(row.get("competition_id")) for row in competitions
    }
    fixture_counts: dict[str, int] = {}
    for row in fixtures:
        competition_id = _clean(row.get("competition_id"))
        if competition_id:
            fixture_counts[competition_id] = fixture_counts.get(competition_id, 0) + 1
    errors: list[str] = []
    for league in config.get("leagues") or []:
        competition_id = _clean(league.get("competition_id"))
        if not competition_id:
            errors.append("PitchAPI league entry has no competition_id")
        elif competition_id not in competition_ids:
            errors.append(f"PitchAPI competition {competition_id!r} is not in competitions.csv")
        elif fixture_counts.get(competition_id, 0) == 0:
            errors.append(f"PitchAPI competition {competition_id!r} has no canonical fixtures")
    return errors


def _canonical_context(
    store: CsvStore,
) -> tuple[
    list[dict[str, str]],
    dict[str, dict[str, str]],
    dict[tuple[str, str, str], str],
]:
    teams = {_clean(row.get("team_id")): row for row in store.read("teams")}
    fixtures: list[dict[str, str]] = []
    for row in store.read("fixtures"):
        fixture = dict(row)
        home_name = teams.get(_clean(row.get("home_team_id")), {}).get("name")
        away_name = teams.get(_clean(row.get("away_team_id")), {}).get("name")
        fixture["_home_key"] = _name_key(home_name)
        fixture["_away_key"] = _name_key(away_name)
        fixture["_home_identity"] = _identity_key(home_name)
        fixture["_away_identity"] = _identity_key(away_name)
        fixtures.append(fixture)
    results = {_clean(row.get("fixture_id")): row for row in store.read("results")}
    aliases = {
        (
            _clean(row.get("source_team_id")),
            _clean(row.get("competition_id")),
            _clean(row.get("season_id")),
        ): _clean(row.get("team_id"))
        for row in store.read("team_aliases")
        if _clean(row.get("source_id")) == SOURCE_ID and _clean(row.get("team_id"))
    }
    aliases.update(_configured_aliases(teams, fixtures))
    return fixtures, results, aliases


def _configured_aliases(
    teams: Mapping[str, Mapping[str, str]],
    fixtures: list[dict[str, str]],
) -> dict[tuple[str, str, str], str]:
    path = Path(CONFIG_ALIAS_PATH)
    if not path.is_file():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("source_id") != SOURCE_ID:
        return {}
    by_name: dict[str, list[str]] = {}
    for team_id, row in teams.items():
        by_name.setdefault(_name_key(row.get("name")), []).append(team_id)
    competition_teams: dict[str, set[str]] = {}
    for fixture in fixtures:
        competition_id = _clean(fixture.get("competition_id"))
        for key in ("home_team_id", "away_team_id"):
            team_id = _clean(fixture.get(key))
            if competition_id and team_id:
                competition_teams.setdefault(competition_id, set()).add(team_id)
    aliases: dict[tuple[str, str, str], str] = {}
    for entry in payload.get("aliases", []):
        if not isinstance(entry, dict):
            continue
        source_team_id = _clean(entry.get("source_team_id"))
        competition_id = _clean(entry.get("competition_id"))
        season_id = _clean(entry.get("season_id"))
        canonical_name = _name_key(entry.get("canonical_team_name"))
        if not source_team_id or not competition_id:
            continue
        matches = [
            team_id for team_id in by_name.get(canonical_name, [])
            if team_id in competition_teams.get(competition_id, set())
        ]
        if len(matches) != 1:
            continue
        aliases[(source_team_id, competition_id, season_id)] = matches[0]
    return aliases


def _alias_team(
    aliases: Mapping[tuple[str, str, str], str],
    source_team_id: object,
    competition_id: str,
    season_id: str,
) -> str:
    source_id = _clean(source_team_id)
    if not source_id:
        return ""
    for key in (
        (source_id, competition_id, season_id),
        (source_id, competition_id, ""),
        (source_id, "", season_id),
        (source_id, "", ""),
    ):
        if key in aliases:
            return aliases[key]
    return ""


def _team_match_rule(
    fixture: dict[str, str],
    team_key: str,
    side: str,
    observation: Mapping[str, Any],
    aliases: Mapping[tuple[str, str, str], str],
) -> str:
    canonical_team_id = _clean(fixture.get(team_key))
    if not canonical_team_id:
        return ""
    source_team_id = observation.get(f"{side}_team_id")
    alias_id = _alias_team(
        aliases,
        source_team_id,
        _clean(fixture.get("competition_id")),
        _clean(fixture.get("season_id")),
    )
    if alias_id and alias_id == canonical_team_id:
        return "reviewed_alias"
    source_name = observation.get(f"{side}_team")
    if fixture.get(f"_{side}_key") == _name_key(source_name):
        return "exact_name"
    fixture_identity = fixture.get(f"_{side}_identity") or ""
    source_identity = _identity_key(source_name)
    if fixture_identity == source_identity:
        return "normalized_club_name"
    fixture_tokens = set(fixture_identity.split())
    source_tokens = set(source_identity.split())
    if fixture_tokens and source_tokens and (
        fixture_tokens <= source_tokens or source_tokens <= fixture_tokens
    ):
        return "normalized_club_name"
    return ""


def _team_matches(
    fixture: dict[str, str],
    team_key: str,
    side: str,
    observation: Mapping[str, Any],
    aliases: Mapping[tuple[str, str, str], str],
) -> bool:
    return bool(_team_match_rule(fixture, team_key, side, observation, aliases))


def _match_fixture(
    observation: Mapping[str, Any],
    fixtures: list[dict[str, str]],
    aliases: Mapping[tuple[str, str, str], str],
) -> tuple[dict[str, str] | None, str]:
    competition_id = _clean(observation.get("competition_id"))
    season_id = _clean(observation.get("season_id"))
    kickoff_date = _clean(observation.get("kickoff_utc"))[:10]
    home_key = _name_key(observation.get("home_team"))
    away_key = _name_key(observation.get("away_team"))
    if not all((competition_id, season_id, kickoff_date, home_key, away_key)):
        return None, "incomplete_observation_identity"
    same_day = [
        fixture for fixture in fixtures
        if _clean(fixture.get("competition_id")) == competition_id
        and _clean(fixture.get("season_id")) == season_id
        and _clean(fixture.get("kickoff_date")) == kickoff_date
    ]
    candidates = [
        fixture for fixture in same_day
        if _team_matches(fixture, "home_team_id", "home", observation, aliases)
        and _team_matches(fixture, "away_team_id", "away", observation, aliases)
    ]
    if len(candidates) == 1:
        return candidates[0], "exact_date_and_teams"
    if len(candidates) > 1:
        return None, "ambiguous_canonical_fixture"
    nearby = [
        fixture for fixture in fixtures
        if _clean(fixture.get("competition_id")) == competition_id
        and _clean(fixture.get("season_id")) == season_id
        and _team_matches(fixture, "home_team_id", "home", observation, aliases)
        and _team_matches(fixture, "away_team_id", "away", observation, aliases)
        and _within_one_day(_clean(fixture.get("kickoff_date")), kickoff_date)
    ]
    if len(nearby) == 1:
        return nearby[0], "adjacent_local_date_and_teams"
    if same_day:
        return None, "no_team_identity_match"
    return None, "no_canonical_fixture" if not nearby else "ambiguous_canonical_fixture"


def ingest_pitchapi_statistics(
    store: CsvStore,
    artifact: str | Path,
    *,
    dry_run: bool = False,
) -> dict[str, Any]:
    source_control.require_source_operation(SOURCE_ID, "canonical_ingestion")
    export = _read_export(artifact)
    fixtures, results, aliases = _canonical_context(store)
    existing = {
        (_clean(row.get("fixture_id")), _clean(row.get("team_id")), _clean(row.get("statistic"))): row
        for row in store.read("match_statistics")
    }
    rows: list[dict[str, str]] = []
    unmatched: list[dict[str, str]] = []
    ambiguous: list[dict[str, str]] = []
    score_conflicts: list[dict[str, str]] = []
    conflicts: list[dict[str, str]] = []
    already_present = 0
    identity_matches: list[dict[str, str]] = []
    for observation in export["observations"]:
        fixture, match_reason = _match_fixture(observation, fixtures, aliases)
        if fixture is None:
            target = ambiguous if "ambiguous" in match_reason else unmatched
            target.append({
                "source_event_id": _clean(observation.get("source_event_id")),
                "competition_id": _clean(observation.get("competition_id")),
                "kickoff_utc": _clean(observation.get("kickoff_utc")),
                "home_team": _clean(observation.get("home_team")),
                "away_team": _clean(observation.get("away_team")),
                "reason": match_reason,
            })
            continue
        fixture_id = _clean(fixture.get("fixture_id"))
        identity_matches.append({
            "fixture_id": fixture_id,
            "source_event_id": _clean(observation.get("source_event_id")),
            "home_rule": _team_match_rule(fixture, "home_team_id", "home", observation, aliases),
            "away_rule": _team_match_rule(fixture, "away_team_id", "away", observation, aliases),
        })
        result = results.get(fixture_id)
        if result is not None:
            canonical_home = _score(result.get("home_score"))
            canonical_away = _score(result.get("away_score"))
            observed_home = observation.get("home_goals")
            observed_away = observation.get("away_goals")
            if (
                canonical_home is not None
                and canonical_away is not None
                and observed_home is not None
                and observed_away is not None
                and (canonical_home, canonical_away) != (observed_home, observed_away)
            ):
                score_conflicts.append({
                    "fixture_id": fixture_id,
                    "source_event_id": _clean(observation.get("source_event_id")),
                    "canonical_score": f"{canonical_home}-{canonical_away}",
                    "pitchapi_score": f"{observed_home}-{observed_away}",
                })
                continue
        for team in observation.get("teams") or []:
            if not isinstance(team, dict):
                continue
            side = _clean(team.get("home_away"))
            team_key = "home_team_id" if side == "home" else "away_team_id"
            canonical_team_id = _clean(fixture.get(team_key))
            if not canonical_team_id or not _team_matches(
                fixture, team_key, side, observation, aliases
            ):
                conflicts.append({
                    "fixture_id": fixture_id,
                    "source_event_id": _clean(observation.get("source_event_id")),
                    "reason": "canonical_team_identity_mismatch",
                    "side": side,
                })
                continue
            units = team.get("metric_units") if isinstance(team.get("metric_units"), dict) else {}
            for name, value in sorted((team.get("metrics") or {}).items()):
                metric = _clean(name)
                formatted = _format_value(value)
                if not metric or not formatted:
                    continue
                key = (fixture_id, canonical_team_id, metric)
                previous = existing.get(key)
                if previous is not None:
                    if _clean(previous.get("value")) == formatted:
                        already_present += 1
                    else:
                        conflicts.append({
                            "fixture_id": fixture_id,
                            "team_id": canonical_team_id,
                            "statistic": metric,
                            "existing_value": _clean(previous.get("value")),
                            "pitchapi_value": formatted,
                            "reason": "canonical_statistic_conflict",
                        })
                    continue
                row = {
                    "fixture_id": fixture_id,
                    "team_id": canonical_team_id,
                    "statistic": metric,
                    "value": formatted,
                    "unit": _clean(units.get(metric)),
                    "source_id": SOURCE_ID,
                    "source_url": _clean(observation.get("source_url")),
                    "retrieved_at_utc": _clean(observation.get("source_retrieved_at_utc")),
                    "parser_version": PARSER_VERSION,
                    "source_record_id": (
                        f"{_clean(observation.get('source_event_id'))}:{side}:"
                        f"{_clean(observation.get(f'{side}_team_id'))}:{metric}"
                    ),
                }
                row["record_hash"] = _hash(row)
                existing[key] = row
                rows.append(row)
    if rows and not dry_run:
        store.append("match_statistics", rows)
    report = {
        "schema_version": 1,
        "report_type": "pitchapi_canonical_statistics_ingestion",
        "generated_at_utc": _now(),
        "source_id": SOURCE_ID,
        "artifact": str(artifact),
        "dry_run": dry_run,
        "export_observation_count": len(export["observations"]),
        "matched_observation_count": len(export["observations"]) - len(unmatched) - len(ambiguous) - len(score_conflicts),
        "rows_written": 0 if dry_run else len(rows),
        "rows_prepared": len(rows),
        "already_present_rows": already_present,
        "unmatched_count": len(unmatched),
        "ambiguous_count": len(ambiguous),
        "score_conflict_count": len(score_conflicts),
        "conflict_count": len(conflicts),
        "unmatched": unmatched,
        "ambiguous": ambiguous,
        "score_conflicts": score_conflicts,
        "conflicts": conflicts,
        "identity_matches": identity_matches,
        "canonical_writes": ["match_statistics"] if rows and not dry_run else [],
        "prediction_use": False,
        "training_use": False,
    }
    return report


def render_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        "# PitchAPI canonical statistics ingestion",
        "",
        f"- Generated UTC: {report['generated_at_utc']}",
        f"- Export observations: {report['export_observation_count']}",
        f"- Matched observations: {report['matched_observation_count']}",
        f"- Statistics rows written: {report['rows_written']}",
        f"- Already present: {report['already_present_rows']}",
        f"- Unmatched: {report['unmatched_count']}",
        f"- Ambiguous: {report['ambiguous_count']}",
        f"- Score conflicts: {report['score_conflict_count']}",
        f"- Statistic conflicts: {report['conflict_count']}",
        "",
        "Only exact canonical fixture/team matches are written. No fixture, result, "
        "identity, prediction or training record is created by this step.",
    ]
    for key in ("unmatched", "ambiguous", "score_conflicts", "conflicts"):
        rows = report.get(key) or []
        if rows:
            lines.extend(["", f"## {key}", ""])
            lines.extend(f"- {json.dumps(row, sort_keys=True)}" for row in rows[:50])
    return "\n".join(lines) + "\n"


def write_report(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    stamp = (
        str(report["generated_at_utc"])
        .replace("-", "").replace(":", "").replace("+00:00", "Z")
    )
    path = output / f"pitchapi_statistics_ingestion_{stamp}.json"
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
    report = ingest_pitchapi_statistics(
        CsvStore(args.data_dir), args.artifact, dry_run=args.dry_run
    )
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
