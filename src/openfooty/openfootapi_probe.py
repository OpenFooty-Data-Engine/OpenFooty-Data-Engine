"""Read-only, low-volume OpenFootAPI public-demo qualification probe.

This is an audit utility only. It does not ingest data into canonical storage.
The bearer token below is the provider's intentionally public documentation demo
credential; it is not a private user key and must not be used for production.
"""
from __future__ import annotations

from .source_control import require_source_operation

import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

BASE_URL = "https://openfootapi.com"
PUBLIC_DEMO_TOKEN = "of_demo_openfootapi_docs"
TIMEOUT_SECONDS = 20
MATCH_SAMPLE_DAYS = 7
SAFE_RESPONSE_HEADERS = {
    "content-type", "date", "etag", "last-modified", "cache-control",
    "cf-cache-status", "age", "x-request-id",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def summarize_payload(payload: Any) -> dict[str, Any]:
    """Summarize only fields actually present; preserve raw response separately."""
    summary: dict[str, Any] = {"json_type": type(payload).__name__}
    if not isinstance(payload, dict):
        return summary
    summary["top_level_keys"] = sorted(payload.keys())
    meta = payload.get("meta")
    if isinstance(meta, dict):
        summary["meta"] = {
            key: meta[key]
            for key in ("count", "generatedAt", "environment", "access", "sources")
            if key in meta
        }
    data = payload.get("data")
    if isinstance(data, list):
        summary["data_count"] = len(data)
        summary["sample_records"] = [
            {
                key: item[key]
                for key in (
                    "id", "name", "competitionId", "country", "season", "status",
                    "kickoffAt", "source", "sources", "license", "licence",
                    "capabilities", "coverage",
                )
                if key in item
            }
            for item in data[:10]
            if isinstance(item, dict)
        ]
    elif isinstance(data, dict):
        summary["data_keys"] = sorted(data.keys())
    error = payload.get("error")
    if isinstance(error, dict):
        summary["error"] = {
            key: error[key] for key in ("code", "message", "requestId") if key in error
        }
    return summary


def request_json(path: str, output_dir: Path) -> dict[str, Any]:
    require_source_operation("openfootapi", "qualification")
    url = f"{BASE_URL}{path}"
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "Authorization": f"Bearer {PUBLIC_DEMO_TOKEN}",
            "User-Agent": "OpenFooty-Data-Engine-Qualification/1.0",
        },
        method="GET",
    )
    retrieved_at = utc_now()
    status: int | None = None
    headers: dict[str, str] = {}
    body = b""
    transport_error: str | None = None
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            status = response.status
            headers = {
                key.lower(): value for key, value in response.headers.items()
                if key.lower() in SAFE_RESPONSE_HEADERS
            }
            body = response.read()
    except urllib.error.HTTPError as exc:
        status = exc.code
        headers = {
            key.lower(): value for key, value in exc.headers.items()
            if key.lower() in SAFE_RESPONSE_HEADERS
        }
        body = exc.read()
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        transport_error = f"{type(exc).__name__}: {exc}"

    safe_name = path.split("?", 1)[0].strip("/").replace("/", "_") or "root"
    if "date=" in path:
        query = urllib.parse.parse_qs(urllib.parse.urlparse(path).query)
        safe_name += "_" + query.get("date", ["unknown"])[0]
    raw_path = output_dir / "responses" / f"{safe_name}.json"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path.write_bytes(body)

    parsed: Any = None
    json_valid = False
    if body:
        try:
            parsed = json.loads(body)
            json_valid = True
        except (UnicodeDecodeError, json.JSONDecodeError):
            pass

    return {
        "path": path,
        "url": url,
        "retrieved_at_utc": retrieved_at,
        "http_status": status,
        "response_headers": headers,
        "body_bytes": len(body),
        "body_sha256": hashlib.sha256(body).hexdigest(),
        "raw_body_file": str(raw_path.relative_to(output_dir)),
        "json_valid": json_valid,
        "summary": summarize_payload(parsed) if json_valid else {},
        "transport_error": transport_error,
    }


def run_probe(output_dir: Path) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    today = datetime.now(timezone.utc).date()
    paths = ["/v1/health", "/v1/competitions"]
    paths.extend(
        "/v1/matches?" + urllib.parse.urlencode({
            "date": (today + timedelta(days=offset)).isoformat(),
            "status": "scheduled",
        })
        for offset in range(MATCH_SAMPLE_DAYS)
    )
    results = [request_json(path, output_dir) for path in paths]
    required_ok = all(
        any(item["path"] == path and item["http_status"] == 200 and item["json_valid"]
            for item in results)
        for path in ("/v1/health", "/v1/competitions")
    )
    successful = [
        item for item in results
        if item["http_status"] == 200 and item["json_valid"]
    ]
    report = {
        "report_id": "openfootapi_public_demo_qualification",
        "generated_at_utc": utc_now(),
        "provider": "OpenFootAPI",
        "probe_type": "read_only_public_demo",
        "credential_type": "public_documentation_demo_token",
        "credential_value_recorded": False,
        "canonical_ingestion": False,
        "requests_attempted": len(results),
        "successful_json_responses": len(successful),
        "required_endpoints_ok": required_ok,
        "results": results,
        "decision": "PROBE_RESPONSES_CAPTURED" if required_ok else "PROBE_INCOMPLETE",
        "qualification_notes": [
            "Public demo responses are limited and are not production access.",
            "Provider claims and live payload observations must be kept distinct.",
            "Every upstream source and licence remains independently binding.",
            "No response from this probe authorizes canonical ingestion or model use.",
        ],
    }
    (output_dir / "qualification_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return report


def main() -> int:
    from .source_control import operation_is_allowed

    output = Path(os.environ.get("OPENFOOTAPI_AUDIT_DIR", "data/qualification/openfootapi"))
    if not operation_is_allowed("openfootapi", "qualification"):
        output.mkdir(parents=True, exist_ok=True)
        report = {
            "report_id": "openfootapi_public_demo_qualification",
            "generated_at_utc": utc_now(),
            "provider": "OpenFootAPI",
            "decision": "SKIPPED_SOURCE_SWITCH_OFF_OR_OPERATION_BLOCKED",
            "canonical_ingestion": False,
            "requests_attempted": 0,
            "results": [],
        }
        (output / "qualification_report.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(json.dumps(report, indent=2))
        return 0
    report = run_probe(output)
    print(json.dumps({
        "decision": report["decision"],
        "requests_attempted": report["requests_attempted"],
        "successful_json_responses": report["successful_json_responses"],
        "required_endpoints_ok": report["required_endpoints_ok"],
    }, indent=2))
    return 0 if report["required_endpoints_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
