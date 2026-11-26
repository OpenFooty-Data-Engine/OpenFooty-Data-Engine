"""Offline structural audit for pinned xGTables Understat archive files."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import zipfile
from collections import Counter
from typing import Any

INDEX_SHA256 = "069180b493837dda7dcd83e7f353790e4338bc500461418d66918680cc0d835f"
TARGET_LEAGUES = ("epl", "la-liga", "serie-a", "bundesliga", "ligue-1")
TARGET_FILES = ("fixtures.csv", "shots.csv", "details.zip")


def _decode_csv(raw: bytes) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def _first(row: dict[str, str], *keys: str) -> str:
    for key in keys:
        value = row.get(key)
        if value not in (None, ""):
            return str(value).strip()
    return ""


DETAILS_CSV_REQUIRED_COLUMNS = {
    "club-shot-breakdowns.csv": ("club", "dimension", "category", "shots"),
    "formations.csv": ("team", "formation", "minutes"),
    "match-events.csv": ("fixture_id", "understat_id", "minute", "event_type", "team_side"),
    "match-statistics.csv": ("fixture_id", "understat_id", "home_shots", "away_shots"),
    "player-match-histories.csv": ("fixture_id", "understat_id", "profile_id", "date", "position", "time"),
    "player-positions.csv": ("player_id", "player", "position"),
    "player-profile-breakdowns.csv": ("player_id", "dimension", "category"),
    "player-shot-breakdowns.csv": ("player_id", "dimension", "category", "shots"),
    "team-match-logs.csv": ("fixture_id", "understat_id", "date", "club", "side"),
    "team-tactical-breakdowns.csv": ("club", "dimension", "category", "matches_at_capture"),
}
DETAILS_REQUIRED_MEMBERS = frozenset({"README.txt", *DETAILS_CSV_REQUIRED_COLUMNS})


def _audit_details_zip(raw: bytes) -> dict[str, Any]:
    metrics: dict[str, Any] = {}
    errors: list[str] = []
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            if archive.testzip() is not None:
                return {"valid": False, "member_count": len(archive.namelist()), "files": {}, "errors": ["zip_crc_failure"]}
            names = set(archive.namelist())
            missing_members = sorted(DETAILS_REQUIRED_MEMBERS - names)
            if missing_members:
                errors.append("missing_required_members")
            for filename, required_columns in DETAILS_CSV_REQUIRED_COLUMNS.items():
                if filename not in names:
                    continue
                try:
                    text = archive.read(filename).decode("utf-8-sig")
                    reader = csv.DictReader(io.StringIO(text))
                    columns = reader.fieldnames or []
                    missing_columns = sorted(set(required_columns) - set(columns))
                    rows = 0
                    missing_by_column: Counter[str] = Counter()
                    for row in reader:
                        rows += 1
                        for column in columns:
                            value = row.get(column)
                            if value is None or not str(value).strip():
                                missing_by_column[column] += 1
                    if not columns or missing_columns:
                        errors.append(f"invalid_csv_schema:{filename}")
                    if filename in {
                        "match-events.csv",
                        "match-statistics.csv",
                        "player-match-histories.csv",
                        "team-match-logs.csv",
                    } and rows == 0:
                        errors.append(f"empty_core_csv:{filename}")
                    metrics[filename] = {
                        "rows": rows,
                        "columns": columns,
                        "missing_cells": sum(missing_by_column.values()),
                        "missing_by_column": dict(missing_by_column),
                        "missing_required_columns": missing_columns,
                    }
                except (UnicodeDecodeError, csv.Error) as exc:
                    errors.append(f"csv_parse_error:{filename}:{type(exc).__name__}")
            return {
                "valid": not errors,
                "member_count": len(names),
                "missing_members": missing_members,
                "files": metrics,
                "errors": errors,
            }
    except (OSError, zipfile.BadZipFile):
        return {"valid": False, "member_count": 0, "missing_members": sorted(DETAILS_REQUIRED_MEMBERS), "files": {}, "errors": ["invalid_zip"]}


def audit_dataset(
    index: dict[str, Any],
    raw_files: dict[str, bytes],
    metadata: dict[str, dict[str, Any]],
    index_metadata: dict[str, Any],
    *,
    retrieved_at_utc: str | None = None,
) -> dict[str, Any]:
    """Audit supplied target files without network access or data promotion."""
    del retrieved_at_utc
    attempted = 0
    http_200 = 0
    fixture_rows = 0
    shot_rows = 0
    orphan_shot_rows = 0
    duplicate_shot_keys = 0
    missing_shot_keys = 0
    duplicate_fixture_ids = 0
    duplicate_fixture_keys = 0
    missing_fixture_ids = 0
    missing_fixture_keys = 0
    fixtures_without_shot_map = 0
    count_mismatched_leagues = []
    league_details: dict[str, Any] = {}
    file_hashes_and_sizes_valid = True

    index_hash = str(index_metadata.get("sha256", "")).lower()
    index_hash_valid = (
        index_metadata.get("http_status") == 200 and index_hash == INDEX_SHA256
    )
    if not index_hash_valid:
        file_hashes_and_sizes_valid = False

    for league in TARGET_LEAGUES:
        season_entries = [
            item for item in index.get("seasons", [])
            if isinstance(item, dict)
            and str(item.get("season", "")) == "2025"
            and str(item.get("league", "")) == league
        ]
        season_entry = season_entries[0] if len(season_entries) == 1 else {}
        expected_fixtures = int(season_entry.get("fixtures", -1))
        expected_maps = int(season_entry.get("maps", -1))
        expected_shots = int(season_entry.get("shots", -1))
        keys = (
            f"{league}|fixtures.csv",
            f"{league}|shots.csv",
            f"{league}|details.zip",
        )
        league_files: dict[str, Any] = {}
        fixtures: list[dict[str, str]] = []
        shots: list[dict[str, str]] = []

        for key in keys:
            attempted += 1
            info = metadata.get(key, {})
            raw = raw_files.get(key)
            if info.get("http_status") == 200 and raw is not None:
                http_200 += 1
            else:
                file_hashes_and_sizes_valid = False

            digest = hashlib.sha256(raw).hexdigest() if raw is not None else None
            expected_digest = str(info.get("sha256", "")).lower()
            if raw is None or digest != expected_digest:
                file_hashes_and_sizes_valid = False
            if raw is not None and info.get("size_bytes") != len(raw):
                file_hashes_and_sizes_valid = False

            league_files[key] = {
                "http_status": info.get("http_status"),
                "size_bytes": len(raw) if raw is not None else None,
                "sha256": digest,
                "expected_sha256": expected_digest or None,
                "hash_matches": raw is not None and digest == expected_digest,
                "size_matches": raw is not None and info.get("size_bytes") == len(raw),
            }

        try:
            if keys[0] in raw_files:
                fixtures = _decode_csv(raw_files[keys[0]])
            if keys[1] in raw_files:
                shots = _decode_csv(raw_files[keys[1]])
        except (UnicodeDecodeError, csv.Error):
            file_hashes_and_sizes_valid = False

        fixture_ids_all = [
            _first(row, "fixture_id", "match_id", "understat_id")
            for row in fixtures
        ]
        fixture_ids = set(fixture_ids_all)
        fixture_ids.discard("")
        missing_fixture_ids += sum(1 for value in fixture_ids_all if not value)
        duplicate_fixture_ids += sum(
            count - 1
            for count in Counter(value for value in fixture_ids_all if value).values()
            if count > 1
        )
        fixture_keys = [
            (
                _first(row, "date", "match_date"),
                _first(row, "home_team", "home"),
                _first(row, "away_team", "away"),
            )
            for row in fixtures
        ]
        missing_fixture_keys += sum(1 for key in fixture_keys if not all(key))
        duplicate_fixture_keys += sum(
            count - 1
            for key, count in Counter(fixture_keys).items()
            if count > 1 and all(key)
        )

        shot_keys = [
            (
                _first(row, "fixture_id", "match_id", "understat_id"),
                _first(row, "shot_id", "id"),
            )
            for row in shots
        ]
        missing_shot_keys += sum(
            1 for fixture_id, shot_id in shot_keys if not fixture_id or not shot_id
        )
        valid_shot_keys = [
            (fixture_id, shot_id)
            for fixture_id, shot_id in shot_keys
            if fixture_id and shot_id
        ]
        shot_fixture_ids = {fixture_id for fixture_id, _ in valid_shot_keys}
        orphan_shot_rows += sum(
            1 for fixture_id, _ in valid_shot_keys if fixture_id not in fixture_ids
        )
        duplicate_shot_keys += sum(
            count - 1 for count in Counter(valid_shot_keys).values() if count > 1
        )
        fixtures_without_shot_map += len(fixture_ids - shot_fixture_ids)
        fixture_rows += len(fixtures)
        shot_rows += len(shots)

        details_audit = _audit_details_zip(raw_files.get(keys[2], b""))
        details_valid = details_audit["valid"]
        if not details_valid:
            file_hashes_and_sizes_valid = False

        counts_match = (
            len(fixtures) == expected_fixtures
            and len(shots) == expected_shots
            and len(shot_fixture_ids) == expected_maps
        )
        if not counts_match:
            count_mismatched_leagues.append(league)
        league_details[league] = {
            "fixture_rows": len(fixtures),
            "expected_fixture_rows": expected_fixtures,
            "shot_rows": len(shots),
            "expected_shot_rows": expected_shots,
            "unique_fixture_ids": len(fixture_ids),
            "shot_map_fixture_ids": len(shot_fixture_ids),
            "expected_shot_maps": expected_maps,
            "counts_match_index": counts_match,
            "details_zip_valid": details_valid,
            "details_zip": details_audit,
            "files": league_files,
        }

    all_files_http_200 = attempted == 15 and http_200 == 15 and index_hash_valid
    candidate = (
        all_files_http_200
        and file_hashes_and_sizes_valid
        and not count_mismatched_leagues
        and orphan_shot_rows == 0
        and duplicate_shot_keys == 0
        and missing_shot_keys == 0
        and duplicate_fixture_ids == 0
        and duplicate_fixture_keys == 0
        and missing_fixture_ids == 0
        and missing_fixture_keys == 0
        and fixture_rows > 0
        and shot_rows > 0
    )
    target_leagues_found = {
        str(item.get("league", ""))
        for item in index.get("seasons", [])
        if isinstance(item, dict)
        and str(item.get("season", "")) == "2025"
        and str(item.get("league", "")) in TARGET_LEAGUES
    }

    return {
        "schema_version": 2,
        "report_type": "xgtables_understat_file_audit",
        "summary": {
            "target_leagues_found_in_index": len(target_leagues_found),
            "file_downloads_attempted": attempted,
            "file_downloads_http_200": http_200,
            "all_files_http_200": all_files_http_200,
            "index_sha256": index_hash or None,
            "index_sha256_valid": index_hash_valid,
            "fixture_rows": fixture_rows,
            "shot_rows": shot_rows,
            "orphan_shot_rows": orphan_shot_rows,
            "duplicate_shot_keys": duplicate_shot_keys,
            "missing_shot_keys": missing_shot_keys,
            "duplicate_fixture_ids": duplicate_fixture_ids,
            "duplicate_fixture_keys": duplicate_fixture_keys,
            "missing_fixture_ids": missing_fixture_ids,
            "missing_fixture_keys": missing_fixture_keys,
            "fixtures_without_shot_map": fixtures_without_shot_map,
            "count_mismatched_leagues": count_mismatched_leagues,
            "file_hashes_and_sizes_valid": file_hashes_and_sizes_valid,
        },
        "leagues": league_details,
        "qualification": {
            "status": "CANDIDATE_ONLY" if candidate else "QUARANTINE_ONLY",
            "canonical_ingestion": False,
            "training": False,
            "prediction": False,
        },
        "limitations": [
            "Structural audit only; independent official validation remains required.",
            "No source observations are promoted or used for training or prediction.",
            "Historical Understat xG is a different model from current-season Sportmonks xG.",
        ],
    }
