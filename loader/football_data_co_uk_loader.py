#!/usr/bin/env python3
"""Bounded football-data.co.uk CSV ingestion for personal research.

One league-season CSV is downloaded per manual run. The loader reconciles
against existing canonical fixtures, never invents teams, and stages results
and team statistics through the Neon ingestion contract. Statistics are
authorized from the source-control canonical-ingestion permission plus an
active canonical team-scope definition; no source_authority_scopes row is
required or created.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


from openfooty.neon_ingestion import MAX_ITEMS, IngestionError, NeonIngestionService
from openfooty.source_control import require_source_operation
from loader.football_data_org_loader import (
    choose_fixture,
    load_fixture_index,
    read_team_map,
    sha256_bytes,
    write_csv,
)

EXPECTED_BRANCH = "br-polished-block-biwg82yd"
SOURCE_KEY = "football-data-co-uk"
CONFIG_PATH = Path("loader/fdcouk_competitions.json")
TEAM_MAP_PATH = Path("loader/team_name_map.csv")
OUTPUT = Path("loader/out")
METHOD_VERSION = "fdcouk-loader-v1"
METRIC_COLUMNS = {
    "shots": ("HS", "AS", "Shots"),
    "shots_on_target": ("HST", "AST", "Shots on target"),
    "corners": ("HC", "AC", "Corners"),
    "fouls": ("HF", "AF", "Fouls"),
    "yellow_cards": ("HY", "AY", "Yellow cards"),
    "red_cards": ("HR", "AR", "Red cards"),
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def iso_utc(value: Any) -> str | None:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return None
        return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    return None


def batch_id_for(source_url: str, file_hash: str, index: int) -> str:
    """Deterministic per-chunk batch identity for idempotent replay."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{source_url}|{file_hash}|batch-{index}"))


def read_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("source_key") != SOURCE_KEY:
        raise ValueError("Unexpected football-data.co.uk source key")
    return payload



def check_approved_scope(league: str, season: str, competition_key: str) -> None:
    approved = read_config().get("approved_scopes", [])
    if not any(
        item.get("league") == league
        and item.get("season") == season
        and item.get("competition_key") == competition_key
        for item in approved
    ):
        raise RuntimeError(
            f"{league}/{season} is not in the explicit football-data.co.uk loader scope; "
            "do not broaden source coverage without an owner-approved scope update."
        )


def season_suffix_to_label(value: str) -> str:
    if len(value) != 4 or not value.isdigit():
        raise ValueError("Season must be a four-digit football-data.co.uk code, e.g. 2526")
    start = int(value[:2])
    start_year = 1900 + start if start >= 90 else 2000 + start
    end_year = start_year + 1
    return f"{start_year}-{str(end_year)[-2:]}"


def parse_date(value: str) -> str | None:
    value = (value or "").strip()
    if not value:
        return None
    for fmt in ("%d/%m/%y", "%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_int(value: Any) -> int | None:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        number = float(text)
    except ValueError:
        return None
    if not number.is_integer() or number < 0:
        return None
    return int(number)


def fetch_csv(url: str) -> tuple[bytes, list[dict[str, str]], str]:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "OpenFooty-Data-Engine/1.0 (private research; contact: project owner)",
            "Accept": "text/csv,text/plain,*/*",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            if response.getcode() != 200:
                raise RuntimeError(f"Football-Data.co.uk HTTP {response.getcode()}")
            raw = response.read()
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Football-Data.co.uk HTTP {exc.code} for {url}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"Football-Data.co.uk download failed: {exc}") from exc

    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    first_line = text.lstrip().splitlines()[0] if text.strip() else ""
    if not all(header in first_line for header in ("Date", "HomeTeam", "AwayTeam")):
        raise RuntimeError("Downloaded file does not look like a Football-Data.co.uk CSV")
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        raise RuntimeError("Football-Data.co.uk CSV contains no data rows")
    retrieved_at = utc_now()
    return raw, rows, retrieved_at


def check_download_window(database_url: str) -> dict[str, Any]:
    """Cluster existing evidence retrievals into collection sessions."""
    import psycopg

    with psycopg.connect(database_url) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT source_id FROM openfooty.sources WHERE source_key = %s", (SOURCE_KEY,))
            row = cursor.fetchone()
            if not row:
                raise RuntimeError("The registered football-data.co.uk source row is missing")
            source_id = str(row[0])
            cursor.execute(
                """
                WITH ordered AS (
                    SELECT
                        retrieved_at,
                        lag(retrieved_at) OVER (ORDER BY retrieved_at) AS previous_retrieval
                    FROM openfooty.evidence_records
                    WHERE source_id = %s
                      AND retrieved_at >= now() - interval '7 days'
                ),
                marked AS (
                    SELECT
                        retrieved_at,
                        CASE
                            WHEN previous_retrieval IS NULL
                              OR retrieved_at - previous_retrieval > interval '30 minutes'
                            THEN 1 ELSE 0
                        END AS starts_session
                    FROM ordered
                ),
                grouped AS (
                    SELECT
                        retrieved_at,
                        sum(starts_session) OVER (
                            ORDER BY retrieved_at ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                        ) AS session_id
                    FROM marked
                )
                SELECT min(retrieved_at)
                FROM grouped
                GROUP BY session_id
                ORDER BY min(retrieved_at)
                """,
                (source_id,),
            )
            session_starts = [row[0].astimezone(timezone.utc).isoformat() for row in cursor.fetchall()]
    return {
        "source_id": source_id,
        "session_starts": session_starts,
        "sessions_found": len(session_starts),
    }


def check_github_run_limit(max_runs: int = 2) -> dict[str, Any]:
    """Count manual FDC workflow runs, including dry runs, in the last seven days."""
    repository = os.getenv("GITHUB_REPOSITORY", "").strip()
    token = os.getenv("GITHUB_TOKEN", "").strip()
    current_run_id = os.getenv("GITHUB_RUN_ID", "").strip()
    if not repository or not token or not current_run_id:
        return {"mode": "local_execution", "recent_runs": None, "run_times": []}
    url = f"https://api.github.com/repos/{repository}/actions/workflows/load-football-data-co-uk.yml/runs?event=workflow_dispatch&per_page=100"
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "OpenFooty-Data-Engine/1.0",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Could not verify the two-runs-per-week source limit from GitHub Actions history: {exc}") from exc
    cutoff = datetime.now(timezone.utc).timestamp() - 7 * 24 * 60 * 60
    recent = [
        run for run in payload.get("workflow_runs", [])
        if datetime.fromisoformat(run["created_at"].replace("Z", "+00:00")).timestamp() >= cutoff
    ]
    if current_run_id not in {str(run.get("id")) for run in recent}:
        recent.append({"id": current_run_id, "created_at": datetime.now(timezone.utc).isoformat()})
    if len(recent) > max_runs:
        raise RuntimeError(
            f"{max_runs} football-data.co.uk workflow runs already occurred in the rolling 7-day window "
            f"(including this run: {len(recent)}); no download was made."
        )
    run_times = sorted({
        datetime.fromisoformat(run["created_at"].replace("Z", "+00:00"))
        .astimezone(timezone.utc).isoformat()
        for run in recent if run.get("created_at")
    })
    return {"mode": "github_actions", "recent_runs": len(recent), "run_times": run_times}


def effective_collection_session_count(
    database_session_starts: list[str],
    workflow_run_times: list[str],
    overlap_seconds: int = 1800,
) -> int:
    """Count prior database sessions plus workflow runs without double-counting their evidence."""
    parsed_runs = [
        datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
        for value in workflow_run_times
    ]
    unmatched_database_sessions = 0
    for value in database_session_starts:
        database_time = datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
        if not any(abs((database_time - run_time).total_seconds()) <= overlap_seconds for run_time in parsed_runs):
            unmatched_database_sessions += 1
    return len(parsed_runs) + unmatched_database_sessions


def load_team_suggestions(database_url: str, names: set[str], country_code: str) -> list[dict[str, str]]:
    """Suggest only exact canonical-name/alias matches; never fuzzy-match."""
    import psycopg
    with psycopg.connect(database_url) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                WITH name_rows AS (
                    SELECT t.canonical_name AS source_name, t.country_code,
                           openfooty.canonical_team_id(t.team_id) AS canonical_id
                    FROM openfooty.teams t
                    UNION
                    SELECT a.alias AS source_name, t.country_code,
                           openfooty.canonical_team_id(t.team_id) AS canonical_id
                    FROM openfooty.team_aliases a
                    JOIN openfooty.teams t ON t.team_id = a.team_id
                )
                SELECT DISTINCT
                    n.source_name,
                    n.country_code,
                    n.canonical_id AS existing_team_id,
                    (SELECT string_agg(k.entity_key, '|' ORDER BY k.entity_key)
                     FROM openfooty.canonical_entity_keys k
                     WHERE k.entity_type = 'team' AND k.entity_id = n.canonical_id) AS keys
                FROM name_rows n
                WHERE n.country_code = %s
                """,
                (country_code,),
            )
            rows = cursor.fetchall()
    candidates: dict[str, list[tuple[str, str]]] = {}
    for name, _country, team_id, keys in rows:
        candidates.setdefault(str(name).casefold(), []).append((str(team_id), str(keys or "")))

    suggestions = []
    for name in sorted(names, key=str.casefold):
        matches = list({(team_id, keys) for team_id, keys in candidates.get(name.casefold(), [])})
        keyed = [item for item in matches if item[1]]
        selected = keyed[0] if len(keyed) == 1 else (matches[0] if len(matches) == 1 else None)
        status = "unmatched"
        team_id = ""
        team_key = ""
        if selected:
            team_id, keys = selected
            if keys:
                key_list = keys.split("|")
                team_key = next((key for key in key_list if ":" not in key), key_list[0])
                status = "matched"
            else:
                status = "needs_key"
        suggestions.append({
            "source_name": name,
            "country_code": country_code,
            "existing_team_id": team_id,
            "existing_team_key": team_key,
            "status": status,
        })
    return suggestions



def merge_exact_team_suggestions(
    team_map: dict[str, dict[str, str]],
    suggestions: list[dict[str, str]],
) -> dict[str, dict[str, str]]:
    """Use only unique exact canonical-name/alias matches with existing keys."""
    merged = dict(team_map)
    for suggestion in suggestions:
        if suggestion.get("status") != "matched":
            continue
        team_id = suggestion.get("existing_team_id", "")
        team_key = suggestion.get("existing_team_key", "")
        source_name = suggestion.get("source_name", "")
        if team_id and team_key and source_name:
            merged.setdefault(
                source_name.casefold(),
                {"team_id": team_id, "team_key": team_key},
            )
    return merged


def load_active_team_metrics(database_url: str) -> set[str]:
    """Return canonical metric keys that have an active team-scope definition.

    Authorization comes from the source-control canonical-ingestion permission
    (checked with require_source_operation), not from the retired
    source_authority_scopes approval table. This read only confirms that a
    canonical statistic definition exists, so the loader never submits a metric
    the database cannot bind.
    """
    import psycopg
    with psycopg.connect(database_url) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT DISTINCT metric_key
                FROM openfooty.statistic_definitions
                WHERE scope = 'team' AND active IS TRUE
                """
            )
            return {str(row[0]) for row in cursor.fetchall()}


def load_existing_stats(database_url: str, fixture_ids: list[str]) -> dict[tuple[str, str, str], tuple[int, int]]:
    import psycopg
    if not fixture_ids:
        return {}
    with psycopg.connect(database_url) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    fts.fixture_id,
                    openfooty.canonical_team_id(fts.team_id) AS team_id,
                    sd.metric_key,
                    count(*) AS accepted_count,
                    min(fts.numeric_value) AS numeric_value
                FROM openfooty.fixture_team_statistics fts
                JOIN openfooty.statistic_definitions sd ON sd.statistic_id = fts.statistic_id
                WHERE fts.fixture_id = ANY(%s::uuid[])
                  AND fts.status = 'accepted'
                GROUP BY fts.fixture_id, openfooty.canonical_team_id(fts.team_id), sd.metric_key
                """,
                (fixture_ids,),
            )
            return {
                (str(fixture_id), str(team_id), str(metric_key)): (int(count), int(value))
                for fixture_id, team_id, metric_key, count, value in cursor.fetchall()
            }


def build_items(
    rows: list[dict[str, str]],
    team_map: dict[str, dict[str, str]],
    fixture_index: list[dict[str, Any]],
    *,
    league: str,
    season_code: str,
    season_key: str,
    competition_key: str,
    source_url: str,
    file_sha256: str,
    retrieved_at: str,
    perimeters: set[str],
    authorized_metrics: set[str],
    existing_stats: dict[tuple[str, str, str], tuple[int, int]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    items: list[dict[str, Any]] = []
    unmatched: list[dict[str, Any]] = []
    differences: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    stats_blocked: list[dict[str, Any]] = []
    seen_source_scores: dict[str, tuple[int, int]] = {}

    evidence = {
        "source_key": SOURCE_KEY,
        "source_url": source_url,
        "source_native_id": f"file:{league}:{season_code}",
        "retrieved_at": retrieved_at,
        "observed_at": retrieved_at,
        "claim": {
            "league_code": league,
            "season_code": season_code,
            "row_count": len(rows),
            "hash_scope": "whole_file",
            "file_sha256": file_sha256,
        },
        "excerpt": f"Football-Data.co.uk {league} {season_code} CSV snapshot; {len(rows)} rows; whole-file SHA-256 recorded.",
        "content_sha256": file_sha256,
        "method_version": METHOD_VERSION,
        "classification": "provisional",
        "confidence": 0.85,
    }

    for metric_key in METRIC_COLUMNS:
        if "team_statistic" in perimeters and metric_key not in authorized_metrics:
            stats_blocked.append({
                "metric_key": metric_key,
                "competition_key": competition_key,
                "season_key": season_key,
                "reason": "no active canonical team-scope statistic definition",
            })

    for row_number, row in enumerate(rows, start=2):
        match_date = parse_date(row.get("Date", ""))
        home_name = (row.get("HomeTeam") or "").strip()
        away_name = (row.get("AwayTeam") or "").strip()
        if not match_date or not home_name or not away_name:
            unmatched.append({"row_number": row_number, "date": row.get("Date", ""), "home": home_name, "away": away_name, "reason": "missing_or_invalid_date_or_team"})
            continue
        home = team_map.get(home_name.casefold())
        away = team_map.get(away_name.casefold())
        if not home or not away:
            unmatched.append({"row_number": row_number, "date": match_date, "home": home_name, "away": away_name, "reason": "team_name_not_in_verified_map"})
            continue
        fixture, reason = choose_fixture(match_date, home["team_id"], away["team_id"], fixture_index)
        if fixture is None:
            unmatched.append({"row_number": row_number, "date": match_date, "home": home_name, "away": away_name, "reason": reason})
            continue

        if "fixture_schedule" in perimeters and (row.get("Time") or "").strip():
            try:
                local_dt = datetime.strptime(f"{match_date} {row['Time'].strip()}", "%Y-%m-%d %H:%M")
                timezone_name = str(fixture.get("timezone_name") or "")
                if not timezone_name:
                    differences.append({"fixture_key": fixture["fixture_key"], "row_number": row_number, "field": "kickoff", "database_value": "", "source_value": row["Time"], "reason": "database_timezone_missing_no_schedule_write"})
                else:
                    source_utc = local_dt.replace(tzinfo=ZoneInfo(timezone_name)).astimezone(timezone.utc)
                    db_utc = fixture.get("kickoff_utc")
                    if db_utc is not None and abs((db_utc - source_utc).total_seconds()) > 60:
                        differences.append({"fixture_key": fixture["fixture_key"], "row_number": row_number, "field": "kickoff_utc", "database_value": db_utc.isoformat(), "source_value": source_utc.isoformat(), "reason": "kickoff_conflict_no_overwrite"})
            except (ValueError, KeyError):
                differences.append({"fixture_key": fixture["fixture_key"], "row_number": row_number, "field": "kickoff", "database_value": "", "source_value": row.get("Time", ""), "reason": "invalid_source_time"})

        home_score = parse_int(row.get("FTHG"))
        away_score = parse_int(row.get("FTAG"))
        if home_score is None or away_score is None:
            skipped.append({"row_number": row_number, "fixture_key": fixture["fixture_key"], "reason": "match_has_no_final_score"})
            continue

        incoming_score = (home_score, away_score)
        prior_source_score = seen_source_scores.get(str(fixture["fixture_key"]))
        if prior_source_score is not None:
            if prior_source_score != incoming_score:
                differences.append({"fixture_key": fixture["fixture_key"], "row_number": row_number, "field": "source_duplicate_result", "database_value": f"{prior_source_score[0]}-{prior_source_score[1]}", "source_value": f"{home_score}-{away_score}", "reason": "duplicate_source_fixture_rows_conflict"})
            else:
                skipped.append({"row_number": row_number, "fixture_key": fixture["fixture_key"], "reason": "duplicate_source_fixture_row"})
            continue
        seen_source_scores[str(fixture["fixture_key"])] = incoming_score

        accepted_count = int(fixture["accepted_result_count"])
        if accepted_count > 1:
            skipped.append({"row_number": row_number, "fixture_key": fixture["fixture_key"], "reason": "fixture_has_multiple_accepted_results"})
            continue
        if accepted_count == 1:
            existing = (int(fixture["accepted_home_score"]), int(fixture["accepted_away_score"]))
            incoming = (home_score, away_score)
            if existing == incoming:
                skipped.append({"row_number": row_number, "fixture_key": fixture["fixture_key"], "reason": "accepted_result_already_matches"})
            else:
                differences.append({"fixture_key": fixture["fixture_key"], "row_number": row_number, "field": "result", "database_value": f"{existing[0]}-{existing[1]}", "source_value": f"{incoming[0]}-{incoming[1]}", "reason": "accepted_result_conflict_no_overwrite"})
        elif "result" in perimeters:
            items.append({
                "item_key": f"result-{fixture['fixture_key']}",
                "perimeter": "result",
                "natural_key": {"fixture_key": fixture["fixture_key"], "season_key": season_key, "result_basis": "regulation"},
                "payload": {"home_score": home_score, "away_score": away_score},
                "evidence": evidence,
            })

        if "team_statistic" not in perimeters or not authorized_metrics:
            continue
        stat_valid_at = iso_utc(fixture.get("kickoff_utc"))
        if stat_valid_at is None:
            skipped.append({"row_number": row_number, "fixture_key": fixture["fixture_key"], "reason": "fixture_kickoff_missing_no_team_statistic_valid_at"})
            continue
        for metric_key, (home_column, away_column, metric_name) in METRIC_COLUMNS.items():
            if metric_key not in authorized_metrics:
                continue
            for side, team, column in (
                ("home", home, home_column),
                ("away", away, away_column),
            ):
                value = parse_int(row.get(column))
                if value is None:
                    continue
                stat_key = (str(fixture["fixture_id"]), team["team_id"], metric_key)
                existing_stat = existing_stats.get(stat_key)
                if existing_stat:
                    count, existing_value = existing_stat
                    if count > 1:
                        skipped.append({"row_number": row_number, "fixture_key": fixture["fixture_key"], "reason": f"duplicate_accepted_statistic:{metric_key}:{side}"})
                    elif existing_value != value:
                        differences.append({"fixture_key": fixture["fixture_key"], "row_number": row_number, "field": f"{metric_key}:{side}", "database_value": str(existing_value), "source_value": str(value), "reason": "accepted_statistic_conflict_no_overwrite"})
                    continue
                items.append({
                    "item_key": f"stat-{fixture['fixture_key']}-{team['team_key']}-{metric_key}",
                    "perimeter": "team_statistic",
                    "natural_key": {
                        "team_key": team["team_key"],
                        "team_id": team["team_id"],
                        "metric_key": metric_key,
                        "version": "1",
                        "season_key": season_key,
                        "fixture_key": fixture["fixture_key"],
                        "competition_key": competition_key,
                    },
                    "payload": {
                        "unit": "count",
                        "version": 1,
                        "semantics": "full_time_team_total",
                        "value_type": "integer",
                        "metric_name": metric_name,
                        "numeric_value": value,
                        "valid_at": stat_valid_at,
                        "provider_model": "Football-Data.co.uk",
                        "provider_defined": True,
                    },
                    "evidence": evidence,
                })

    return items, unmatched, differences, skipped, stats_blocked



def ensure_first_attempt() -> None:
    if os.getenv("GITHUB_ACTIONS", "").lower() == "true" and os.getenv("GITHUB_RUN_ATTEMPT", "1") != "1":
        raise RuntimeError("Workflow reruns are disabled for this source; a rerun could exceed the two-download weekly limit.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--league", required=True, help="Football-Data.co.uk code, e.g. SP2")
    parser.add_argument("--season", required=True, help="Four-digit season code, e.g. 2526")
    parser.add_argument("--perimeters", default="result,fixture_schedule,team_statistic")
    parser.add_argument("--promote", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", dest="dry_run", action="store_true")
    mode.add_argument("--commit", dest="dry_run", action="store_false")
    parser.add_argument("--out", type=Path, default=OUTPUT)
    parser.set_defaults(dry_run=True)
    args = parser.parse_args()

    ensure_first_attempt()
    if os.getenv("CONFIRM_BRANCH") != EXPECTED_BRANCH:
        raise SystemExit(f"Refusing to run: CONFIRM_BRANCH must equal {EXPECTED_BRANCH}.")
    database_url = os.getenv("NEON_DATABASE_URL") or os.getenv("OPENFOOTY_CANONICAL_DATABASE_URL")
    if not database_url:
        raise SystemExit("NEON_DATABASE_URL is required.")
    if not args.dry_run and not args.promote:
        raise SystemExit("--commit requires --promote.")
    perimeters = {item.strip() for item in args.perimeters.split(",") if item.strip()}
    allowed_perimeters = {"result", "fixture_schedule", "team_statistic"}
    if not perimeters or not perimeters.issubset(allowed_perimeters):
        raise SystemExit(f"--perimeters must be a comma-separated subset of {sorted(allowed_perimeters)}")

    require_source_operation(SOURCE_KEY, "collection")
    require_source_operation(SOURCE_KEY, "canonical_ingestion")
    config = read_config()
    competition = next((item for item in config["competitions"] if item["code"] == args.league), None)
    if competition is None:
        raise SystemExit(f"League code {args.league!r} is not configured.")
    if args.season not in competition.get("seasons", []):
        raise SystemExit(f"Season {args.season} is not yet enabled for {args.league} in the loader configuration.")
    season_label = season_suffix_to_label(args.season)
    competition_key = competition["canonical_competition_key"]
    check_approved_scope(args.league, args.season, competition_key)
    season_key = f"{competition_key}:{season_label}"
    country_code = competition["country_code"]
    source_url = f"{config['base_url']}/mmz4281/{args.season}/{args.league}.csv"

    max_sessions = int(config.get("max_collection_sessions_per_rolling_7_days", 2))
    cadence = check_download_window(database_url)
    workflow_cadence = check_github_run_limit(max_sessions)
    effective_sessions = effective_collection_session_count(
        cadence["session_starts"],
        workflow_cadence.get("run_times", []),
    )
    if effective_sessions > max_sessions:
        raise RuntimeError(
            f"{max_sessions} collection sessions per rolling seven-day window would be exceeded "
            f"(database sessions={cadence['session_starts']}, workflow runs={workflow_cadence.get('run_times', [])})."
        )
    print(f"Target database host: {urllib.parse.urlparse(database_url).hostname or 'unknown'}")
    print(f"Required Neon branch confirmation: {EXPECTED_BRANCH}")
    print(f"Source: {SOURCE_KEY}; prior database sessions: {cadence['sessions_found']}; workflow runs: {workflow_cadence}; effective sessions including this run: {effective_sessions}")
    print(f"League/season: {args.league} / {season_key}")

    raw, rows, retrieved_at = fetch_csv(source_url)
    file_hash = sha256_bytes(raw)
    args.out.mkdir(parents=True, exist_ok=True)
    raw_dir = args.out / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / f"{args.league}_{args.season}.csv").write_bytes(raw)

    fixture_index, database_size_before = load_fixture_index(database_url, season_key)
    if not fixture_index:
        raise SystemExit(f"No existing canonical fixtures found for {season_key}; refusing to create fixtures.")
    team_map = read_team_map(TEAM_MAP_PATH, country_code=country_code)
    source_names = {
        str(row.get(field) or "").strip()
        for row in rows
        for field in ("HomeTeam", "AwayTeam")
        if str(row.get(field) or "").strip()
    }
    suggestions = load_team_suggestions(database_url, source_names, country_code)
    suggestions_by_name = {row["source_name"].casefold(): row for row in suggestions}
    write_csv(args.out / "team_map_suggestions.csv", list(suggestions_by_name.values()), ["source_name", "country_code", "existing_team_id", "existing_team_key", "status"])
    team_map = merge_exact_team_suggestions(team_map, suggestions)

    active_team_metrics = load_active_team_metrics(database_url)
    authorized_metrics = set(METRIC_COLUMNS) & active_team_metrics
    fixture_ids = [str(row["fixture_id"]) for row in fixture_index]
    existing_stats = load_existing_stats(database_url, fixture_ids) if authorized_metrics else {}
    items, unmatched, differences, skipped, stats_blocked = build_items(
        rows, team_map, fixture_index,
        league=args.league, season_code=args.season, season_key=season_key,
        competition_key=competition_key, source_url=source_url, file_sha256=file_hash,
        retrieved_at=retrieved_at, perimeters=perimeters,
        authorized_metrics=authorized_metrics, existing_stats=existing_stats,
    )

    base_batch_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{source_url}|{file_hash}"))
    os.environ["OPENFOOTY_CANONICAL_DATABASE_URL"] = database_url
    ordered_items = sorted(
        items,
        key=lambda item: (0 if item["perimeter"] == "result" else 1, item["item_key"]),
    )
    chunks = [ordered_items[index:index + MAX_ITEMS] for index in range(0, len(ordered_items), MAX_ITEMS)]
    submissions = []
    for index, chunk in enumerate(chunks):
        submission = {
            "batch_id": batch_id_for(source_url, file_hash, index),
            "submitted_by": "fdcouk-loader",
            "items": chunk,
        }
        submissions.append(
            NeonIngestionService().submit(submission, promote=args.promote, dry_run=args.dry_run)
        )
    if submissions:
        result = {
            "status": "dry_run" if args.dry_run else "accepted",
            "batch_ids": [row.get("batch_id") for row in submissions],
            "item_count": sum(int(row.get("item_count") or 0) for row in submissions),
            "skipped": [row for submission in submissions for row in submission.get("skipped", [])],
            "promotion_outcomes": [row for submission in submissions for row in submission.get("promotion_outcomes", [])],
            "submissions": submissions,
            "dry_run": args.dry_run,
            "note": f"Submitted {len(chunks)} deterministic batch(es) of at most {MAX_ITEMS} items.",
        }
    else:
        result = {
            "batch_id": base_batch_id,
            "status": "no_eligible_items",
            "item_count": 0,
            "skipped": [],
            "promotion_outcomes": [],
            "dry_run": args.dry_run,
            "note": "No eligible missing, unambiguous result/statistic items were found.",
        }

    _, database_size_after = load_fixture_index(database_url, season_key)
    write_csv(args.out / "unmatched.csv", unmatched, ["row_number", "date", "home", "away", "reason"])
    write_csv(args.out / "differences.csv", differences, ["fixture_key", "row_number", "field", "database_value", "source_value", "reason"])
    write_csv(args.out / "skipped.csv", skipped + result.get("skipped", []), ["row_number", "fixture_key", "item_key", "reason"])
    write_csv(args.out / "statistics_blocked.csv", stats_blocked, ["metric_key", "competition_key", "season_key", "reason"])
    proposed_keys = [
        {"entity_type": "team", "entity_key": "", "entity_id": row["existing_team_id"], "reason": f"{row['source_name']} exists in Neon but has no registered lookup key; owner review required."}
        for row in suggestions if row["status"] == "needs_key" and row["existing_team_id"]
    ]
    write_csv(args.out / "proposed_keys.csv", proposed_keys, ["entity_type", "entity_key", "entity_id", "reason"])

    report = {
        "source": SOURCE_KEY,
        "source_url": source_url,
        "file_sha256": file_hash,
        "retrieved_at_utc": retrieved_at,
        "league": args.league,
        "season_key": season_key,
        "rows_read": len(rows),
        "fixture_index_rows": len(fixture_index),
        "source_team_names": len(source_names),
        "team_map_matched": sum(1 for row in suggestions if row["status"] == "matched"),
        "team_map_needs_key": sum(1 for row in suggestions if row["status"] == "needs_key"),
        "team_map_unmatched": sum(1 for row in suggestions if row["status"] == "unmatched"),
        "matched_items": len(items),
        "items_submitted_by_perimeter": {
            perimeter: sum(1 for item in items if item["perimeter"] == perimeter)
            for perimeter in sorted({item["perimeter"] for item in items})
        },
        "unmatched_rows": len(unmatched),
        "differences": len(differences),
        "skipped": len(skipped),
        "statistics_active_team_metrics": sorted(active_team_metrics),
        "statistics_authorized_metrics": sorted(authorized_metrics),
        "statistics_blocked": len(stats_blocked),
        "statistics_skipped_missing_valid_at": sum(
            1 for row in skipped
            if row.get("reason") == "fixture_kickoff_missing_no_team_statistic_valid_at"
        ),
        "database_size_before_bytes": database_size_before,
        "database_size_after_bytes": database_size_after,
        "database_collection_session_starts": cadence["session_starts"],
        "workflow_cadence": workflow_cadence,
        "effective_collection_sessions_including_this_run": effective_sessions,
        "submission": result,
        "dry_run": args.dry_run,
        "promote": args.promote,
    }
    (args.out / "run_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    report_lines = [
        "OpenFooty football-data.co.uk loader report",
        f"Downloaded file: {source_url}",
        f"Whole-file SHA-256: {file_hash}",
        f"Retrieved at UTC: {retrieved_at}",
        f"League/season: {args.league} / {season_key}",
        f"Rows read: {len(rows)}",
        f"Existing fixture rows: {len(fixture_index)}",
        f"Team names: {len(source_names)} (matched={report['team_map_matched']}, needs_key={report['team_map_needs_key']}, unmatched={report['team_map_unmatched']})",
        f"Items submitted by perimeter: {report['items_submitted_by_perimeter']}",
        f"Unmatched rows: {len(unmatched)}",
        f"Differences: {len(differences)}",
        f"Skipped rows: {len(skipped)}",
        f"Statistics active team-scope metrics: {sorted(active_team_metrics)}",
        f"Statistics authorized metrics (source control + active definition): {sorted(authorized_metrics)}",
        f"Statistics blocked (no active definition): {len(stats_blocked)}",
        f"Statistics skipped (no kickoff/valid_at): {report['statistics_skipped_missing_valid_at']}",
        f"Deterministic batches submitted: {len(result.get('batch_ids', []))}",
        f"Promotion outcomes: {result.get('promotion_outcomes', [])}",
        f"Database size before: {database_size_before} bytes",
        f"Database size after: {database_size_after} bytes",
        f"Execution status: {result.get('status')}",
        f"Dry run: {args.dry_run}",
        "Collection cadence: manual/periodic only; never run more than twice in a rolling 7-day period.",
    ]
    (args.out / "run_report.txt").write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (IngestionError, RuntimeError, ValueError) as exc:
        raise SystemExit(f"Loader stopped safely: {exc}") from exc
