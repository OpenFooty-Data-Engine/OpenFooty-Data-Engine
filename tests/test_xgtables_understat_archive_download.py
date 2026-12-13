from __future__ import annotations

import hashlib
import io
import json
import zipfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit

import openfooty.xgtables_understat_file_audit as audit_module
import openfooty.xgtables_understat_archive_download as download_module
from openfooty.xgtables_understat_archive_download import (
    ARCHIVE_BASE_URL,
    INDEX_URL,
    collect,
)
from openfooty.xgtables_understat_file_audit import (
    DETAILS_CSV_REQUIRED_COLUMNS,
    TARGET_FILES,
    TARGET_LEAGUES,
)


class FakeResponse:
    def __init__(self, body: bytes, url: str, content_type: str = "text/csv") -> None:
        self.body = body
        self.url = url
        self.status = 200
        self.headers = {
            "Content-Type": content_type,
            "Content-Length": str(len(body)),
            "ETag": '"fixture-etag"',
            "Last-Modified": "Thu, 26 Nov 2026 00:00:00 GMT",
            "Date": "Thu, 26 Nov 2026 00:00:00 GMT",
        }

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, _size: int = -1) -> bytes:
        return self.body

    def geturl(self) -> str:
        return self.url


def _zip_bytes() -> bytes:
    buffer = io.BytesIO()
    core_files = {
        "match-events.csv",
        "match-statistics.csv",
        "player-match-histories.csv",
        "team-match-logs.csv",
    }
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("README.txt", "Understat archive\n")
        for filename, columns in DETAILS_CSV_REQUIRED_COLUMNS.items():
            header = ",".join(columns)
            if filename in core_files:
                row = ",".join("1" for _ in columns)
                archive.writestr(filename, f"{header}\n{row}\n")
            else:
                archive.writestr(filename, f"{header}\n")
    return buffer.getvalue()


def _fixture_files():
    fixtures = (
        "match_id,date,home_team,away_team,home_goals,away_goals,home_xg,away_xg,totals_unreliable\n"
        "1,2025-08-15,Alpha FC,Beta FC,1,0,0.8,0.2,false\n"
    ).encode()
    shots = (
        "match_id,shot_id,minute,player,team,x,y,xg,result,situation,shot_type,assist,last_action\n"
        "1,1,20,Player One,Alpha FC,50,50,0.1,Goal,OpenPlay,RightFoot,Player Two,Pass\n"
    ).encode()
    return {
        "fixtures.csv": fixtures,
        "shots.csv": shots,
        "details.zip": _zip_bytes(),
    }


def _index_and_files():
    index = {"seasons": []}
    files = {}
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
        for filename, body in _fixture_files().items():
            files[f"{league}/2025/{filename}"] = body
    return index, files


def _configure(monkeypatch, index_bytes: bytes) -> None:
    digest = hashlib.sha256(index_bytes).hexdigest()
    monkeypatch.setattr(download_module, "INDEX_SHA256", digest)
    monkeypatch.setattr(audit_module, "INDEX_SHA256", digest)
    monkeypatch.setattr(download_module, "require_source_operation", lambda *_args: None)
    monkeypatch.setattr(
        download_module,
        "source_permission_snapshot",
        lambda _source: {"private_use_allowed": True},
    )


def test_archive_file_retrieval_fetches_index_and_each_target_once(
    tmp_path: Path,
    monkeypatch,
) -> None:
    index, files = _index_and_files()
    index_bytes = json.dumps(index).encode()
    _configure(monkeypatch, index_bytes)
    calls = []

    def fake_opener(request, timeout):
        calls.append((request.full_url, timeout))
        if request.full_url == INDEX_URL:
            return FakeResponse(index_bytes, INDEX_URL, "application/json")
        relative = request.full_url.removeprefix(ARCHIVE_BASE_URL)
        return FakeResponse(files[relative], request.full_url)

    report = collect(tmp_path, opener=fake_opener)
    assert report["retrieval"]["request_count"] == 16
    assert report["retrieval"]["files_saved"] == 15
    assert report["retrieval"]["retry_count"] == 0
    assert report["qualification"]["status"] == "CANDIDATE_ONLY"
    assert len(calls) == 16
    assert all(urlsplit(url).hostname == "www.xgtables.io" for url, _ in calls)
    assert (tmp_path / "raw" / "epl" / "fixtures.csv").exists()
    assert (tmp_path / "report.json").exists()


def test_http_429_stops_retrieval_without_retry(tmp_path: Path, monkeypatch) -> None:
    index, _files = _index_and_files()
    index_bytes = json.dumps(index).encode()
    _configure(monkeypatch, index_bytes)
    calls = []

    def fake_opener(request, timeout):
        calls.append(request.full_url)
        if request.full_url == INDEX_URL:
            return FakeResponse(index_bytes, INDEX_URL, "application/json")
        raise HTTPError(request.full_url, 429, "Too Many Requests", {}, io.BytesIO(b""))

    report = collect(tmp_path, opener=fake_opener)
    assert report["retrieval"]["request_count"] == 2
    assert report["retrieval"]["files_saved"] == 0
    assert report["retrieval"]["retry_count"] == 0
    assert report["retrieval"]["stop_reason"] == "provider_http_429_stop_without_retry"
    assert len(calls) == 2
    assert report["qualification"]["status"] == "QUARANTINE_ONLY"


def test_unsafe_index_path_stops_before_file_requests(tmp_path: Path, monkeypatch) -> None:
    index, _files = _index_and_files()
    index["seasons"][0]["downloads"]["fixtures.csv"] = "../../outside.csv"
    index_bytes = json.dumps(index).encode()
    _configure(monkeypatch, index_bytes)
    calls = []

    def fake_opener(request, timeout):
        calls.append(request.full_url)
        return FakeResponse(index_bytes, INDEX_URL, "application/json")

    report = collect(tmp_path, opener=fake_opener)
    assert report["retrieval"]["request_count"] == 1
    assert len(calls) == 1
    assert "index_path_validation_error" in report["retrieval"]["stop_reason"]
    assert report["qualification"]["status"] == "QUARANTINE_ONLY"
