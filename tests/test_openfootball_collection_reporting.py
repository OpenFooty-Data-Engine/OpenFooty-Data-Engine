import json
import sys
from pathlib import Path

import pytest


def _run_collection(monkeypatch, tmp_path, *, fail=False):
    import openfooty.cli as cli

    class FakeSource:
        SOURCE_ID = "openfootball_football_json"

        def __init__(self, *args, **kwargs):
            pass

        def fetch_raw_file(self, path, ref):
            if fail:
                raise RuntimeError("synthetic retrieval failure")
            return json.dumps({
                "name": "Premier League",
                "matches": [{
                    "date": "2026-11-28",
                    "time": "15:00",
                    "team1": "Arsenal",
                    "team2": "Chelsea",
                    "score": {"ft": [2, 1]},
                }],
            }).encode()

        @staticmethod
        def source_url(path, ref):
            return f"https://example.invalid/{ref}/{path}"

    class FakeQuarantine:
        def __init__(self, *args, **kwargs):
            pass

        def retain(self, **kwargs):
            return {"payload_sha256": "a" * 64}

    monkeypatch.setattr(cli, "_load_catalogue", lambda: {
        "ref": "master",
        "competitions": [{
            "path": "2026-27/en.1.json",
            "competition_id": "premier-league",
            "season_id": "2026-27",
            "country": "England",
            "name": "Premier League",
        }],
    })
    monkeypatch.setattr(
        "openfooty.adapters.openfootball_git.OpenFootballGitSource", FakeSource
    )
    monkeypatch.setattr("openfooty.quarantine.QuarantineStore", FakeQuarantine)
    monkeypatch.setattr("openfooty.source_control.require_source_operation", lambda *a, **k: None)

    progress = tmp_path / "processed" / "openfootball_collection_progress.json"
    monkeypatch.setattr(sys, "argv", [
        "openfooty", "collect-openfootball",
        "--data-dir", str(tmp_path / "quarantine"),
        "--progress-file", str(progress),
    ])
    if fail:
        with pytest.raises(RuntimeError, match="synthetic retrieval failure"):
            cli.main()
    else:
        cli.main()
    return json.loads(progress.read_text(encoding="utf-8"))


def test_openfootball_collection_writes_successful_progress_metrics(monkeypatch, tmp_path):
    report = _run_collection(monkeypatch, tmp_path)
    assert report["status"] == "SUCCEEDED"
    assert report["source_files_attempted"] == 1
    assert report["source_files_succeeded"] == 1
    assert report["source_files_failed"] == 0
    assert report["fixture_records_observed"] == 1
    assert report["result_records_observed"] == 1
    assert report["team_records_observed"] == 2
    assert report["raw_bytes_observed"] > 0
    assert report["payloads"][0]["payload_sha256"] == "a" * 64


def test_openfootball_collection_records_failed_file_read(monkeypatch, tmp_path):
    report = _run_collection(monkeypatch, tmp_path, fail=True)
    assert report["status"] == "FAILED"
    assert report["source_files_attempted"] == 1
    assert report["source_files_succeeded"] == 0
    assert report["source_files_failed"] == 1
    assert report["errors"][0]["path"] == "2026-27/en.1.json"
