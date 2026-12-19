"""End-to-end CLI test for the ANDE CSV exchange (AT-15)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _env() -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(ROOT / "src"), str(ROOT), env.get("PYTHONPATH", "")]
    )
    return env


def _run(*args: str) -> dict:
    completed = subprocess.run(
        [sys.executable, "-m", "openfooty.cli", *args],
        cwd=ROOT,
        env=_env(),
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr + completed.stdout
    return json.loads(completed.stdout)


def test_cli_export_import_round_trip(tmp_path):
    queue = {
        "items": [{
            "dataset": "fixtures",
            "entity_key": "openfootball:fixture:1",
            "field_name": "venue",
            "state": "MISSING",
            "current_value": "",
            "evidence": [{
                "evidence_id": "EV-VENUE",
                "source_id": "premierleague",
                "source_name": "Premier League",
                "url": "https://www.premierleague.com/fixtures/1",
                "quote": "Venue: Example Stadium",
                "retrieved_at_utc": "2026-12-01T00:00:00Z",
            }],
        }]
    }
    queue_path = tmp_path / "queue.json"
    queue_path.write_text(json.dumps(queue), encoding="utf-8")

    exported = _run(
        "csv-export", "--queue", str(queue_path), "--output", str(tmp_path / "out"),
        "--competition", "eng-premier-league", "--season", "2026-27",
    )
    assert exported["status"] == "EXPORTED"
    package = Path(exported["package"])
    assert package.exists()

    imported = _run("csv-import", str(package), "--output", str(tmp_path / "data"))
    assert imported["status"] == "IMPORTED"
    assert imported["canonical_touched"] is False
    assert imported["candidate_rows"] == 0
    assert imported["unresolved"] == 1
    assert not (tmp_path / "data" / "fixtures.csv").exists()
