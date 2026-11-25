#!/usr/bin/env python3
"""Run the repository's offline test/lint checks and write a Buildkite report."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


REPORT_PATH = Path("ci-reports/buildkite-ci-report.json")


def run_check(name: str, command: list[str]) -> dict[str, Any]:
    print(f"\\n==> {name}: {' '.join(command)}", flush=True)
    completed = subprocess.run(
        command,
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    if completed.stdout:
        print(completed.stdout, end="", flush=True)
    return {
        "status": "passed" if completed.returncode == 0 else "failed",
        "exit_code": completed.returncode,
    }


def main() -> int:
    install = run_check(
        "Install project and development dependencies",
        [sys.executable, "-m", "pip", "install", "-e", ".[dev]"],
    )

    if install["exit_code"] == 0:
        pytest = run_check("Pytest", [sys.executable, "-m", "pytest", "-q"])
        ruff = run_check("Ruff", [sys.executable, "-m", "ruff", "check", "."])
    else:
        pytest = {"status": "not_run", "exit_code": None}
        ruff = {"status": "not_run", "exit_code": None}

    report = {
        "schema_version": 1,
        "platform": "buildkite",
        "commit_sha": os.environ.get("BUILDKITE_COMMIT") or os.environ.get("GITHUB_SHA"),
        "build_number": os.environ.get("BUILDKITE_BUILD_NUMBER"),
        "python_version": sys.version,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dependency_install": install,
        "pytest": pytest,
        "ruff": ruff,
        "overall": "passed"
        if all(
            result["status"] == "passed"
            for result in (install, pytest, ruff)
        )
        else "failed",
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\\n", encoding="utf-8")
    print(f"\\nBuild report written to {REPORT_PATH}", flush=True)
    print(json.dumps(report, indent=2), flush=True)
    return 0 if report["overall"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
