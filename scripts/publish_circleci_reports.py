#!/usr/bin/env python3
"""Publish the latest CircleCI test reports to the dedicated ci-reports branch."""

from __future__ import annotations

import base64
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


API_ROOT = "https://api.github.com"
REPORT_BRANCH = "ci-reports"
REPORT_FILES = {
    "test-results/junit.xml": "latest/junit.xml",
    "test-results/ruff-report.json": "latest/ruff-report.json",
    "circleci-monitor/circleci-status.json": "circleci-monitor/latest/circleci-status.json",
    "circleci-monitor/README.md": "circleci-monitor/latest/README.md",
}


def api_request(token: str, method: str, path: str, payload: dict | None = None):
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(
        f"{API_ROOT}{path}",
        data=body,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
            "User-Agent": "OpenFooty-CircleCI-Report-Publisher",
        },
    )
    try:
        with urlopen(request, timeout=30) as response:
            content = response.read()
            return json.loads(content) if content else {}
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"GitHub API returned HTTP {exc.code}: {detail[:500]}"
        ) from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach GitHub API: {exc.reason}") from exc


def existing_blob_sha(token: str, repository: str, path: str) -> str | None:
    encoded_path = "/".join(
        quote(part, safe="")
        for part in path.split("/")
    )
    try:
        result = api_request(
            token,
            "GET",
            f"/repos/{repository}/contents/{encoded_path}?ref={REPORT_BRANCH}",
        )
    except RuntimeError as exc:
        if "HTTP 404" in str(exc):
            return None
        raise
    return result.get("sha")


def publish_file(
    token: str, repository: str, source_path: Path, target_path: str, commit: str
) -> None:
    encoded_path = "/".join(
        quote(part, safe="")
        for part in target_path.split("/")
    )
    payload = {
        "message": f"ci: update latest reports for {commit[:12]}",
        "content": base64.b64encode(source_path.read_bytes()).decode("ascii"),
        "branch": REPORT_BRANCH,
    }
    sha = existing_blob_sha(token, repository, target_path)
    if sha:
        payload["sha"] = sha
    api_request(
        token,
        "PUT",
        f"/repos/{repository}/contents/{encoded_path}",
        payload,
    )
    print(f"Published {target_path}")


def main() -> int:
    token = os.environ.get("GH_REPORTS_TOKEN", "").strip()
    repository = os.environ.get("CIRCLE_PROJECT_USERNAME", "")
    project_name = os.environ.get("CIRCLE_PROJECT_REPONAME", "")
    repository = f"{repository}/{project_name}" if repository and project_name else ""
    commit = os.environ.get("CIRCLE_SHA1", "")

    if not token:
        print("GH_REPORTS_TOKEN is not configured; skipping GitHub report publishing.")
        return 0
    if not repository or not commit:
        print("Required CircleCI repository/commit metadata is missing.", file=sys.stderr)
        return 1

    for required_report in ("test-results/junit.xml", "test-results/ruff-report.json"):
        if not Path(required_report).is_file():
            print(f"Expected test report is missing: {required_report}", file=sys.stderr)
            return 1

    available_reports = {
        source: target
        for source, target in REPORT_FILES.items()
        if Path(source).is_file()
    }
    metadata = {
        "repository": repository,
        "commit": commit,
        "branch": os.environ.get("CIRCLE_BRANCH", ""),
        "workflow_id": os.environ.get("CIRCLE_WORKFLOW_ID", ""),
        "build_number": os.environ.get("CIRCLE_BUILD_NUM", ""),
        "published_at": datetime.now(timezone.utc).isoformat(),
        "reports": list(available_reports.values()),
    }
    metadata_path = Path("test-results/run-metadata.json")
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
    )

    try:
        # Confirm that the dedicated archive branch exists before attempting writes.
        api_request(token, "GET", f"/repos/{repository}/git/ref/heads/{REPORT_BRANCH}")
        for source, target in available_reports.items():
            publish_file(token, repository, Path(source), target, commit)
        publish_file(
            token,
            repository,
            metadata_path,
            "latest/run-metadata.json",
            commit,
        )
    except RuntimeError as exc:
        print(f"Report publishing failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
