"""Retrieve and audit pinned 2025/26 Understat CSV and details archives for five leagues."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from .source_control import require_source_operation, source_permission_snapshot

SOURCE_ID = "xgtables_understat_archive"
INDEX_URL = "https://www.xgtables.io/history/index.json"
INDEX_SHA256 = "069180b493837dda7dcd83e7f353790e4338bc500461418d66918680cc0d835f"
BASE_URL = "https://www.xgtables.io/history/"
TARGET_LEAGUES = {
    "epl": "Premier League",
    "la-liga": "La Liga",
    "serie-a": "Serie A",
    "bundesliga": "Bundesliga",
    "ligue-1": "Ligue 1",
}
TARGET_FILES = ("fixtures.csv", "shots.csv", "details.zip")
USER_AGENT = "OpenFooty-Data-Engine/0.1 (+https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine)"
TIMEOUT_SECONDS = 60

COLUMN_ALIASES = {
    "fixture_id": ("match_id", "fixture_id", "game_id", "id"),
    "date": ("date", "datetime", "match_date", "kickoff", "match_datetime"),
    "home_team": ("home_team", "home", "home_name", "home_team_name", "h_team"),
    "away_team": ("away_team", "away", "away_name", "away_team_name", "a_team"),
    "home_score": ("home_goals", "home_score", "goals_home", "goals_h", "h_goals"),
    "away_score": ("away_goals", "away_score", "goals_away", "goals_a", "a_goals"),
    "home_xg": ("home_xg", "xg_home", "xg_h", "h_xg", "home_expected_goals"),
    "away_xg": ("away_xg", "xg_away", "xg_a", "a_xg", "away_expected_goals"),
    "totals_unreliable": ("totals_unreliable", "unreliable_totals"),
    "shot_match_id": ("match_id", "fixture_id", "game_id"),
    "shot_id": ("shot_id", "id", "event_id"),
    "minute": ("minute", "time", "minute_in_match"),
    "player": ("player", "player_name", "shooter"),
    "team": ("team", "team_name", "side"),
    "x": ("x", "shot_x", "x_coordinate", "coord_x"),
    "y": ("y", "shot_y", "y_coordinate", "coord_y"),
    "xg": ("xg", "shot_xg", "expected_goals"),
    "result": ("result", "outcome", "shot_result"),
    "situation": ("situation", "shot_situation"),
    "shot_type": ("shot_type", "type"),
    "assist": ("assist", "assister"),
    "last_action": ("last_action",),
}


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _column_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.casefold()).strip("_")


def _find_column(headers: list[str], field: str) -> str | None:
    lookup = {_column_key(header): header for header in headers}
    for candidate in COLUMN_ALIASES[field]:
        if _column_key(candidate) in lookup:
            return lookup[_column_key(candidate)]
    return None


def _read_csv(raw: bytes) -> tuple[list[str], list[dict[str, str]]]:
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    return list(reader.fieldnames or []), list(reader)


def _truthy(value: str | None) -> bool:
    return str(value or "").strip().casefold() in {"1", "true", "yes", "y"}


def _number(value: str | None) -> float | None:
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return None


def _audit_details_zip(raw: bytes | None) -> dict[str, Any]:
    if raw is None:
        return {"available": False, "valid_zip": False, "member_count": 0, "json_member_count": 0}
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            names = archive.namelist()
            json_names = [name for name in names if name.casefold().endswith(".json")]
            sample_keys = []
            for name in json_names[:3]:
                try:
                    payload = json.loads(archive.read(name).decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError, KeyError):
                    continue
                if isinstance(payload, dict):
                    sample_keys.append({"member": name, "top_level_keys": sorted(payload)[:40]})
            return {
                "available": True,
                "valid_zip": True,
                "member_count": len(names),
                "json_member_count": len(json_names),
                "sample_members": names[:20],
                "sample_json_keys": sample_keys,
            }
    except (zipfile.BadZipFile, OSError):
        return {"available": True, "valid_zip": False, "member_count": 0, "json_member_count": 0}


def audit_league(
    league: str,
    season_record: dict[str, Any],
    raw_files: dict[str, bytes],
    file_metadata: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    fixtures_key = f"{league}|fixtures.csv"
    shots_key = f"{league}|shots.csv"
    details_key = f"{league}|details.zip"
    fixture_raw = raw_files.get(fixtures_key)
    shots_raw = raw_files.get(shots_key)
    details_raw = raw_files.get(details_key)
    fixtures_headers, fixtures = _read_csv(fixture_raw) if fixture_raw is not None else ([], [])
    shots_headers, shots = _read_csv(shots_raw) if shots_raw is not None else ([], [])

    fixture_columns = {
        field: _find_column(fixtures_headers, field)
        for field in ("fixture_id", "date", "home_team", "away_team", "home_score", "away_score", "home_xg", "away_xg", "totals_unreliable")
    }
    shot_columns = {
        field: _find_column(shots_headers, field)
        for field in ("shot_match_id", "shot_id", "minute", "player", "team", "x", "y", "xg", "result", "situation", "shot_type", "assist", "last_action")
    }

    fixture_ids = []
    natural_keys = []
    missing_fixture_identity = 0
    missing_scores = 0
    invalid_dates = 0
    unreliable_totals = 0
    for row in fixtures:
        fixture_id = row.get(fixture_columns["fixture_id"]) if fixture_columns["fixture_id"] else None
        if fixture_id:
            fixture_ids.append(str(fixture_id).strip())
        home = row.get(fixture_columns["home_team"]) if fixture_columns["home_team"] else None
        away = row.get(fixture_columns["away_team"]) if fixture_columns["away_team"] else None
        date_value = row.get(fixture_columns["date"]) if fixture_columns["date"] else None
        if not fixture_id or not home or not away or not date_value:
            missing_fixture_identity += 1
        if date_value:
            try:
                datetime.fromisoformat(str(date_value).replace("Z", "+00:00"))
            except ValueError:
                try:
                    datetime.strptime(str(date_value)[:10], "%Y-%m-%d")
                except ValueError:
                    invalid_dates += 1
        if (
            not fixture_columns["home_score"]
            or not fixture_columns["away_score"]
            or not str(row.get(fixture_columns["home_score"], "")).strip()
            or not str(row.get(fixture_columns["away_score"], "")).strip()
        ):
            missing_scores += 1
        if fixture_columns["totals_unreliable"] and _truthy(row.get(fixture_columns["totals_unreliable"])):
            unreliable_totals += 1
        if home and away and date_value:
            natural_keys.append(
                (str(date_value)[:10], " ".join(str(home).casefold().split()), " ".join(str(away).casefold().split()))
            )

    fixture_id_counts = Counter(fixture_ids)
    natural_key_counts = Counter(natural_keys)
    duplicate_fixture_ids = sum(count - 1 for count in fixture_id_counts.values() if count > 1)
    duplicate_natural_keys = sum(count - 1 for count in natural_key_counts.values() if count > 1)
    fixture_id_set = set(fixture_ids)

    shot_match_ids = []
    shot_keys = []
    orphan_shots = 0
    missing_shot_match_id = 0
    missing_coordinates = 0
    missing_shot_xg = 0
    invalid_shot_xg = 0
    out_of_range_coordinates = 0
    missing_shot_minute = 0
    for row in shots:
        match_id = row.get(shot_columns["shot_match_id"]) if shot_columns["shot_match_id"] else None
        shot_id = row.get(shot_columns["shot_id"]) if shot_columns["shot_id"] else None
        if not match_id:
            missing_shot_match_id += 1
        else:
            match_id = str(match_id).strip()
            shot_match_ids.append(match_id)
            if fixture_id_set and match_id not in fixture_id_set:
                orphan_shots += 1
        if match_id and shot_id:
            shot_keys.append((str(match_id).strip(), str(shot_id).strip()))
        if not shot_columns["x"] or not shot_columns["y"]:
            missing_coordinates += 1
        else:
            x = _number(row.get(shot_columns["x"]))
            y = _number(row.get(shot_columns["y"]))
            if x is None or y is None:
                missing_coordinates += 1
            elif not (0 <= x <= 100 and 0 <= y <= 100):
                out_of_range_coordinates += 1
        if not shot_columns["xg"] or not str(row.get(shot_columns["xg"], "")).strip():
            missing_shot_xg += 1
        else:
            xg = _number(row.get(shot_columns["xg"]))
            if xg is None or xg < 0:
                invalid_shot_xg += 1
        if not shot_columns["minute"] or not str(row.get(shot_columns["minute"], "")).strip():
            missing_shot_minute += 1

    shot_key_counts = Counter(shot_keys)
    duplicate_shot_keys = sum(count - 1 for count in shot_key_counts.values() if count > 1)
    shots_by_match = Counter(shot_match_ids)
    missing_shot_map_ids = sorted(fixture_id_set - set(shot_match_ids))

    expected_fixtures = int(season_record.get("fixtures") or 0)
    expected_shots = int(season_record.get("shots") or 0)
    expected_maps = int(season_record.get("maps") or 0)
    details = _audit_details_zip(details_raw)
    file_summaries = {
        filename: file_metadata.get(f"{league}|{filename}", {"http_status": None, "sha256": None, "size_bytes": 0})
        for filename in TARGET_FILES
    }
    required_fixture_fields = all(
        fixture_columns[field]
        for field in (
            "fixture_id", "date", "home_team", "away_team",
            "home_score", "away_score", "home_xg", "away_xg"
        )
    )
    required_shot_fields = all(
        shot_columns[field]
        for field in (
            "shot_match_id", "shot_id", "minute", "player", "team",
            "x", "y", "xg", "result", "situation", "shot_type"
        )
    )
    return {
        "league_code": league,
        "competition": TARGET_LEAGUES[league],
        "season": season_record.get("season"),
        "publisher_expected": {
            "fixtures": expected_fixtures,
            "shot_maps": expected_maps,
            "shots": expected_shots,
        },
        "actual": {
            "fixture_rows": len(fixtures),
            "shot_rows": len(shots),
            "unique_fixture_ids": len(fixture_id_set),
            "fixtures_with_shots": len(fixture_id_set.intersection(set(shot_match_ids))),
            "fixtures_without_shot_map": len(missing_shot_map_ids),
            "missing_shot_map_match_ids_sample": missing_shot_map_ids[:20],
        },
        "fixture_schema": {
            "columns": fixtures_headers,
            "recognised_columns": fixture_columns,
            "required_fields_recognised": required_fixture_fields,
            "missing_fixture_identity_rows": missing_fixture_identity,
            "missing_score_rows": missing_scores,
            "invalid_date_rows": invalid_dates,
            "duplicate_fixture_ids": duplicate_fixture_ids,
            "duplicate_natural_keys": duplicate_natural_keys,
            "totals_unreliable_rows": unreliable_totals,
        },
        "shot_schema": {
            "columns": shots_headers,
            "recognised_columns": shot_columns,
            "required_fields_recognised": required_shot_fields,
            "missing_match_id_rows": missing_shot_match_id,
            "orphan_shot_rows": orphan_shots,
            "duplicate_match_shot_keys": duplicate_shot_keys,
            "missing_coordinate_rows": missing_coordinates,
            "out_of_range_coordinate_rows": out_of_range_coordinates,
            "missing_shot_xg_rows": missing_shot_xg,
            "invalid_or_negative_shot_xg_rows": invalid_shot_xg,
            "missing_minute_rows": missing_shot_minute,
        },
        "details_archive": details,
        "files": file_summaries,
        "checks": {
            "fixture_rows_match_index": len(fixtures) == expected_fixtures,
            "shot_rows_match_index": len(shots) == expected_shots,
            "shot_map_count_matches_index": len(fixture_id_set.intersection(set(shot_match_ids))) == expected_maps,
            "fixture_schema_recognised": required_fixture_fields,
            "shot_schema_recognised": required_shot_fields,
            "fixture_ids_unique": duplicate_fixture_ids == 0,
            "fixture_natural_keys_unique": duplicate_natural_keys == 0,
            "shot_match_ids_resolve": orphan_shots == 0,
            "shot_ids_unique_per_match": duplicate_shot_keys == 0,
            "details_zip_valid": details["valid_zip"],
        },
    }


def audit_dataset(
    index_payload: dict[str, Any],
    raw_files: dict[str, bytes],
    file_metadata: dict[str, dict[str, Any]],
    index_metadata: dict[str, Any],
    *,
    retrieved_at_utc: str | None = None,
) -> dict[str, Any]:
    retrieved = retrieved_at_utc or datetime.now(timezone.utc).isoformat()
    season_records = {
        (str(item.get("league")), int(item.get("season") or 0)): item
        for item in index_payload.get("seasons", [])
        if isinstance(item, dict)
    }
    leagues = {}
    missing_index_entries = []
    for league in TARGET_LEAGUES:
        record = season_records.get((league, 2025))
        if record is None:
            missing_index_entries.append(league)
            continue
        leagues[league] = audit_league(league, record, raw_files, file_metadata)

    all_files_ok = (
        index_metadata.get("http_status") == 200
        and index_metadata.get("sha256") == INDEX_SHA256
        and len(file_metadata) == len(TARGET_LEAGUES) * len(TARGET_FILES)
        and all(item.get("http_status") == 200 for item in file_metadata.values())
    )
    structural_checks = [
        check
        for league in leagues.values()
        for check in league["checks"].values()
    ]
    structural_pass = bool(structural_checks) and all(structural_checks)
    status = "CANDIDATE_ONLY" if all_files_ok and not missing_index_entries and structural_pass else "QUARANTINE_ONLY"
    total_fixtures = sum(item["actual"]["fixture_rows"] for item in leagues.values())
    total_shots = sum(item["actual"]["shot_rows"] for item in leagues.values())
    total_missing_maps = sum(item["actual"]["fixtures_without_shot_map"] for item in leagues.values())
    total_unreliable = sum(item["fixture_schema"]["totals_unreliable_rows"] for item in leagues.values())
    total_orphan_shots = sum(item["shot_schema"]["orphan_shot_rows"] for item in leagues.values())
    total_duplicate_fixtures = sum(item["fixture_schema"]["duplicate_fixture_ids"] for item in leagues.values())
    total_duplicate_shots = sum(item["shot_schema"]["duplicate_match_shot_keys"] for item in leagues.values())
    return {
        "schema_version": 1,
        "report_type": "xgtables_understat_2025_26_file_audit",
        "retrieved_at_utc": retrieved,
        "source": {
            "source_id": SOURCE_ID,
            "source_family": "understat",
            "publisher": "xGTables",
            "underlying_data_source": "Understat",
            "index_url": INDEX_URL,
            "index_sha256_expected": INDEX_SHA256,
            "index_sha256_actual": index_metadata.get("sha256"),
            "index_http_status": index_metadata.get("http_status"),
            "index_response_size_bytes": index_metadata.get("size_bytes"),
            "request_count": 1 + sum(item.get("url") is not None for item in file_metadata.values()),
            "file_responses": file_metadata,
            "source_permissions": source_permission_snapshot(SOURCE_ID),
        },
        "scope": {
            "season": "2025/26",
            "league_codes": list(TARGET_LEAGUES),
            "file_types": list(TARGET_FILES),
            "historical_xg_model": "Understat; do not compare directly with 2026/27 Sportmonks xG.",
        },
        "summary": {
            "target_leagues_found_in_index": len(leagues),
            "missing_index_entries": missing_index_entries,
            "file_downloads_attempted": sum(item.get("url") is not None for item in file_metadata.values()),
            "file_downloads_http_200": sum(item.get("http_status") == 200 for item in file_metadata.values()),
            "fixture_rows": total_fixtures,
            "shot_rows": total_shots,
            "fixtures_without_shot_map": total_missing_maps,
            "totals_unreliable_rows": total_unreliable,
            "duplicate_fixture_ids": total_duplicate_fixtures,
            "duplicate_shot_keys": total_duplicate_shots,
            "orphan_shot_rows": total_orphan_shots,
            "all_files_http_200": all_files_ok,
            "structural_checks_pass": structural_pass,
        },
        "league_audits": leagues,
        "qualification": {
            "status": status,
            "canonical_ingestion": False,
            "training_enabled": False,
            "prediction_enabled": False,
            "reason": "This is a pinned historical archive file and structural audit only. Independent official result sampling, source-specific xG model evaluation, and feature-level qualification remain required.",
        },
        "limitations": [
            "No explicit reuse licence was identified in the reviewed xGTables documentation; private internal use only under project policy.",
            "One known missing shot map and three unreliable match totals are publisher-disclosed archive-wide gaps; actual target-season counts are reported separately.",
            "Historical Understat xG differs from current 2026/27 Sportmonks xG; do not compare or combine without a separately validated model bridge.",
            "This is historical 2025/26 data only; it does not provide current 2026/27 event timelines, formations or UEFA competition data.",
            "No canonical ingestion, training or prediction is enabled.",
        ],
    }


def _fetch(url: str, *, opener=urlopen) -> tuple[bytes, dict[str, Any]]:
    require_source_operation(SOURCE_ID, "quarantine_collection")
    request = Request(url, headers={"Accept": "*/*", "User-Agent": USER_AGENT})
    try:
        with opener(request, timeout=TIMEOUT_SECONDS) as response:
            status = getattr(response, "status", None)
            if status is None:
                status = response.getcode()
            body = response.read()
            headers = response.headers
        return body, {
            "url": url,
            "http_status": status,
            "size_bytes": len(body),
            "sha256": _sha256(body),
            "content_type": headers.get("Content-Type"),
            "etag": headers.get("ETag"),
            "last_modified": headers.get("Last-Modified"),
            "date": headers.get("Date"),
            "error": None,
        }
    except HTTPError as exc:
        body = exc.read()
        return body, {
            "url": url,
            "http_status": exc.code,
            "size_bytes": len(body),
            "sha256": _sha256(body) if body else None,
            "content_type": exc.headers.get("Content-Type"),
            "etag": exc.headers.get("ETag"),
            "last_modified": exc.headers.get("Last-Modified"),
            "date": exc.headers.get("Date"),
            "error": f"HTTPError {exc.code}: {exc.reason}",
        }
    except (URLError, TimeoutError) as exc:
        return b"", {
            "url": url,
            "http_status": None,
            "size_bytes": 0,
            "sha256": None,
            "error": f"{type(exc).__name__}: {exc}",
        }


def collect(output_dir: str | Path, *, opener=urlopen) -> dict[str, Any]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    index_body, index_meta = _fetch(INDEX_URL, opener=opener)
    (output / "index.json").write_bytes(index_body)
    try:
        index_payload = json.loads(index_body.decode("utf-8")) if index_meta["http_status"] == 200 else {}
    except (UnicodeDecodeError, json.JSONDecodeError):
        index_payload = {}

    raw_files: dict[str, bytes] = {}
    file_metadata: dict[str, dict[str, Any]] = {}
    if index_meta["http_status"] == 200 and index_meta["sha256"] == INDEX_SHA256:
        season_records = {
            (str(item.get("league")), int(item.get("season") or 0)): item
            for item in index_payload.get("seasons", [])
            if isinstance(item, dict)
        }
        for league in TARGET_LEAGUES:
            record = season_records.get((league, 2025))
            if record is None:
                continue
            downloads = record.get("downloads") or {}
            for filename in TARGET_FILES:
                relative_path = downloads.get(filename)
                if not isinstance(relative_path, str) or not relative_path.startswith(f"{league}/2025/"):
                    file_metadata[f"{league}|{filename}"] = {
                        "url": None,
                        "http_status": None,
                        "size_bytes": 0,
                        "sha256": None,
                        "error": "Missing or invalid path in pinned index",
                    }
                    continue
                url = urljoin(BASE_URL, relative_path)
                body, metadata = _fetch(url, opener=opener)
                key = f"{league}|{filename}"
                file_metadata[key] = metadata
                if body and metadata["http_status"] == 200:
                    raw_files[key] = body
                    target = output / league / filename
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(body)
    else:
        for league in TARGET_LEAGUES:
            for filename in TARGET_FILES:
                file_metadata[f"{league}|{filename}"] = {
                    "url": None,
                    "http_status": None,
                    "size_bytes": 0,
                    "sha256": None,
                    "error": "Skipped because pinned index was unavailable or hash changed",
                }

    report = audit_dataset(index_payload, raw_files, file_metadata, index_meta)
    (output / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (output / "report.md").write_text(render_markdown(report), encoding="utf-8")
    return report


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# xGTables Understat 2025/26 five-league file audit",
        "",
        f"- Retrieved: {report['retrieved_at_utc']}",
        f"- Index HTTP: {report['source']['index_http_status']}",
        f"- Index SHA-256: {report['source']['index_sha256_actual']}",
        f"- File downloads: {summary['file_downloads_http_200']}/{summary['file_downloads_attempted']} HTTP 200",
        f"- Fixture rows: {summary['fixture_rows']}",
        f"- Shot rows: {summary['shot_rows']}",
        f"- Fixtures without shot maps: {summary['fixtures_without_shot_map']}",
        f"- Duplicate fixture IDs: {summary['duplicate_fixture_ids']}",
        f"- Duplicate shot keys: {summary['duplicate_shot_keys']}",
        f"- Orphan shot rows: {summary['orphan_shot_rows']}",
        f"- Qualification: **{report['qualification']['status']}**",
        "",
        "| League | Fixtures actual/expected | Shots actual/expected | Missing maps | Unreliable totals |",
        "|---|---:|---:|---:|---:|",
    ]
    for league, item in report["league_audits"].items():
        lines.append(
            f"| {item['competition']} | {item['actual']['fixture_rows']}/{item['publisher_expected']['fixtures']} | "
            f"{item['actual']['shot_rows']}/{item['publisher_expected']['shots']} | "
            f"{item['actual']['fixtures_without_shot_map']} | {item['fixture_schema']['totals_unreliable_rows']} |"
        )
    lines.extend(
        [
            "",
            "No canonical ingestion, training or prediction is enabled. This is a structural historical-file audit, not official result validation or model qualification.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    report = collect(args.output_dir)
    print(json.dumps(report["summary"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
