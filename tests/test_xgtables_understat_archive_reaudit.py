from __future__ import annotations

import hashlib
import io
import json
import zipfile
from pathlib import Path

import openfooty.xgtables_understat_file_audit as audit_module
import openfooty.xgtables_understat_archive_reaudit as reaudit_module
from openfooty.xgtables_understat_file_audit import (
    DETAILS_CSV_REQUIRED_COLUMNS,
    TARGET_FILES,
    TARGET_LEAGUES,
)


def _details_zip() -> bytes:
    buffer = io.BytesIO()
    core = {
        "match-events.csv",
        "match-statistics.csv",
        "player-match-histories.csv",
        "team-match-logs.csv",
    }
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("README.txt", "Understat archive\n")
        for filename, columns in DETAILS_CSV_REQUIRED_COLUMNS.items():
            header = ",".join(columns)
            if filename in core:
                archive.writestr(filename, f"{header}\n{','.join('1' for _ in columns)}\n")
            else:
                archive.writestr(filename, f"{header}\n")
    return buffer.getvalue()


def test_reaudit_updates_coverage_without_provider_requests(
    tmp_path: Path,
    monkeypatch,
) -> None:
    index = {"seasons": []}
    metadata = {}
    raw = {}
    for league in TARGET_LEAGUES:
        index["seasons"].append({
            "league": league,
            "season": 2025,
            "fixtures": 1,
            "maps": 1,
            "shots": 1,
            "downloads": {
                filename: f"{league}/2025/{filename}"
                for filename in TARGET_FILES
            },
        })
        bodies = {
            "fixtures.csv": (
                "match_id,date,home_team,away_team,home_goals,away_goals,home_xg,away_xg\n"
                "1,2025-08-15,Alpha FC,Beta FC,1,0,0.8,0.2\n"
            ).encode(),
            "shots.csv": (
                "match_id,shot_id,minute,player,team,x,y,xg,result\n"
                "1,1,20,Player One,Alpha FC,0.5,0.5,0.1,Goal\n"
            ).encode(),
            "details.zip": _details_zip(),
        }
        for filename, body in bodies.items():
            key = f"{league}|{filename}"
            raw[key] = body
            metadata[key] = {
                "http_status": 200,
                "size_bytes": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
            }
            destination = tmp_path / "raw" / league / filename
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(body)

    index_bytes = json.dumps(index).encode()
    index_hash = hashlib.sha256(index_bytes).hexdigest()
    monkeypatch.setattr(audit_module, "INDEX_SHA256", index_hash)
    monkeypatch.setattr(reaudit_module, "INDEX_SHA256", index_hash)
    (tmp_path / "index.json").write_bytes(index_bytes)
    (tmp_path / "metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
    original = {
        "retrieved_at_utc": "2026-11-26T11:52:45Z",
        "retrieval": {"files_saved": 15},
        "index": {
            "http_status": 200,
            "sha256": index_hash,
            "size_bytes": len(index_bytes),
        },
        "qualification": {"status": "QUARANTINE_ONLY"},
    }
    (tmp_path / "report.json").write_text(json.dumps(original), encoding="utf-8")

    report = reaudit_module.reaudit(tmp_path)

    assert report["re_audit"]["provider_requests_made"] == 0
    assert report["audit"]["summary"]["file_hashes_and_sizes_valid"] is True
    assert report["qualification"]["status"] == "CANDIDATE_ONLY"
    assert report["feature_coverage"]["totals"]["fixtures"] == 5
    assert report["feature_coverage"]["totals"]["shots"] == 5
    assert (tmp_path / "report.md").is_file()
