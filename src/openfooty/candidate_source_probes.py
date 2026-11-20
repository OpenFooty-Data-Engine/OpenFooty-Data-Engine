"""Bounded, read-only qualification probes for the five previously adapter-less sources.

These probes record raw response hashes and endpoint evidence only. They never
normalize or promote observations into canonical prediction datasets.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from . import source_control
from .source_control import SourceControlError

USER_AGENT = "OpenFooty-Data-Engine/0.1 (+https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine)"
TIMEOUT_SECONDS = 25

# Small, documented metadata/schedule samples only; no bulk archives.
SOURCE_URLS = {
    "statsbomb": [
        ("competitions", "https://raw.githubusercontent.com/hudl/open-data/master/data/competitions.json", "json"),
    ],
    "openplay": [
        ("readme", "https://raw.githubusercontent.com/nlbair/openplay/main/README.md", "text"),
        ("data_dictionary", "https://raw.githubusercontent.com/nlbair/openplay/main/DATA_DICTIONARY.md", "text"),
    ],
    "open-matchday": [
        ("league_index", "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/LEAGUE_INDEX.md", "text"),
        ("premier_league_fixtures_sample", "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data/ENG_1_premier-league/fixtures_2627.csv", "csv"),
    ],
    "worldcup26": [
        ("premier_league_fixtures", "https://worldcup26.ir/get/soccer/eng.1/fixtures?status=all", "json"),
        ("premier_league_standings", "https://worldcup26.ir/get/soccer/eng.1/standings?season=2026", "json"),
    ],
    "sportsapipro": [],  # Date-scoped endpoints are assembled at runtime below.
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _validate_body(body: bytes, kind: str) -> dict:
    if kind == "json":
        value = json.loads(body.decode("utf-8"))
        if isinstance(value, dict):
            return {"valid": True, "payload_type": "dict",
                    "success": value.get("success"),
                    "top_level_keys": sorted(value.keys()),
                    "record_count": next((len(value[key]) for key in ("events", "results", "data")
                                           if isinstance(value.get(key), list)), None)}
        return {"valid": isinstance(value, list), "payload_type": type(value).__name__,
                "record_count": len(value) if isinstance(value, list) else None}
    if kind == "csv":
        text = body.decode("utf-8-sig")
        rows = list(csv.DictReader(text.splitlines()))
        return {"valid": bool(rows), "record_count": len(rows),
                "columns": list(rows[0]) if rows else []}
    text = body.decode("utf-8-sig")
    return {"valid": bool(text.strip()), "character_count": len(text),
            "preview": text[:180].replace("\n", " ")}


def _request(url: str, *, opener: Callable = urlopen, headers: dict | None = None) -> tuple[int | None, bytes, str | None]:
    request_headers = {"Accept": "application/json, text/plain, */*", "User-Agent": USER_AGENT}
    request_headers.update(headers or {})
    request = Request(url, headers=request_headers, method="GET")
    try:
        with opener(request, timeout=TIMEOUT_SECONDS) as response:
            return response.status, response.read(), None
    except HTTPError as exc:
        return exc.code, exc.read(), None
    except (URLError, TimeoutError, OSError) as exc:
        return None, b"", f"{type(exc).__name__}: {exc}"


def probe_source(source_id: str, output_dir: Path, *, opener: Callable = urlopen,
                 control_path: str | Path | None = None) -> dict:
    """Fetch small public qualification samples, with the source gate before each request."""
    if source_id not in SOURCE_URLS:
        raise ValueError(f"No remote qualification probe configured for {source_id!r}")
    source_control.require_source_operation(
        source_id, "qualification", path=control_path or source_control.CONFIG_PATH
    )
    endpoints = SOURCE_URLS[source_id]
    request_headers = {}
    if source_id == "sportsapipro":
        api_key = os.environ.get("SPORTSAPI_PRO_API_KEY", "").strip()
        if not api_key:
            raise ValueError("SPORTSAPI_PRO_API_KEY is not configured; no provider request was sent")
        request_headers["x-api-key"] = api_key
        schedule_date = (datetime.now(timezone.utc).date() + timedelta(days=1)).isoformat()
        base = "https://api.sportsapipro.com/v2/football"
        endpoints = [
            ("premier_league_search", f"{base}/api/search?q=Premier%20League", "json"),
            ("next_day_schedule", f"{base}/api/schedule/{schedule_date}", "json"),
        ]
    output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for name, url, kind in endpoints:
        source_control.require_source_operation(
            source_id, "qualification", path=control_path or source_control.CONFIG_PATH
        )
        status, body, error = _request(url, opener=opener, headers=request_headers)
        raw_path = output_dir / f"{source_id.replace('-', '_')}_{name}.raw"
        if body:
            raw_path.write_bytes(body)
        try:
            validation = (
                _validate_body(body, kind)
                if body and status == 200
                else {"valid": False, "reason": "non_success_http_status"}
            )
        except (UnicodeDecodeError, json.JSONDecodeError, csv.Error) as exc:
            validation = {"valid": False, "validation_error": f"{type(exc).__name__}: {exc}"}
        results.append({
            "name": name, "url": url, "http_status": status,
            "retrieved_at_utc": utc_now(), "body_bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest() if body else None,
            "raw_file": raw_path.name if body else None,
            "validation": validation, "transport_error": error,
        })
    success = all(item["http_status"] == 200 and item["validation"].get("valid")
                  for item in results)
    if source_id == "sportsapipro":
        success = success and all(
            item["validation"].get("success") is True for item in results
        )
    report = {
        "report_id": f"{source_id.replace('-', '_')}_qualification",
        "generated_at_utc": utc_now(), "source_id": source_id,
        "operation": "qualification", "canonical_ingestion": False,
        "model_use_authorized": False, "requests_attempted": len(results),
        "provider_requests_attempted": len(results),
        "credential_configured": bool(request_headers) if source_id == "sportsapipro" else None,
        "successful_responses": sum(item["http_status"] == 200 for item in results),
        "decision": "QUALIFICATION_SAMPLES_CAPTURED" if success else "QUALIFICATION_INCOMPLETE",
        "results": results,
        "limitations": [
            "This is a bounded endpoint/repository qualification probe, not a full data import.",
            "Raw observations remain outside canonical prediction-ready storage.",
            "A successful HTTP response does not establish upstream rights, freshness, completeness, or model-use permission.",
        ],
    }
    (output_dir / "qualification_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return report


def audit_football_data_csv(csv_path: Path, output_dir: Path, *,
                            control_path: str | Path | None = None) -> dict:
    """Qualify a user-supplied local CSV without making any provider request."""
    source_control.require_source_operation(
        "football-data-co-uk", "qualification", path=control_path or source_control.CONFIG_PATH
    )
    if not csv_path.is_file():
        raise FileNotFoundError(csv_path)
    with csv_path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        columns = reader.fieldnames or []
        count = sum(1 for _ in reader)
    report = {
        "report_id": "football_data_local_csv_qualification",
        "generated_at_utc": utc_now(), "source_id": "football-data-co-uk",
        "operation": "local_file_qualification", "provider_requests_attempted": 0,
        "input_file_name": csv_path.name, "row_count": count, "columns": columns,
        "decision": "LOCAL_FILE_STRUCTURALLY_READ" if count and columns else "LOCAL_FILE_EMPTY_OR_INVALID",
        "canonical_ingestion": False, "model_use_authorized": False,
        "limitations": [
            "The file was supplied locally; no automated download was performed.",
            "Written permission is still required for automated collection and model-training use under the configured source policy.",
            "This report validates only CSV readability, not the truth or completeness of match observations.",
        ],
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "qualification_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a bounded candidate-source qualification probe")
    parser.add_argument("source_id", choices=sorted((*SOURCE_URLS, "football-data-co-uk")))
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--local-csv", default=None,
                        help="Required for football-data-co-uk; audits a user-supplied file only.")
    args = parser.parse_args()
    output = Path(args.output_dir or f"data/qualification/{args.source_id}")
    try:
        if args.source_id == "football-data-co-uk":
            if not args.local_csv:
                parser.error("--local-csv is required for football-data-co-uk; network downloads are not implemented.")
            report = audit_football_data_csv(Path(args.local_csv), output)
        else:
            report = probe_source(args.source_id, output)
    except (SourceControlError, OSError, ValueError) as exc:
        print(json.dumps({"source_id": args.source_id, "decision": "BLOCKED_OR_FAILED",
                          "error": str(exc), "provider_requests_attempted": 0}, indent=2))
        return 2
    print(json.dumps({"source_id": args.source_id, "decision": report["decision"],
                      "requests_attempted": report.get("requests_attempted", 0),
                      "provider_requests_attempted": report.get("provider_requests_attempted", 0),
                      "report": str(output / "qualification_report.json")}, indent=2))
    return 0 if report["decision"] in {"QUALIFICATION_SAMPLES_CAPTURED", "LOCAL_FILE_STRUCTURALLY_READ"} else 1


if __name__ == "__main__":
    sys.exit(main())
