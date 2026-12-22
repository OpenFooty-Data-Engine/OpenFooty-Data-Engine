"""Bounded, read-only GOAL API history/statistics endpoint probe."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from . import source_control

BASE_URL = "https://api.goal-api.com/v1"
DEFAULT_TEAM_A = "cmr7hvaw43yv8rx0660amc6is"  # Everton, retained 2026-12-06 fixture artifact
DEFAULT_TEAM_B = "cmr7hvaw63yvarx06ut7n85z0"  # Fulham, retained 2026-12-06 fixture artifact
DEFAULT_FIXTURE = "cmu74jmj3p3u8qu07wiaw9f4i"
MAX_REQUESTS = 6
REQUEST_GAP_SECONDS = 0.25


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _data(payload: dict[str, Any]) -> Any:
    for key in ("data", "results", "statistics", "lineups"):
        if key in payload:
            return payload[key]
    return None


def summarize_payload(payload: dict[str, Any]) -> dict[str, Any]:
    data = _data(payload)
    if isinstance(data, list):
        records = data
        count = len(data)
        data_type = "array"
    elif isinstance(data, dict):
        records = [data]
        count = 1
        data_type = "object"
    elif data is None:
        records = []
        count = None
        data_type = "missing"
    else:
        records = []
        count = None
        data_type = type(data).__name__
    samples = []
    for record in records[:10]:
        if isinstance(record, dict):
            samples.append({key: record.get(key) for key in (
                "id", "fixtureId", "matchId", "date", "kickoffUtc", "status",
                "homeTeam", "awayTeam", "homeScore", "awayScore", "score",
                "team", "teamId", "name", "type", "statistics", "pagination"
            ) if key in record})
        else:
            samples.append({"value_type": type(record).__name__})
    return {
        "top_level_keys": sorted(payload.keys()),
        "data_type": data_type,
        "data_count": count,
        "data_keys": sorted(data.keys()) if isinstance(data, dict) else [],
        "sample_record_keys": sorted(records[0].keys()) if records and isinstance(records[0], dict) else [],
        "sample_records": samples,
        "pagination": payload.get("pagination"),
    }


class ProbeClient:
    def __init__(
        self,
        api_key: str,
        output: Path,
        cap: int = MAX_REQUESTS,
        opener: Callable[..., Any] | None = None,
        sleep: Callable[[float], None] = time.sleep,
        gap: float = REQUEST_GAP_SECONDS,
    ) -> None:
        if not 1 <= cap <= MAX_REQUESTS:
            raise ValueError(f"request cap must be between 1 and {MAX_REQUESTS}")
        self.api_key = api_key
        self.cap = cap
        self.opener = opener or urllib.request.urlopen
        self.sleep = sleep
        self.gap = gap
        self.requests = 0
        self.last_request_at = 0.0
        self.stopped = False
        self.stop_reason: str | None = None
        self.raw_dir = output / "raw"
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.manifest: list[dict[str, Any]] = []

    def get_json(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any] | None:
        if self.requests >= self.cap:
            self.stopped, self.stop_reason = True, "LOCAL_REQUEST_CAP"
            return None
        wait = self.gap - (time.monotonic() - self.last_request_at)
        if self.requests and wait > 0:
            self.sleep(wait)
        query = urllib.parse.urlencode(params or {})
        url = f"{BASE_URL}{path}" + (f"?{query}" if query else "")
        request = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Accept": "application/json",
                "User-Agent": "OpenFooty-Data-Engine/0.1",
            },
        )
        self.requests += 1
        self.last_request_at = time.monotonic()
        try:
            response = self.opener(request, timeout=25)
            status = getattr(response, "status", 200)
            headers = {str(k).lower(): v for k, v in dict(getattr(response, "headers", {})).items()}
            body = response.read()
        except urllib.error.HTTPError as exc:
            status = exc.code
            headers = {str(k).lower(): v for k, v in dict(exc.headers or {}).items()}
            body = exc.read()
        except Exception as exc:  # network/TLS/timeout
            self.manifest.append({
                "request_number": self.requests, "path": path, "query": params or {},
                "retrieved_at_utc": utc_now(), "error_type": type(exc).__name__,
                "error": str(exc)[:250],
            })
            self.stopped, self.stop_reason = True, "NETWORK_ERROR"
            return None

        digest = hashlib.sha256(body).hexdigest()
        filename = f"{self.requests:02d}_{digest[:12]}.json"
        (self.raw_dir / filename).write_bytes(body)
        item = {
            "request_number": self.requests,
            "path": path,
            "query": params or {},
            "http_status": status,
            "raw_file": f"raw/{filename}",
            "response_sha256": digest,
            "response_bytes": len(body),
            "retrieved_at_utc": utc_now(),
            "rate_limit_limit": headers.get("x-ratelimit-limit"),
            "rate_limit_remaining": headers.get("x-ratelimit-remaining"),
            "rate_limit_reset": headers.get("x-ratelimit-reset"),
        }
        self.manifest.append(item)

        if status in {401, 403, 429}:
            self.stopped = True
            self.stop_reason = f"HTTP_{status}"
            return None
        if status >= 500:
            self.stopped = True
            self.stop_reason = f"HTTP_{status}_SERVER_ERROR"
            return None
        if not 200 <= status < 300:
            item["endpoint_error"] = f"HTTP_{status}"
            return {"_probe_http_status": status, "_raw_sha256": digest}

        try:
            payload = json.loads(body)
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.stopped, self.stop_reason = True, "INVALID_JSON"
            item["endpoint_error"] = "INVALID_JSON"
            return None
        if not isinstance(payload, dict):
            self.stopped, self.stop_reason = True, "INVALID_JSON_OBJECT"
            item["endpoint_error"] = "INVALID_JSON_OBJECT"
            return None
        item["response_summary"] = summarize_payload(payload)
        return payload


def probe(
    api_key: str | None,
    output_dir: str | Path,
    *,
    team_a_id: str = DEFAULT_TEAM_A,
    team_b_id: str = DEFAULT_TEAM_B,
    fixture_id: str = DEFAULT_FIXTURE,
    request_cap: int = MAX_REQUESTS,
    opener: Callable[..., Any] | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {
        "schema_version": 1,
        "provider": "GOAL API",
        "probe": "history_statistics_lineups",
        "generated_at_utc": utc_now(),
        "status": "BLOCKED_SECRET_MISSING" if not api_key else "RUNNING",
        "request_cap": request_cap,
        "requests_attempted": 0,
        "targets": {"team_a_id": team_a_id, "team_b_id": team_b_id, "fixture_id": fixture_id},
        "endpoints": [],
        "request_manifest": [],
        "stop_reason": None,
        "decision": {
            "storage": "QUARANTINE_ONLY",
            "canonical_ingestion": False,
            "provider_promotion": False,
            "training": False,
            "prediction_use": False,
            "identity_link_approval": False,
        },
    }
    if not api_key:
        report["limitations"] = ["GOAL_API_KEY is missing; no network requests were sent."]
        return report
    try:
        source_control.require_source_operation("goal-api", "technical_evaluation")
    except source_control.SourceControlError as exc:
        report["status"] = getattr(exc, "status", "SKIPPED_SOURCE_CONTROL") or "SKIPPED_SOURCE_CONTROL"
        report["stop_reason"] = str(exc)
        report["limitations"] = ["Source-control policy denied technical evaluation; no network requests were sent."]
        return report

    client = ProbeClient(api_key, output, request_cap, opener=opener, sleep=sleep)
    requests = [
        ("team_a_recent_results", f"/teams/{team_a_id}/results", {"limit": 10, "offset": 0}),
        ("team_b_recent_results", f"/teams/{team_b_id}/results", {"limit": 10, "offset": 0}),
        ("team_a_statistics", f"/teams/{team_a_id}/statistics", {}),
        ("team_b_statistics", f"/teams/{team_b_id}/statistics", {}),
        ("fixture_statistics", f"/fixtures/{fixture_id}/statistics", {}),
        ("fixture_lineups", f"/fixtures/{fixture_id}/lineups", {}),
    ]
    for label, path, params in requests:
        if client.stopped or client.requests >= request_cap:
            break
        payload = client.get_json(path, params)
        manifest = client.manifest[-1] if client.manifest else {}
        endpoint = {"name": label, "path": path, "query": params, **{
            key: manifest.get(key) for key in (
                "http_status", "raw_file", "response_sha256", "response_bytes",
                "retrieved_at_utc", "rate_limit_limit", "rate_limit_remaining",
                "rate_limit_reset", "endpoint_error", "error_type", "error"
            ) if key in manifest
        }}
        if isinstance(payload, dict) and "_probe_http_status" not in payload:
            endpoint.update(summarize_payload(payload))
        elif isinstance(payload, dict):
            endpoint["data_type"] = "not_available"
        report["endpoints"].append(endpoint)

    report["requests_attempted"] = client.requests
    report["request_manifest"] = client.manifest
    report["stop_reason"] = client.stop_reason
    statuses = [x.get("http_status") for x in report["endpoints"]]
    if client.stop_reason == "HTTP_401":
        report["status"] = "BLOCKED_INVALID_CREDENTIAL"
    elif client.stop_reason == "HTTP_403":
        report["status"] = "BLOCKED_ACCESS_DENIED"
    elif client.stop_reason == "HTTP_429":
        report["status"] = "BLOCKED_QUOTA_EXHAUSTED"
    elif client.stop_reason and "SERVER_ERROR" in client.stop_reason:
        report["status"] = "STOPPED_SERVER_ERROR"
    elif client.stop_reason:
        report["status"] = "STOPPED"
    elif len(report["endpoints"]) < len(requests):
        report["status"] = "PARTIAL_REQUEST_CAP"
    elif any(status is not None and status >= 400 for status in statuses):
        report["status"] = "PARTIAL_ENDPOINT_ERRORS"
    else:
        report["status"] = "COMPLETED"
    report["limitations"] = [
        "This is a read-only technical endpoint probe; all response bodies remain in a retained artifact.",
        "No database writes, canonical fixture/team links, provider promotion, model scores, training or predictions occur.",
        "Endpoint success does not establish data accuracy, source independence, upstream rights or permission for downstream use.",
        "Pagination metadata and record counts are reported as returned; no missing page is inferred to be empty.",
    ]
    return report


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# GOAL API history/statistics endpoint probe",
        "",
        f"- Status: **{report['status']}**",
        f"- Requests: {report['requests_attempted']}/{report['request_cap']}",
        f"- Stop reason: {report.get('stop_reason') or 'none'}",
        "",
        "| Endpoint | HTTP | Records | SHA-256 | Rate remaining |",
        "|---|---:|---:|---|---:|",
    ]
    for endpoint in report.get("endpoints", []):
        digest = str(endpoint.get("response_sha256") or "")
        lines.append(
            f"| {endpoint['name']} | {endpoint.get('http_status', '—')} | "
            f"{endpoint.get('data_count', '—')} | {digest[:12]} | "
            f"{endpoint.get('rate_limit_remaining', '—')} |"
        )
    lines += ["", "All raw response bodies and full SHA-256 hashes are retained in the workflow artifact.", ""]
    lines.extend(f"- {item}" for item in report.get("limitations", []))
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--team-a-id", default=DEFAULT_TEAM_A)
    parser.add_argument("--team-b-id", default=DEFAULT_TEAM_B)
    parser.add_argument("--fixture-id", default=DEFAULT_FIXTURE)
    parser.add_argument("--request-cap", type=int, default=MAX_REQUESTS)
    args = parser.parse_args()
    report = probe(
        os.environ.get("GOAL_API_KEY"),
        args.output_dir,
        team_a_id=args.team_a_id,
        team_b_id=args.team_b_id,
        fixture_id=args.fixture_id,
        request_cap=args.request_cap,
    )
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "report.md").write_text(render_markdown(report), encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "requests_attempted": report["requests_attempted"],
        "stop_reason": report.get("stop_reason"),
        "endpoints": [
            {"name": x["name"], "http_status": x.get("http_status"), "data_count": x.get("data_count")}
            for x in report.get("endpoints", [])
        ],
    }, indent=2))
    if report["status"] not in {"COMPLETED", "PARTIAL_ENDPOINT_ERRORS", "PARTIAL_REQUEST_CAP"}:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
