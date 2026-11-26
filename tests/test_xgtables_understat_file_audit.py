from __future__ import annotations

import hashlib
import io
import json
import zipfile

from openfooty.xgtables_understat_file_audit import (
    DETAILS_CSV_REQUIRED_COLUMNS,
    INDEX_SHA256,
    TARGET_FILES,
    TARGET_LEAGUES,
    audit_dataset,
)


def _zip_bytes() -> bytes:
    buffer = io.BytesIO()
    core_files = {
        "match-events.csv",
        "match-statistics.csv",
        "player-match-histories.csv",
        "team-match-logs.csv",
    }
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "README.txt",
            "Understat archive. fixture_id is the xGTables fixture link key.\n",
        )
        for filename, columns in DETAILS_CSV_REQUIRED_COLUMNS.items():
            header = ",".join(columns)
            if filename in core_files:
                row = ",".join("1" for _ in columns)
                archive.writestr(filename, f"{header}\n{row}\n")
            else:
                archive.writestr(filename, f"{header}\n")
    return buffer.getvalue()


def _sample_dataset():
    index = {"seasons": []}
    raw_files = {}
    metadata = {}
    fixture_csv = (
        "match_id,date,home_team,away_team,home_goals,away_goals,home_xg,away_xg,totals_unreliable\n"
        "1,2025-08-15,Alpha FC,Beta FC,1,0,0.8,0.2,false\n"
    )
    shot_csv = (
        "match_id,shot_id,minute,player,team,x,y,xg,result,situation,shot_type,assist,last_action\n"
        "1,1,20,Player One,Alpha FC,50,50,0.1,Goal,OpenPlay,RightFoot,Player Two,Pass\n"
    )
    for league in TARGET_LEAGUES:
        index["seasons"].append({
            "league": league,
            "season": 2025,
            "fixtures": 1,
            "maps": 1,
            "shots": 1,
            "downloads": {filename: f"{league}/2025/{filename}" for filename in TARGET_FILES},
        })
        for filename, body in (
            ("fixtures.csv", fixture_csv.encode()),
            ("shots.csv", shot_csv.encode()),
            ("details.zip", _zip_bytes()),
        ):
            key = f"{league}|{filename}"
            raw_files[key] = body
            metadata[key] = {
                "url": f"https://example.test/{league}/2025/{filename}",
                "http_status": 200,
                "size_bytes": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
            }
    index_metadata = {
        "http_status": 200,
        "sha256": INDEX_SHA256,
        "size_bytes": 100,
    }
    return index, raw_files, metadata, index_metadata


def test_five_league_archive_file_audit_passes_structural_checks() -> None:
    index, raw_files, metadata, index_metadata = _sample_dataset()
    report = audit_dataset(
        index,
        raw_files,
        metadata,
        index_metadata,
        retrieved_at_utc="2026-11-26T00:00:00Z",
    )
    assert report["summary"]["target_leagues_found_in_index"] == 5
    assert report["summary"]["file_downloads_attempted"] == 15
    assert report["summary"]["file_downloads_http_200"] == 15
    assert report["summary"]["fixture_rows"] == 5
    assert report["summary"]["shot_rows"] == 5
    assert report["summary"]["fixtures_without_shot_map"] == 0
    assert report["summary"]["file_hashes_and_sizes_valid"] is True
    assert report["qualification"]["status"] == "CANDIDATE_ONLY"
    assert report["qualification"]["canonical_ingestion"] is False


def test_archive_audit_flags_orphan_and_duplicate_shots() -> None:
    index, raw_files, metadata, index_metadata = _sample_dataset()
    for league in TARGET_LEAGUES:
        key = f"{league}|shots.csv"
        raw_files[key] = (
            "match_id,shot_id,minute,player,team,x,y,xg,result,situation,shot_type,assist,last_action\n"
            "999,1,20,Player One,Alpha FC,50,50,0.1,Goal,OpenPlay,RightFoot,Player Two,Pass\n"
            "999,1,21,Player Two,Alpha FC,51,51,0.2,Saved,OpenPlay,LeftFoot,Player One,Pass\n"
        ).encode()
        metadata[key]["size_bytes"] = len(raw_files[key])
        metadata[key]["sha256"] = hashlib.sha256(raw_files[key]).hexdigest()
    report = audit_dataset(index, raw_files, metadata, index_metadata)
    assert report["summary"]["orphan_shot_rows"] == 10
    assert report["summary"]["duplicate_shot_keys"] == 5
    assert report["qualification"]["status"] == "QUARANTINE_ONLY"


def test_changed_index_hash_blocks_candidate_qualification() -> None:
    index, raw_files, metadata, index_metadata = _sample_dataset()
    index_metadata["sha256"] = "0" * 64
    report = audit_dataset(index, raw_files, metadata, index_metadata)
    assert report["qualification"]["status"] == "QUARANTINE_ONLY"
    assert report["summary"]["all_files_http_200"] is False


def test_mismatched_file_hash_blocks_candidate_qualification() -> None:
    index, raw_files, metadata, index_metadata = _sample_dataset()
    metadata[f"{TARGET_LEAGUES[0]}|fixtures.csv"]["sha256"] = "0" * 64
    report = audit_dataset(index, raw_files, metadata, index_metadata)
    assert report["qualification"]["status"] == "QUARANTINE_ONLY"
    assert report["summary"]["file_hashes_and_sizes_valid"] is False


def test_corrupt_details_zip_blocks_candidate_qualification() -> None:
    index, raw_files, metadata, index_metadata = _sample_dataset()
    key = f"{TARGET_LEAGUES[0]}|details.zip"
    raw_files[key] = b"not a zip file"
    metadata[key]["size_bytes"] = len(raw_files[key])
    metadata[key]["sha256"] = hashlib.sha256(raw_files[key]).hexdigest()
    report = audit_dataset(index, raw_files, metadata, index_metadata)
    assert report["qualification"]["status"] == "QUARANTINE_ONLY"
    assert report["leagues"][TARGET_LEAGUES[0]]["details_zip_valid"] is False


def test_index_row_count_mismatch_blocks_candidate_qualification() -> None:
    index, raw_files, metadata, index_metadata = _sample_dataset()
    index["seasons"][0]["shots"] = 2
    report = audit_dataset(index, raw_files, metadata, index_metadata)
    assert report["qualification"]["status"] == "QUARANTINE_ONLY"
    assert TARGET_LEAGUES[0] in report["summary"]["count_mismatched_leagues"]


def test_missing_fixture_identity_blocks_candidate_qualification() -> None:
    index, raw_files, metadata, index_metadata = _sample_dataset()
    key = f"{TARGET_LEAGUES[0]}|fixtures.csv"
    raw_files[key] = (
        "match_id,date,home_team,away_team,home_goals,away_goals,home_xg,away_xg,totals_unreliable\n"
        ",2025-08-15,Alpha FC,Beta FC,1,0,0.8,0.2,false\n"
    ).encode()
    metadata[key]["size_bytes"] = len(raw_files[key])
    metadata[key]["sha256"] = hashlib.sha256(raw_files[key]).hexdigest()
    report = audit_dataset(index, raw_files, metadata, index_metadata)
    assert report["qualification"]["status"] == "QUARANTINE_ONLY"
    assert report["summary"]["missing_fixture_ids"] == 1


def test_empty_optional_formation_file_is_reported_not_treated_as_zip_corruption() -> None:
    index, raw_files, metadata, index_metadata = _sample_dataset()
    report = audit_dataset(index, raw_files, metadata, index_metadata)
    assert report["qualification"]["status"] == "CANDIDATE_ONLY"
    details = report["leagues"][TARGET_LEAGUES[0]]["details_zip"]
    assert details["valid"] is True
    assert details["files"]["formations.csv"]["rows"] == 0
