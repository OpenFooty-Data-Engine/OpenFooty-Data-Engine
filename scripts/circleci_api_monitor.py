#!/usr/bin/env python3
"""Collect recent CircleCI pipeline/job metadata without exporting raw console logs.

Raw job logs can contain credentials or personal data. This monitor records job
statuses, timestamps, identifiers, failed step names and authenticated CircleCI
web URLs; full console output remains in CircleCI behind its normal access controls.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

API = "https://circleci.com/api/v2"
V1_API = "https://circleci.com/api/v1.1"


def get_json(url: str, token: str, *, v1: bool = False):
    headers = {
        "Accept": "application/json",
        "Circle-Token": token,
        "User-Agent": "OpenFooty-CircleCI-Monitor/1.0",
    }
    request = Request(url, headers=headers)
    try:
        with urlopen(request, timeout=30) as response:
            raw = response.read()
            return json.loads(raw.decode("utf-8")) if raw else {}
    except HTTPError as exc:
        # Never include request headers or the token in error output.
        detail = exc.read(500).decode("utf-8", errors="replace")
        raise RuntimeError(f"CircleCI API returned HTTP {exc.code}: {detail}") from exc
    except (URLError, TimeoutError) as exc:
        raise RuntimeError(f"CircleCI API request failed: {exc}") from exc


def paginated(url: str, token: str, collection: str, max_pages: int = 3):
    items = []
    next_token = None
    for _ in range(max_pages):
        page_url = url
        if next_token:
            separator = "&" if "?" in page_url else "?"
            page_url += separator + urlencode({"page-token": next_token})
        payload = get_json(page_url, token)
        items.extend(payload.get(collection, []))
        next_token = payload.get("next_page_token")
        if not next_token:
            break
    return items


def collect_failed_step_names(project_parts: list[str], job_number, token: str):
    if not job_number or len(project_parts) != 3:
        return []
    vcs, org, project = project_parts
    path = "/".join(quote(part, safe="") for part in (vcs, org, project))
    url = f"{V1_API}/project/{path}/{job_number}"
    try:
        build = get_json(url, token, v1=True)
    except RuntimeError:
        return []
    failed = []
    for step in build.get("steps", []):
        for action in step.get("actions", []):
            status = str(action.get("status", "")).lower()
            exit_code = action.get("exit_code")
            if status in {"failed", "failed_to_run", "timedout"} or (
                exit_code not in (None, 0, "0")
            ):
                failed.append({
                    "step": action.get("name") or action.get("step") or "unnamed step",
                    "status": status or "unknown",
                    "exit_code": exit_code,
                })
    return failed


def project_slug() -> str:
    """Resolve the current CircleCI project, allowing an explicit override."""
    explicit_slug = os.environ.get("CIRCLECI_PROJECT_SLUG", "").strip()
    if explicit_slug:
        return explicit_slug
    owner = os.environ.get("CIRCLE_PROJECT_USERNAME", "jacksonader003-ship-it").strip()
    project = os.environ.get("CIRCLE_PROJECT_REPONAME", "OpenFooty-Data-Engine").strip()
    return f"gh/{owner}/{project}"


def main() -> int:
    token = os.environ.get("CIRCLECI_API_TOKEN", "").strip()
    slug = project_slug()
    branch = os.environ.get("CIRCLECI_BRANCH", os.environ.get("CIRCLE_BRANCH", "main")).strip()
    limit = min(max(int(os.environ.get("CIRCLECI_PIPELINE_LIMIT", "15")), 1), 50)
    if not token:
        print("Missing CIRCLECI_API_TOKEN in CircleCI project environment variables.", file=sys.stderr)
        return 2
    parts = slug.split("/")
    if len(parts) != 3:
        print("CIRCLECI_PROJECT_SLUG must be provider/organization/project.", file=sys.stderr)
        return 2

    encoded_slug = quote(slug, safe="/")
    pipeline_url = f"{API}/project/{encoded_slug}/pipeline?{urlencode({'branch': branch})}"
    pipelines = paginated(pipeline_url, token, "items", max_pages=5)[:limit]
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "project_slug": slug,
        "branch_filter": branch,
        "pipeline_count": len(pipelines),
        "pipelines": [],
    }

    for pipeline in pipelines:
        pipeline_id = pipeline.get("id")
        pipeline_item = {
            "id": pipeline_id,
            "number": pipeline.get("number"),
            "state": pipeline.get("state"),
            "created_at": pipeline.get("created_at"),
            "updated_at": pipeline.get("updated_at"),
            "revision": (pipeline.get("vcs") or {}).get("revision"),
            "branch": (pipeline.get("vcs") or {}).get("branch"),
            "workflows": [],
        }
        if pipeline_id:
            workflows_url = f"{API}/pipeline/{quote(str(pipeline_id), safe='')}/workflow"
            workflows = paginated(workflows_url, token, "items")
            for workflow in workflows:
                workflow_id = workflow.get("id")
                workflow_item = {
                    "id": workflow_id,
                    "name": workflow.get("name"),
                    "status": workflow.get("status"),
                    "created_at": workflow.get("created_at"),
                    "stopped_at": workflow.get("stopped_at"),
                    "jobs": [],
                }
                if workflow_id:
                    jobs_url = f"{API}/workflow/{quote(str(workflow_id), safe='')}/job"
                    jobs = paginated(jobs_url, token, "items")
                    for job in jobs:
                        status = job.get("status")
                        job_item = {
                            "id": job.get("id"),
                            "name": job.get("name"),
                            "job_number": job.get("job_number"),
                            "status": status,
                            "type": job.get("type"),
                            "started_at": job.get("started_at"),
                            "stopped_at": job.get("stopped_at"),
                            "web_url": job.get("web_url"),
                        }
                        if status in {"failed", "timedout", "unauthorized"}:
                            job_item["failed_steps"] = collect_failed_step_names(
                                parts, job.get("job_number"), token
                            )
                        workflow_item["jobs"].append(job_item)
                pipeline_item["workflows"].append(workflow_item)
        report["pipelines"].append(pipeline_item)

    out = Path("circleci-monitor")
    out.mkdir(parents=True, exist_ok=True)
    (out / "circleci-status.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    lines = [
        "# CircleCI monitoring report",
        "",
        f"- Generated: {report['generated_at']}",
        f"- Project: `{slug}`",
        f"- Branch filter: `{branch}`",
        f"- Pipelines collected: {len(pipelines)}",
        "",
    ]
    for pipeline in report["pipelines"]:
        lines += [
            f"## Pipeline #{pipeline.get('number')} — {pipeline.get('state', 'unknown')}",
            f"- Commit: `{(pipeline.get('revision') or 'unknown')[:12]}`",
            f"- Created: {pipeline.get('created_at', 'unknown')}",
        ]
        for workflow in pipeline["workflows"]:
            lines.append(f"### {workflow.get('name', 'workflow')} — {workflow.get('status', 'unknown')}")
            for job in workflow["jobs"]:
                label = f"- **{job.get('name', 'job')}**: {job.get('status', 'unknown')}"
                if job.get("job_number") is not None:
                    label += f" (job #{job['job_number']})"
                if job.get("web_url"):
                    label += f" — [Open CircleCI job]({job['web_url']})"
                lines.append(label)
                for step in job.get("failed_steps", []):
                    lines.append(
                        f"  - Failed step: {step['step']} "
                        f"(status: {step['status']}, exit: {step['exit_code']})"
                    )
        lines.append("")
    (out / "README.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(f"Collected {len(pipelines)} CircleCI pipelines for {slug} ({branch}).")
    print(f"Reports written to {out}/")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
