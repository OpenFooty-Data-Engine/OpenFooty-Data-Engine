#!/usr/bin/env python3
"""Regenerate the committed v3 prediction-response golden example.

The example is built from the synthetic ten-match fixture used by the v2
tests. History rows are given an early retrieval time so the as-of opponent
ratings exercise both the rated and unrated paths.
"""
from __future__ import annotations

import csv
import json
import sys
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from openfooty.prediction_response_v3 import build_prediction_response_v3  # noqa: E402
from tests.test_prediction_response_v2 import NOW, request, setup_inputs  # noqa: E402

TARGET_FIXTURE_ID = "legacy-fixture-1"
EARLY_RETRIEVAL = "2026-09-01T00:00:00Z"
OUTPUT = ROOT / "contracts" / "examples" / "prediction-data-response.v3.example.json"


class _Monkeypatch:
    def setattr(self, obj, name, value):
        setattr(obj, name, value)


def _early_retrieval(path: Path) -> None:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames
        rows = list(reader)
    for row in rows:
        if row.get("fixture_id") != TARGET_FIXTURE_ID:
            row["retrieved_at_utc"] = EARLY_RETRIEVAL
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _write_seasons(path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["competition_id", "season_id", "start_date", "end_date"]
        )
        writer.writeheader()
        writer.writerows(
            [
                {
                    "competition_id": "eng-pl",
                    "season_id": "eng-pl:2025-26",
                    "start_date": "2025-08-01",
                    "end_date": "2026-05-31",
                },
                {
                    "competition_id": "eng-pl",
                    "season_id": "eng-pl:2026-27",
                    "start_date": "2026-08-01",
                    "end_date": "2027-05-31",
                },
            ]
        )


def main() -> int:
    with TemporaryDirectory() as directory:
        tmp_path = Path(directory)
        data_dir, paths = setup_inputs(tmp_path, _Monkeypatch(), include_history=True)
        for name in ("fixtures.csv", "results.csv", "match_statistics.csv"):
            _early_retrieval(data_dir / name)
        _write_seasons(data_dir / "seasons.csv")
        response = build_prediction_response_v3(
            request(),
            data_dir=data_dir,
            team_registry_path=paths["team"],
            fixture_registry_path=paths["fixture"],
            schedule_evidence_path=paths["schedule"],
            freshness_limit_hours=24,
            now=datetime.fromisoformat(NOW.replace("Z", "+00:00")),
            snapshot_metadata={"run_id": "v3-example", "artifact_id": "v3-example", "head_sha": "a" * 40},
        )
    OUTPUT.write_text(json.dumps(response, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
