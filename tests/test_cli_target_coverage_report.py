import json
import sys

from openfooty import cli


def test_target_coverage_report_cli_runs_and_lists_all_configured_targets(tmp_path, monkeypatch):
    data_dir = tmp_path / "empty-snapshot"
    output = tmp_path / "reports" / "target-coverage.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "openfooty",
            "target-coverage-report",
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
    assert report["summary"]["configured_competitions"] == 20
    assert report["summary"]["documented_source_assessments"] == 20
    assert report["summary"]["competitions_with_observations"] == 0
    assert report["summary"]["competitions_without_observations"] == 20
    assert all(
        row["observed_status"] == "NOT_OBSERVED"
        for row in report["competitions"]
    )
