import json
import sys

from openfooty import cli


def test_coverage_report_cli_writes_valid_json(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    output = data_dir / "current_season_coverage.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "openfooty",
            "coverage-report",
            "--data-dir",
            str(data_dir),
            "--output",
            str(output),
            "--season",
            "2026-27",
        ],
    )

    cli.main()

    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["summary"]["current_season"] == "2026-27"
    assert report["summary"]["competitions_observed"] == 0
