"""Read-only, low-volume OpenFootAPI public-demo qualification probe.

This is an audit utility only. It does not ingest data into canonical storage.
The bearer token below is the provider's intentionally public documentation demo
credential; it is not a private user key and must not be used for production.
"""
from __future__ import annotations

from .source_control import require_source_operation, source_permission_snapshot

import hashlib
import json
import os
import re
import sys
import time
import tomllib
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_URL = "https://openfootapi.com"
PUBLIC_DEMO_TOKEN = "of_demo_openfootapi_docs"
TIMEOUT_SECONDS = 20
MIN_REQUEST_INTERVAL_SECONDS = 2.1
SAFE_RESPONSE_HEADERS = {
    "content-type", "date", "etag", "last-modified", "cache-control",
    "cf-cache-status", "age", "x-request-id",
}
REGION_ALIASES = {
    "Türkiye": {"turkey", "turkiye"},
    "International": {"world", "international"},
}
COMPETITION_NAME_ALIASES = {
    "sco-premiership": {"premiership", "scottish premiership"},
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def normalize_label(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", ascii_value.casefold()).split())


def load_target_competitions(path: Path | None = None) -> list[dict[str, Any]]:
    """Load the canonical 20-target list; provider IDs are never hard-coded."""
    config_path = path or Path(__file__).resolve().parents[2] / "config" / "target_competitions.toml"
    with config_path.open("rb") as handle:
        config = tomllib.load(handle)
    competitions = config.get("competitions", [])
    if not isinstance(competitions, list):
        raise ValueError("target_competitions.toml must contain [[competitions]] entries")
    return competitions


def map_target_competitions(
    targets: list[dict[str, Any]],
    catalogue: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Match by normalized name and country; never guess ambiguous catalogue IDs."""
    mapped: list[dict[str, Any]] = []
    for target in targets:
        target_id = str(target.get("competition_id", ""))
        name = str(target.get("name", ""))
        region = str(target.get("region", ""))
        aliases = {normalize_label(name)}
        aliases.update(
            normalize_label(value)
            for value in COMPETITION_NAME_ALIASES.get(target_id, set())
        )
        regions = {normalize_label(region)}
        regions.update(
            normalize_label(value)
            for value in REGION_ALIASES.get(region, set())
        )
        matches = [
            item for item in catalogue
            if isinstance(item, dict)
            and normalize_label(str(item.get("name", ""))) in aliases
            and normalize_label(str(item.get("country", ""))) in regions
        ]
        base = {
            "target_competition_id": target_id,
            "target_name": name,
            "target_region": region,
        }
        if len(matches) == 1:
            item = matches[0]
            source = item.get("source") if isinstance(item.get("source"), dict) else {}
            mapped.append({
                **base,
                "mapping_status": "matched",
                "provider_competition_id": item.get("id"),
                "provider_name": item.get("name"),
                "provider_country": item.get("country"),
                "provider_season": item.get("currentSeason"),
                "coverage": item.get("coverage", {}),
                "source": source,
            })
        elif not matches:
            mapped.append({**base, "mapping_status": "not_in_provider_catalogue"})
        else:
            mapped.append({
                **base,
                "mapping_status": "ambiguous_provider_catalogue_match",
                "candidate_provider_ids": sorted(
                    str(item.get("id", "")) for item in matches
                ),
            })
    return mapped


def build_fixture_query(provider_competition_id: str) -> str:
    """Use documented competition and status filters with the default current window."""
    return "/v1/matches?" + urllib.parse.urlencode({
        "competition": provider_competition_id,
        "status": "scheduled",
    })


def summarize_payload(payload: Any) -> dict[str, Any]:
    """Summarize only fields actually present; raw response is stored separately."""
    summary: dict[str, Any] = {"json_type": type(payload).__name__}
    if not isinstance(payload, dict):
        return summary
    summary["top_level_keys"] = sorted(payload.keys())
    meta = payload.get("meta")
    if isinstance(meta, dict):
        summary["meta"] = {
            key: meta[key]
            for key in (
                "count", "total_count", "generated_at", "generatedAt",
                "environment", "access", "sources", "scope", "unavailable",
                "filters", "preview_limit", "pagination",
            )
            if key in meta
        }
    data = payload.get("data")
    if isinstance(data, list):
        summary["data_count"] = len(data)
        summary["sample_records"] = [
            {
                **{
                    key: item[key]
                    for key in (
                        "id", "name", "competitionId", "country", "season",
                        "status", "kickoffAt", "source", "sources", "license",
                        "licence", "capabilities", "coverage",
                    )
                    if key in item
                },
                **{
                    key: {
                        nested_key: item[key][nested_key]
                        for nested_key in ("id", "name", "country", "sourceRefs")
                        if nested_key in item[key]
                    }
                    for key in ("homeTeam", "awayTeam")
                    if isinstance(item.get(key), dict)
                },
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


def summarize_fixture_response(payload: Any) -> dict[str, Any]:
    """Measure fixture count, status, pagination and row-level provenance fields."""
    if not isinstance(payload, dict):
        return {"json_type": type(payload).__name__, "data_count": 0}
    meta = payload.get("meta") if isinstance(payload.get("meta"), dict) else {}
    rows = payload.get("data") if isinstance(payload.get("data"), list) else []
    status_counts: dict[str, int] = {}
    row_source_fields = 0
    team_source_refs = 0
    sample_matches: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        status = str(row.get("status", "unknown"))
        status_counts[status] = status_counts.get(status, 0) + 1
        if any(key in row for key in ("source", "sources", "license", "licence")):
            row_source_fields += 1
        home = row.get("homeTeam") if isinstance(row.get("homeTeam"), dict) else {}
        away = row.get("awayTeam") if isinstance(row.get("awayTeam"), dict) else {}
        if home.get("sourceRefs") or away.get("sourceRefs"):
            team_source_refs += 1
        sample_matches.append({
            "id": row.get("id"),
            "competition_id": row.get("competitionId"),
            "status": row.get("status"),
            "kickoff_at": row.get("kickoffAt"),
            "home_team": {"id": home.get("id"), "name": home.get("name")},
            "away_team": {"id": away.get("id"), "name": away.get("name")},
            "row_source_fields_present": any(
                key in row for key in ("source", "sources", "license", "licence")
            ),
            "home_team_source_refs": home.get("sourceRefs", []),
            "away_team_source_refs": away.get("sourceRefs", []),
        })
    count = meta.get("count", len(rows))
    total_count = meta.get("total_count", count)
    preview_limit = meta.get("preview_limit")
    pagination = meta.get("pagination") if isinstance(meta.get("pagination"), dict) else {}
    return {
        "http_payload_count": count,
        "total_count": total_count,
        "data_count": len(rows),
        "preview_limit": preview_limit,
        "sample_limited_or_paginated": bool(
            pagination.get("next_cursor")
            or (isinstance(total_count, int) and isinstance(count, int) and total_count > count)
        ),
        "scope": meta.get("scope"),
        "unavailable": meta.get("unavailable", []),
        "response_sources": meta.get("sources", []),
        "status_counts": status_counts,
        "row_level_source_fields_present": row_source_fields,
        "team_source_refs_present": team_source_refs,
        "sample_matches": sample_matches,
    }


def request_json(path: str, output_dir: Path, *, control_path: str | Path | None = None) -> dict[str, Any]:
    require_source_operation("openfootapi", "qualification", path=control_path)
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

    query = urllib.parse.parse_qs(urllib.parse.urlparse(path).query)
    safe_name = path.split("?", 1)[0].strip("/").replace("/", "_") or "root"
    for query_key in ("date", "competition"):
        if query_key in query:
            safe_name += "_" + re.sub(r"[^A-Za-z0-9_-]+", "_", query[query_key][0])
            break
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
        "source_permissions": source_permission_snapshot("openfootapi", path=control_path),
        "retrieved_at_utc": retrieved_at,
        "http_status": status,
        "response_headers": headers,
        "body_bytes": len(body),
        "body_sha256": hashlib.sha256(body).hexdigest(),
        "raw_body_file": str(raw_path.relative_to(output_dir)),
        "json_valid": json_valid,
        "summary": summarize_payload(parsed) if json_valid else {},
        "transport_error": transport_error,
        "_parsed_payload": parsed,
    }


def run_probe(
    output_dir: Path,
    target_config_path: Path | None = None,
    *,
    control_path: str | Path | None = None,
) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []

    def call(path: str) -> tuple[dict[str, Any], Any]:
        if results:
            time.sleep(MIN_REQUEST_INTERVAL_SECONDS)
        result = request_json(path, output_dir, control_path=control_path)
        payload = result.pop("_parsed_payload", None)
        results.append(result)
        return result, payload

    health_result, _ = call("/v1/health")
    catalogue_result, catalogue_payload = call("/v1/competitions")
    catalogue = (
        catalogue_payload.get("data", [])
        if isinstance(catalogue_payload, dict)
        and isinstance(catalogue_payload.get("data"), list)
        else []
    )
    targets = load_target_competitions(target_config_path)
    mapping = map_target_competitions(targets, catalogue)

    target_fixture_samples: list[dict[str, Any]] = []
    for item in mapping:
        if item["mapping_status"] != "matched":
            target_fixture_samples.append({
                **item,
                "query_status": "not_queried",
                "reason": item["mapping_status"],
            })
            continue
        provider_id = str(item["provider_competition_id"])
        path = build_fixture_query(provider_id)
        result, payload = call(path)
        fixture_summary = summarize_fixture_response(payload)
        target_fixture_samples.append({
            **item,
            "query_path": path,
            "query_status": (
                "captured"
                if result["http_status"] == 200 and result["json_valid"]
                else "request_failed"
            ),
            "http_status": result["http_status"],
            "retrieved_at_utc": result["retrieved_at_utc"],
            "body_sha256": result["body_sha256"],
            "raw_body_file": result["raw_body_file"],
            "fixture_sample": fixture_summary,
        })

    required_ok = all(
        item["http_status"] == 200 and item["json_valid"]
        for item in (health_result, catalogue_result)
    )
    queried = [
        item for item in target_fixture_samples
        if item.get("query_status") != "not_queried"
    ]
    successful_queries = [
        item for item in queried if item.get("query_status") == "captured"
    ]
    mapping_counts: dict[str, int] = {}
    for item in mapping:
        state = str(item["mapping_status"])
        mapping_counts[state] = mapping_counts.get(state, 0) + 1
    source_license_counts: dict[str, int] = {}
    for item in mapping:
        source = item.get("source") if isinstance(item.get("source"), dict) else {}
        label = str(source.get("license", "not_provided"))
        source_license_counts[label] = source_license_counts.get(label, 0) + 1
    total_fixtures = sum(
        int(item.get("fixture_sample", {}).get("data_count", 0))
        for item in target_fixture_samples
    )
    probe_ok = required_ok and len(successful_queries) == len(queried)
    report = {
        "report_id": "openfootapi_target_fixture_qualification",
        "generated_at_utc": utc_now(),
        "provider": "OpenFootAPI",
        "source_permissions": source_permission_snapshot("openfootapi", path=control_path),
        "probe_type": "read_only_public_demo_per_target_competition",
        "credential_type": "public_documentation_demo_token",
        "credential_value_recorded": False,
        "canonical_ingestion": False,
        "request_throttle_seconds": MIN_REQUEST_INTERVAL_SECONDS,
        "requests_attempted": len(results),
        "successful_json_responses": sum(
            item["http_status"] == 200 and item["json_valid"] for item in results
        ),
        "required_endpoints_ok": required_ok,
        "target_competitions_total": len(targets),
        "target_competitions_matched": mapping_counts.get("matched", 0),
        "target_competition_mapping_counts": mapping_counts,
        "target_source_license_label_counts": source_license_counts,
        "target_fixture_queries_attempted": len(queried),
        "target_fixture_queries_successful": len(successful_queries),
        "target_competitions_with_sample_fixtures": sum(
            int(item.get("fixture_sample", {}).get("data_count", 0)) > 0
            for item in successful_queries
        ),
        "fixture_sample_records_returned": total_fixtures,
        "target_competition_mapping": mapping,
        "target_fixture_samples": target_fixture_samples,
        "results": results,
        "decision": (
            "TARGET_FIXTURE_SAMPLE_CAPTURED"
            if probe_ok else "TARGET_FIXTURE_SAMPLE_INCOMPLETE"
        ),
        "qualification_notes": [
            "Public demo is limited to five results per request and is not production access.",
            "Each competition query uses the provider's default current UTC window (today +/- three days).",
            "A sample of five or fewer does not establish complete competition coverage; pagination/cap status is recorded.",
            "Competition-level source/licence metadata is a provider assertion and is not automatically row-level provenance.",
            "Football-Data.co.uk-derived records remain blocked for automated model training absent written permission.",
            "FotMob Unlicensed-Beta owner-approval scope must be independently documented before use.",
            "OpenLigaDB-derived records remain subject to the existing quarantine and data-quality holds.",
            "OpenFootAPI terms require users to be at least 18 years old, including public-demo users; the workflow must be explicitly eligibility-gated.",
            "No response from this probe authorizes canonical ingestion, redistribution, training or prediction.",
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
            "report_id": "openfootapi_target_fixture_qualification",
            "generated_at_utc": utc_now(),
            "provider": "OpenFootAPI",
            "decision": "SKIPPED_SOURCE_SWITCH_OFF_OR_OPERATION_BLOCKED",
            "canonical_ingestion": False,
            "requests_attempted": 0,
            "results": [],
        }
        (output / "qualification_report.json").write_text(
            json.dumps(report, indent=2) + "\n",
            encoding="utf-8",
        )
        print(json.dumps(report, indent=2))
        return 0
    report = run_probe(output)
    print(json.dumps({
        "decision": report["decision"],
        "requests_attempted": report["requests_attempted"],
        "successful_json_responses": report["successful_json_responses"],
        "target_competitions_matched": report["target_competitions_matched"],
        "target_fixture_queries_successful": report["target_fixture_queries_successful"],
        "fixture_sample_records_returned": report["fixture_sample_records_returned"],
        "required_endpoints_ok": report["required_endpoints_ok"],
    }, indent=2))
    return 0 if report["decision"] == "TARGET_FIXTURE_SAMPLE_CAPTURED" else 1


if __name__ == "__main__":
    sys.exit(main())
