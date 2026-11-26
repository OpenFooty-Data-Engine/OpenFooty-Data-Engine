"""Offline structural audit for pinned xGTables Understat archive files."""

from __future__ import annotations

import csv
import hashlib
import io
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


def _valid_zip(raw: bytes) -> bool:
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            return archive.testzip() is None
    except (OSError, zipfile.BadZipFile):
        return False


def audit_dataset(index: dict[str, Any], raw_files: dict[str, bytes], metadata: dict[str, dict[str, Any]], index_metadata: dict[str, Any], *, retrieved_at_utc: str | None = None) -> dict[str, Any]:
    """Audit supplied target files without network access or data promotion."""
    del retrieved_at_utc
    attempted = 0
    http_200 = 0
    fixture_rows = 0
    shot_rows = 0
    orphan_shot_rows = 0
    duplicate_shot_keys = 0
    fixtures_without_shot_map = 0
    league_details: dict[str, Any] = {}
    file_hashes_valid = True
    index_hash = str(index_metadata.get("sha256", "")).lower()
    index_hash_valid = index_hash == INDEX_SHA256
    if not index_hash_valid:
        file_hashes_valid = False

    for league in TARGET_LEAGUES:
        keys = (f"{league}|fixtures.csv", f"{league}|shots.csv", f"{league}|details.zip")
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
                file_hashes_valid = False
            digest = hashlib.sha256(raw).hexdigest() if raw is not None else None
            supplied_digest = str(info.get("sha256", "")).lower()
            if raw is None or len(supplied_digest) != 64:
                file_hashes_valid = False
            if raw is not None and info.get("size_bytes") is not None and int(info["size_bytes"]) != len(raw):
                file_hashes_valid = False
            league_files[key] = {"http_status": info.get("http_status"), "size_bytes": len(raw) if raw is not None else None, "sha256": digest, "metadata_sha256": supplied_digest or None}
        if keys[0] in raw_files:
            try:
                fixtures = _decode_csv(raw_files[keys[0]])
            except (UnicodeDecodeError, csv.Error):
                file_hashes_valid = False
        if keys[1] in raw_files:
            try:
                shots = _decode_csv(raw_files[keys[1]])
            except (UnicodeDecodeError, csv.Error):
                file_hashes_valid = False
        details_valid = _valid_zip(raw_files.get(keys[2], b""))
        fixture_ids = {_first(row, "fixture_id", "match_id", "understat_id") for row in fixtures}
        fixture_ids.discard("")
        shot_keys = [(_first(row, "fixture_id", "match_id", "understat_id"), _first(row, "shot_id", "id")) for row in shots]
        shot_fixture_ids = {fixture_id for fixture_id, _ in shot_keys if fixture_id}
        orphan_shot_rows += sum(1 for fixture_id, _ in shot_keys if not fixture_id or fixture_id not in fixture_ids)
        duplicate_shot_keys += sum(count - 1 for count in Counter(shot_keys).values() if count > 1)
        fixtures_without_shot_map += len(fixture_ids - shot_fixture_ids)
        fixture_rows += len(fixtures)
        shot_rows += len(shots)
        league_details[league] = {"fixture_rows": len(fixtures), "shot_rows": len(shots), "unique_fixture_ids": len(fixture_ids), "details_zip_valid": details_valid, "files": league_files}
        if not details_valid:
            file_hashes_valid = False

    all_files_http_200 = attempted == 15 and http_200 == 15 and index_hash_valid
    candidate = all_files_http_200 and file_hashes_valid and orphan_shot_rows == 0 and duplicate_shot_keys == 0
    target_leagues_found = sum(1 for item in index.get("seasons", []) if isinstance(item, dict) and str(item.get("season", "")) == "2025" and str(item.get("league", "")) in TARGET_LEAGUES)
    return {
        "schema_version": 1,
        "report_type": "xgtables_understat_file_audit",
        "summary": {
            "target_leagues_found_in_index": target_leagues_found,
            "file_downloads_attempted": attempted,
            "file_downloads_http_200": http_200,
            "all_files_http_200": all_files_http_200,
            "index_sha256": index_hash or None,
            "index_sha256_valid": index_hash_valid,
            "fixture_rows": fixture_rows,
            "shot_rows": shot_rows,
            "orphan_shot_rows": orphan_shot_rows,
            "duplicate_shot_keys": duplicate_shot_keys,
            "fixtures_without_shot_map": fixtures_without_shot_map,
            "file_hashes_and_sizes_valid": file_hashes_valid,
        },
        "leagues": league_details,
        "qualification": {"status": "CANDIDATE_ONLY" if candidate else "QUARANTINE_ONLY", "canonical_ingestion": False, "training": False, "prediction": False},
        "limitations": ["Structural audit only; independent official validation remains required.", "No source observations are promoted or used for training or prediction.", "Historical Understat xG is a different model from current-season Sportmonks xG."],
    }
