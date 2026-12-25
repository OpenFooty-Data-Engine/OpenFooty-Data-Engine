#!/usr/bin/env python3
"""Free-tier football-data.org -> evidence-bound Neon ingestion batch.

The adapter fetches one configured competition-season, reconciles provider
matches to existing canonical fixtures, and stages only missing regulation
results. It never creates teams/fixtures or overwrites accepted results.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openfooty.neon_ingestion import IngestionError, NeonIngestionService
from openfooty.source_control import require_source_operation

EXPECTED_BRANCH = "br-polished-block-biwg82yd"
API_ROOT = "https://api.football-data.org/v4"
CONFIG = Path("config/football_data_org_competitions.json")
TEAM_MAP = Path("loader/team_name_map.csv")
OUTPUT = Path("loader/out")
SOURCE_CONTROL_ID = "football-data-org"
PARSER_VERSION = "football-data-org-neon-loader-v1"
MIN_REQUEST_INTERVAL_SECONDS = 6.1
MAX_DETAIL_REQUESTS = 8
TIMEOUT_SECONDS = 30


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def read_config(path: Path = CONFIG) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("source_id") != SOURCE_CONTROL_ID:
        raise ValueError("Unexpected football-data.org configuration source_id")
    if not isinstance(payload.get("competitions"), list):
        raise ValueError("Competition configuration must be a list")
    return payload


def read_team_map(path: Path = TEAM_MAP, *, country_code: str | None = None) -> dict[str, dict[str, str]]:
    result: dict[str, dict[str, str]] = {}
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            name = (row.get("source_name") or "").strip()
            status = (row.get("status") or "").strip().lower()
            if not name:
                continue
            if country_code and (row.get("country_code") or "").strip().upper() != country_code.upper():
                continue
            if status == "matched" and row.get("existing_team_id") and row.get("existing_team_key"):
                value = {
                    "team_id": row["existing_team_id"].strip(),
                    "team_key": row["existing_team_key"].strip(),
                }
                prior = result.get(name.casefold())
                if prior and prior != value:
                    raise ValueError(f"Ambiguous team map entry for {name}")
                result[name.casefold()] = value
    return result


def request_json(url: str, token: str, *, last_request: float | None = None) -> tuple[bytes, dict[str, Any], str, float]:
    if last_request is not None:
        delay = MIN_REQUEST_INTERVAL_SECONDS - (time.monotonic() - last_request)
        if delay > 0:
            time.sleep(delay)
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "OpenFooty-Data-Engine/1.0 football-data.org loader",
            "X-Auth-Token": token,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            status = getattr(response, "status", None) or response.getcode()
            raw = response.read()
    except urllib.error.HTTPError as exc:
        # Do not retry 401/403/429: the free-tier credential/quota needs attention.
        raise RuntimeError(f"football-data.org HTTP {exc.code} for {url}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"football-data.org request failed: {exc}") from exc
    if status != 200:
        raise RuntimeError(f"football-data.org HTTP {status} for {url}")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Invalid JSON returned by football-data.org: {url}") from exc
    if not isinstance(payload, dict):
        raise RuntimeError("football-data.org response must be a JSON object")
    return raw, payload, utc_now(), time.monotonic()


def load_fixture_index(database_url: str, season_key: str) -> tuple[list[dict[str, Any]], int]:
    import psycopg

    with psycopg.connect(database_url) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_database_size(current_database())")
            size_bytes = int(cursor.fetchone()[0])
            cursor.execute(
                """
                SELECT
                    f.fixture_id,
                    fk.entity_key AS fixture_key,
                    openfooty.canonical_team_id(f.home_team_id) AS home_team_id,
                    openfooty.canonical_team_id(f.away_team_id) AS away_team_id,
                    COALESCE(fs.local_kickoff::date, fs.kickoff_utc::date) AS fixture_date,
                    fs.kickoff_utc,
                    fs.local_kickoff,
                    fs.timezone_name,
                    COALESCE(r.accepted_count, 0) AS accepted_result_count,
                    r.home_score AS accepted_home_score,
                    r.away_score AS accepted_away_score
                FROM openfooty.fixtures f
                JOIN openfooty.competition_seasons cs ON cs.season_id = f.season_id
                JOIN openfooty.canonical_entity_keys fk
                  ON fk.entity_type = 'fixture' AND fk.entity_id = f.fixture_id
                LEFT JOIN LATERAL (
                    SELECT local_kickoff, kickoff_utc, timezone_name
                    FROM openfooty.fixture_schedule_observations
                    WHERE fixture_id = f.fixture_id AND is_current = TRUE
                    ORDER BY observed_at DESC
                    LIMIT 1
                ) fs ON TRUE
                LEFT JOIN LATERAL (
                    SELECT
                        count(*) AS accepted_count,
                        min(home_score) AS home_score,
                        min(away_score) AS away_score
                    FROM openfooty.fixture_results
                    WHERE fixture_id = f.fixture_id AND status = 'accepted'
                ) r ON TRUE
                WHERE cs.season_key = %s
                ORDER BY fixture_date, fk.entity_key
                """,
                (season_key,),
            )
            columns = [item.name for item in cursor.description]
            rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
    return rows, size_bytes


def choose_fixture(
    match_date: str,
    home_id: str,
    away_id: str,
    fixture_index: list[dict[str, Any]],
) -> tuple[dict[str, Any] | None, str]:
    source_date = datetime.fromisoformat(match_date[:10]).date()
    candidates = []
    for fixture in fixture_index:
        if str(fixture["home_team_id"]) != home_id or str(fixture["away_team_id"]) != away_id:
            continue
        fixture_date = fixture.get("fixture_date")
        if fixture_date is None:
            continue
        distance = abs((fixture_date - source_date).days)
        if distance <= 1:
            candidates.append((distance, fixture))
    if not candidates:
        return None, "no_existing_fixture_within_one_day"
    candidates.sort(key=lambda item: (item[0], item[1]["fixture_key"]))
    best_distance = candidates[0][0]
    best = [item[1] for item in candidates if item[0] == best_distance]
    if len(best) != 1:
        return None, "ambiguous_repeated_pairing"
    return best[0], ""


def status_is_finished(value: Any) -> bool:
    return str(value or "").upper() == "FINISHED"


def build_items(
    matches: list[dict[str, Any]],
    team_map: dict[str, dict[str, str]],
    fixture_index: list[dict[str, Any]],
    *,
    token: str,
    max_detail_requests: int = MAX_DETAIL_REQUESTS,
    initial_last_request: float | None = None,
    raw_dir: Path | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    items: list[dict[str, Any]] = []
    unmatched: list[dict[str, Any]] = []
    differences: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    detail_evidence: list[dict[str, Any]] = []
    last_request: float | None = initial_last_request
    detail_requests = 0

    for row in matches:
        match_id = str(row.get("id") or "").strip()
        home_name = str((row.get("homeTeam") or {}).get("name") or "").strip()
        away_name = str((row.get("awayTeam") or {}).get("name") or "").strip()
        kickoff = str(row.get("utcDate") or "").strip()
        if not match_id or not home_name or not away_name or not kickoff:
            unmatched.append({"match_id": match_id, "home": home_name, "away": away_name, "reason": "source_identity_or_kickoff_missing"})
            continue
        home = team_map.get(home_name.casefold())
        away = team_map.get(away_name.casefold())
        if not home or not away:
            unmatched.append({"match_id": match_id, "home": home_name, "away": away_name, "reason": "team_name_not_in_verified_map"})
            continue
        fixture, reason = choose_fixture(kickoff, home["team_id"], away["team_id"], fixture_index)
        if fixture is None:
            unmatched.append({"match_id": match_id, "home": home_name, "away": away_name, "reason": reason})
            continue

        try:
            source_dt = datetime.fromisoformat(kickoff.replace("Z", "+00:00"))
        except ValueError:
            unmatched.append({"match_id": match_id, "home": home_name, "away": away_name, "reason": "invalid_source_kickoff"})
            continue

        if fixture.get("kickoff_utc") is not None:
            db_kickoff = fixture["kickoff_utc"]
            if db_kickoff.tzinfo is None:
                differences.append({"fixture_key": fixture["fixture_key"], "match_id": match_id, "field": "kickoff_utc", "database_value": str(db_kickoff), "source_value": source_dt.isoformat(), "reason": "database_kickoff_timezone_missing"})
            elif abs((db_kickoff - source_dt).total_seconds()) > 60:
                differences.append({"fixture_key": fixture["fixture_key"], "match_id": match_id, "field": "kickoff_utc", "database_value": db_kickoff.isoformat(), "source_value": source_dt.isoformat(), "reason": "kickoff_conflict_no_overwrite"})

        accepted_count = int(fixture["accepted_result_count"])
        source_status = str(row.get("status") or "").upper()
        score = ((row.get("score") or {}).get("fullTime") or {})
        home_score, away_score = score.get("home"), score.get("away")
        if accepted_count > 1:
            skipped.append({"match_id": match_id, "fixture_key": fixture["fixture_key"], "reason": "fixture_has_multiple_accepted_results"})
            continue
        if accepted_count == 1:
            if home_score is not None and away_score is not None:
                existing = (int(fixture["accepted_home_score"]), int(fixture["accepted_away_score"]))
                incoming = (int(home_score), int(away_score))
                if existing != incoming:
                    differences.append({"fixture_key": fixture["fixture_key"], "match_id": match_id, "field": "result", "database_value": f"{existing[0]}-{existing[1]}", "source_value": f"{incoming[0]}-{incoming[1]}", "reason": "accepted_result_conflict_no_overwrite"})
                else:
                    skipped.append({"match_id": match_id, "fixture_key": fixture["fixture_key"], "reason": "accepted_result_already_matches"})
            continue
        if not status_is_finished(source_status) or home_score is None or away_score is None:
            skipped.append({"match_id": match_id, "fixture_key": fixture["fixture_key"], "reason": "source_result_not_final"})
            continue
        if detail_requests >= max_detail_requests:
            skipped.append({"match_id": match_id, "fixture_key": fixture["fixture_key"], "reason": "free_tier_detail_request_budget_reached"})
            continue

        detail_url = f"{API_ROOT}/matches/{urllib.parse.quote(match_id, safe='')}"
        raw, detail, retrieved_at, last_request = request_json(detail_url, token, last_request=last_request)
        detail_requests += 1
        if raw_dir is not None:
            raw_dir.mkdir(parents=True, exist_ok=True)
            (raw_dir / f"match_{match_id}.json").write_bytes(raw)
        detail_row = detail.get("match") if isinstance(detail.get("match"), dict) else detail
        detail_home = (detail_row.get("homeTeam") or {}).get("name")
        detail_away = (detail_row.get("awayTeam") or {}).get("name")
        detail_score = ((detail_row.get("score") or {}).get("fullTime") or {})
        if (
            str(detail_row.get("id") or "") != match_id
            or str(detail_row.get("utcDate") or "") != kickoff
            or not status_is_finished(detail_row.get("status"))
            or detail_home != home_name
            or detail_away != away_name
            or detail_score.get("home") != home_score
            or detail_score.get("away") != away_score
        ):
            differences.append({"fixture_key": fixture["fixture_key"], "match_id": match_id, "field": "source_detail", "database_value": "", "source_value": "detail_response_disagrees_with_competition_list", "reason": "detail_validation_conflict"})
            continue

        excerpt = f"{home_name} {int(home_score)}-{int(away_score)} {away_name} ({kickoff[:10]})"
        items.append({
            "item_key": f"result-{match_id}",
            "perimeter": "result",
            "natural_key": {
                "fixture_key": fixture["fixture_key"],
                "season_key": str(row.get("_openfooty_season_key") or ""),
                "result_basis": "regulation",
            },
            "payload": {
                "home_score": int(home_score),
                "away_score": int(away_score),
            },
            "evidence": {
                "source_key": SOURCE_CONTROL_ID,
                "source_url": detail_url,
                "source_native_id": match_id,
                "retrieved_at": retrieved_at,
                "observed_at": retrieved_at,
                "claim": {
                    "match_id": match_id,
                    "home_team": home_name,
                    "away_team": away_name,
                    "home_score": int(home_score),
                    "away_score": int(away_score),
                    "kickoff_utc": kickoff,
                    "status": source_status,
                    "response_sha256": sha256_bytes(raw),
                },
                "excerpt": excerpt,
                "content_sha256": sha256_bytes(raw),
                "method_version": PARSER_VERSION,
                "classification": "provisional",
                "confidence": 0.85,
            },
        })
        detail_evidence.append({"match_id": match_id, "url": detail_url, "sha256": sha256_bytes(raw), "retrieved_at": retrieved_at})

    return items, unmatched, differences, skipped, detail_evidence


def write_csv(path: Path, rows: list[dict[str, Any]], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--competition", required=True, help="Configured football-data.org code, e.g. PL")
    parser.add_argument("--season", default="2026-27", help="Season key suffix, e.g. 2026-27")
    parser.add_argument("--promote", action="store_true", help="Call openfooty.promote_ingestion_batch()")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", dest="dry_run", action="store_true", help="Execute and roll back (default)")
    mode.add_argument("--commit", dest="dry_run", action="store_false", help="Commit the batch")
    parser.add_argument("--max-detail-requests", type=int, default=MAX_DETAIL_REQUESTS)
    parser.add_argument("--out", type=Path, default=OUTPUT)
    parser.set_defaults(dry_run=True)
    args = parser.parse_args()

    if os.getenv("CONFIRM_BRANCH") != EXPECTED_BRANCH:
        raise SystemExit(f"Refusing to run: CONFIRM_BRANCH must equal {EXPECTED_BRANCH}.")
    database_url = os.getenv("NEON_DATABASE_URL") or os.getenv("OPENFOOTY_CANONICAL_DATABASE_URL")
    if not database_url:
        raise SystemExit("NEON_DATABASE_URL is required.")
    token = os.getenv("FOOTBALL_DATA_API_TOKEN", "").strip()
    if not token:
        raise SystemExit("FOOTBALL_DATA_API_TOKEN is missing; no provider request was sent.")
    if not args.dry_run and not args.promote:
        raise SystemExit("--commit requires --promote.")
    if not 0 <= args.max_detail_requests <= MAX_DETAIL_REQUESTS:
        raise SystemExit(f"--max-detail-requests must be between 0 and {MAX_DETAIL_REQUESTS}.")

    require_source_operation(SOURCE_CONTROL_ID, "collection")
    require_source_operation(SOURCE_CONTROL_ID, "canonical_ingestion")
    config = read_config()
    competition = next((item for item in config["competitions"] if item.get("code") == args.competition), None)
    if competition is None:
        raise SystemExit(f"Competition code {args.competition!r} is not in the approved free-tier config.")
    canonical_competition_key = competition.get("canonical_competition_key")
    if not canonical_competition_key:
        raise SystemExit(f"Competition {args.competition} has no canonical_competition_key mapping.")
    season_key = f"{canonical_competition_key}:{args.season}"
    season_year = int(args.season.split("-", 1)[0])
    country_code = str(competition.get("country_code") or "").strip()
    if not country_code:
        raise SystemExit(f"Competition {args.competition} has no country_code mapping.")
    team_map = read_team_map(country_code=country_code)

    parsed = urllib.parse.urlparse(database_url)
    print(f"Target database host: {parsed.hostname or 'unknown'}")
    print(f"Required Neon branch confirmation: {EXPECTED_BRANCH}")
    print(f"Competition/season: {args.competition} / {season_key}")

    fixture_index, database_size_before = load_fixture_index(database_url, season_key)
    if not fixture_index:
        raise SystemExit(f"No existing canonical fixtures found for {season_key}; refusing to create fixtures.")

    list_url = f"{API_ROOT}/competitions/{urllib.parse.quote(args.competition, safe='')}/matches?season={season_year}"
    raw_list, payload, list_retrieved_at, last_request = request_json(list_url, token)
    matches = payload.get("matches")
    if not isinstance(matches, list):
        raise SystemExit("football-data.org response did not contain a matches array.")
    for row in matches:
        if isinstance(row, dict):
            row["_openfooty_season_key"] = season_key

    args.out.mkdir(parents=True, exist_ok=True)
    raw_dir = args.out / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / f"{args.competition}_{args.season}_matches.json").write_bytes(raw_list)

    items, unmatched, differences, skipped, detail_evidence = build_items(
        matches, team_map, fixture_index, token=token,
        max_detail_requests=args.max_detail_requests,
        initial_last_request=last_request,
        raw_dir=raw_dir,
    )

    batch_id = str(uuid.uuid5(
        uuid.NAMESPACE_URL,
        f"{list_url}|{sha256_bytes(raw_list)}|" + "|".join(sorted(item["evidence"]["content_sha256"] for item in items)),
    ))
    result: dict[str, Any]
    if items:
        os.environ["OPENFOOTY_CANONICAL_DATABASE_URL"] = database_url
        submission = {
            "batch_id": batch_id,
            "submitted_by": "football-data-org-loader",
            "items": items,
        }
        result = NeonIngestionService().submit(submission, promote=args.promote, dry_run=args.dry_run)
    else:
        result = {
            "batch_id": batch_id,
            "status": "no_eligible_items",
            "item_count": 0,
            "items": [],
            "skipped": [],
            "promotion_outcomes": [],
            "dry_run": args.dry_run,
            "note": "No missing, unambiguous, evidence-confirmed result candidates were found.",
        }

    _, database_size_after = load_fixture_index(database_url, season_key)
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "unmatched.csv", unmatched, ["match_id", "home", "away", "reason"])
    write_csv(args.out / "differences.csv", differences, ["fixture_key", "match_id", "field", "database_value", "source_value", "reason"])
    write_csv(args.out / "skipped.csv", skipped + result.get("skipped", []), ["match_id", "fixture_key", "item_key", "reason", "existing_score", "incoming_score", "different"])
    proposed = []
    with TEAM_MAP.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if (row.get("status") or "").strip().lower() == "needs_key" and row.get("existing_team_id"):
                proposed.append({
                    "entity_type": "team",
                    "entity_key": "",
                    "entity_id": row["existing_team_id"],
                    "reason": f"{row.get('source_name', '')} exists in Neon but has no registered lookup key; owner review required.",
                })
    write_csv(args.out / "proposed_keys.csv", proposed, ["entity_type", "entity_key", "entity_id", "reason"])
    report = {
        "source": "football-data.org",
        "competition": args.competition,
        "season_key": season_key,
        "list_source_url": list_url,
        "list_sha256": sha256_bytes(raw_list),
        "list_retrieved_at_utc": list_retrieved_at,
        "rows_read": len(matches),
        "fixture_index_rows": len(fixture_index),
        "detail_requests": len(detail_evidence),
        "detail_evidence": detail_evidence,
        "files_downloaded": [{"url": list_url, "sha256": sha256_bytes(raw_list), "bytes": len(raw_list)}] + [{"url": row["url"], "sha256": row["sha256"]} for row in detail_evidence],
        "matched_candidates": len(items) + len(skipped) + len(differences),
        "items_submitted_by_perimeter": {"result": len(items)},
        "skipped_by_reason": {reason: sum(1 for row in skipped if row["reason"] == reason) for reason in sorted({row["reason"] for row in skipped})},
        "promotion_outcome_counts": {status: sum(1 for row in result.get("promotion_outcomes", []) if row["promotion_status"] == status) for status in sorted({row["promotion_status"] for row in result.get("promotion_outcomes", [])})},
        "items_submitted": len(items),
        "unmatched_count": len(unmatched),
        "difference_count": len(differences),
        "skipped_count": len(skipped),
        "database_size_before_bytes": database_size_before,
        "database_size_after_bytes": database_size_after,
        "submission": result,
        "dry_run": args.dry_run,
        "promote": args.promote,
    }
    (args.out / "run_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    report_text = [
        "OpenFooty football-data.org loader report",
        f"Source URL: {list_url}",
        f"List SHA-256: {sha256_bytes(raw_list)}",
        f"Downloaded files: {1 + len(detail_evidence)} (raw copies in loader/out/raw/)",
        *[f"Detail file: {row['url']} SHA-256={row['sha256']}" for row in detail_evidence],
        f"Competition/season: {args.competition} / {season_key}",
        f"Rows read: {len(matches)}",
        f"Fixture index rows: {len(fixture_index)}",
        f"Detail requests: {len(detail_evidence)}",
        f"Items submitted by perimeter: result={len(items)}",
        f"Matched candidates: {len(items) + len(skipped) + len(differences)}",
        f"Unmatched: {len(unmatched)}",
        f"Differences: {len(differences)}",
        f"Skipped: {len(skipped)}",
        f"Promotion outcomes: {len(result.get('promotion_outcomes', []))}",
        f"Database size before: {database_size_before} bytes",
        f"Database size after: {database_size_after} bytes",
        f"Execution status: {result.get('status')}",
        f"Dry run: {args.dry_run}",
    ]
    (args.out / "run_report.txt").write_text("\n".join(report_text) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (IngestionError, RuntimeError, ValueError) as exc:
        raise SystemExit(f"Loader stopped safely: {exc}") from exc
