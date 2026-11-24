#!/usr/bin/env python3
"""Run the exact same offline test/lint gate on GitHub Actions and CircleCI.

The JSON report is intentionally platform-neutral apart from metadata, so the
pytest and Ruff exit codes can be compared for the same commit SHA.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "test-results"


def run(command: list[str], output: Path) -> int:
    completed = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    output.write_text(completed.stdout, encoding="utf-8")
    return completed.returncode


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    junit = RESULTS / "junit.xml"
    ruff_json = RESULTS / "ruff-report.json"

    pytest_exit = run(
        [sys.executable, "-m", "pytest", "-q", f"--junitxml={junit}"],
        RESULTS / "pytest.log",
    )
    if not junit.exists():
        junit.write_text("<testsuites />\n", encoding="utf-8")

    ruff_exit = run(
        [sys.executable, "-m", "ruff", "check", ".", "--output-format=json"],
        ruff_json,
    )
    try:
        ruff_diagnostics = json.loads(ruff_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        ruff_diagnostics = None

    commit = (
        os.environ.get("GITHUB_SHA")
        or os.environ.get("CIRCLE_SHA1")
        or os.environ.get("CI_COMMIT_SHA")
        or ""
    )
    report = {
        "schema_version": 1,
        "report_type": "openfooty_ci_parity",
        "commit_sha": commit,
        "platform": os.environ.get("CI_PLATFORM", "unknown"),
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "python_version": sys.version.split()[0],
        "checks": {
            "pytest": {"command": "python -m pytest -q", "exit_code": pytest_exit},
            "ruff": {
                "command": "python -m ruff check .",
                "exit_code": ruff_exit,
                "diagnostic_count": (
                    len(ruff_diagnostics) if isinstance(ruff_diagnostics, list) else None
                ),
            },
        },
        "parity": {
            "passed": pytest_exit == 0 and ruff_exit == 0,
            "result": "passed" if pytest_exit == 0 and ruff_exit == 0 else "failed",
        },
    }
    (RESULTS / "ci-parity.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["parity"]["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
