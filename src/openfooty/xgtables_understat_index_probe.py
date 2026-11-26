"""One-request, source-controlled discovery of the public xGTables Understat archive index."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from typing import Any

from .source_control import require_source_operation, source_permission_snapshot

SOURCE_ID = "xgtables_understat_archive"
INDEX_URL = "https://www.xgtables.io/history/index.json"
TARGET_LEAGUES = {
    "epl": "Premier League",
    "la-liga": "La Liga",
    "serie-a": "Serie A",
    "bundesliga": "Bundesliga",
    "ligue-1": "Ligue 1",
}
TARGET_START_YEAR = "2025"
USER_AGENT = "OpenFooty-Data-Engine/0.1 (+https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine)"


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _walk_strings(value: Any, path: str = "$") -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if isinstance(value, dict):
        for key, child in value.items():
            found.extend(_walk_strings(key, f"{path}.<key>"))
            found.extend(_walk_strings(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(_walk_strings(child, f"{path}[{index}]"))
    elif isinstance(value, str):
        found.append((path, value))
    return found


def summarise_index(payload: Any) -> dict[str, Any]:
    strings = _walk_strings(payload)
    paths = sorted(
        {
            value
            for _, value in strings
            if "/history/" in value
            or value.startswith("history/")
            or value.endswith((".csv", ".json", ".zip"))
        }
    )
    target_paths = []
    for value in paths:
        lowered = value.casefold()
        if TARGET_START_YEAR not in lowered:
            continue
        if not any(f"/{league}/" in lowered or f"{league}/" in lowered for league in TARGET_LEAGUES):
            continue
        if not any(token in lowered for token in ("fixture", "shot", "standings", "player", "appearance", "detail")):
            continue
        target_paths.append(value)

    coverage = {}
    for league, name in TARGET_LEAGUES.items():
        league_paths = [
            value for value in target_paths
            if f"/{league}/" in value.casefold() or f"{league}/" in value.casefold()
        ]
        coverage[league] = {
            "competition": name,
            "path_count": len(league_paths),
            "paths": league_paths,
            "fixtures_path_found": any("fixture" in value.casefold() for value in league_paths),
            "shots_path_found": any("shot" in value.casefold() for value in league_paths),
        }

    if isinstance(payload, dict):
        top_level_keys = sorted(str(key) for key in payload)
        record_count = len(payload)
        schema_type = "object"
    elif isinstance(payload, list):
        top_level_keys = []
        record_count = len(payload)
        schema_type = "array"
    else:
        top_level_keys = []
        record_count = None
        schema_type = type(payload).__name__

    target_leagues_found = sum(bool(item["path_count"]) for item in coverage.values())
    return {
        "schema_type": schema_type,
        "top_level_keys": top_level_keys,
        "top_level_record_count": record_count,
        "history_path_count": len(paths),
        "target_path_count": len(target_paths),
        "target_leagues_found": target_leagues_found,
        "target_paths": target_paths,
        "coverage_by_league": coverage,
        "schema_recognised": bool(paths),
    }


def build_report(
    *,
    http_status: int | None,
    headers: dict[str, str],
    raw_body: bytes,
    payload: Any | None,
    error: str | None = None,
    retrieved_at_utc: str | None = None,
) -> dict[str, Any]:
    retrieved = retrieved_at_utc or datetime.now(timezone.utc).isoformat()
    index_summary = summarise_index(payload) if payload is not None else summarise_index({})
    if http_status != 200:
        status = "HTTP_UNAVAILABLE_OR_BLOCKED"
    elif payload is None:
        status = "INVALID_JSON"
    elif index_summary["target_path_count"]:
        status = "INDEX_FETCHED_TARGET_PATHS_FOUND"
    elif index_summary["schema_recognised"]:
        status = "INDEX_FETCHED_SCHEMA_WITHOUT_TARGET_PATHS"
    else:
        status = "INDEX_FETCHED_UNKNOWN_SCHEMA"

    return {
        "schema_version": 1,
        "report_type": "xgtables_understat_archive_index_probe",
        "retrieved_at_utc": retrieved,
        "source": {
            "source_id": SOURCE_ID,
            "source_family": "understat",
            "publisher": "xGTables",
            "underlying_data_source": "Understat",
            "index_url": INDEX_URL,
            "request_count": 1,
            "http_status": http_status,
            "response_size_bytes": len(raw_body),
            "response_sha256": _sha256(raw_body) if raw_body else None,
            "content_type": headers.get("content-type"),
            "etag": headers.get("etag"),
            "last_modified": headers.get("last-modified"),
            "http_date": headers.get("date"),
            "source_permissions": source_permission_snapshot(SOURCE_ID),
            "access_note": "Publisher documents public CSV/JSON downloads without account or API key. No explicit reuse licence was identified in the reviewed documentation; private internal use follows the project's public-access policy, while redistribution/commercial use remain separate.",
        },
        "index_summary": index_summary,
        "retrieval": {
            "raw_index_saved": bool(raw_body),
            "historical_data_files_downloaded": False,
            "retry_count": 0,
            "anti_bot_or_access_controls_bypassed": False,
            "error": error,
        },
        "publisher_claims": {
            "historical_period": "2017/18–2025/26",
            "total_league_seasons": 45,
            "total_matches": 16111,
            "total_shot_maps": 16110,
            "total_shots": 405363,
            "target_2025_26_matches": {
                "epl": 380,
                "la-liga": 380,
                "serie-a": 380,
                "bundesliga": 306,
                "ligue-1": 306,
            },
            "target_2025_26_shots": {
                "epl": 9524,
                "la-liga": 9500,
                "serie-a": 9373,
                "bundesliga": 8124,
                "ligue-1": 7617,
            },
            "known_gaps": [
                "Holstein Kiel v Bochum (Understat match 27930) has no shot map.",
                "Three match totals are flagged totals_unreliable.",
                "Historical Understat xG model differs from 2026/27 Sportmonks xG; do not compare directly.",
                "UEFA Champions League, Europa League and Conference League are not in the Understat archive.",
            ],
            "attribution": "Credit Understat as the source of the historical xG and shot figures.",
        },
        "qualification": {
            "status": "CANDIDATE_ONLY",
            "canonical_ingestion": False,
            "training_enabled": False,
            "prediction_enabled": False,
            "decision": status,
            "reason": "This one-request probe only discovers the archive index. Exact data file URLs, per-file SHA-256, actual row counts, match identity, chronology, missingness and independent official validation are still required.",
        },
    }


def collect(output_dir: str | Path, *, opener=urlopen) -> dict[str, Any]:
    require_source_operation(SOURCE_ID, "quarantine_collection")
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    request = Request(INDEX_URL, headers={"Accept": "application/json", "User-Agent": USER_AGENT})
    status_code: int | None = None
    headers: dict[str, str] = {}
    body = b""
    payload = None
    error = None
    try:
        with opener(request, timeout=30) as response:
            status_code = getattr(response, "status", None)
            if status_code is None:
                status_code = response.getcode()
            body = response.read()
            headers = {
                "content-type": response.headers.get("Content-Type", ""),
                "etag": response.headers.get("ETag", ""),
                "last-modified": response.headers.get("Last-Modified", ""),
                "date": response.headers.get("Date", ""),
            }
        if status_code == 200:
            payload = json.loads(body.decode("utf-8"))
    except HTTPError as exc:
        status_code = exc.code
        body = exc.read()
        headers = {
            "content-type": exc.headers.get("Content-Type", ""),
            "etag": exc.headers.get("ETag", ""),
            "last-modified": exc.headers.get("Last-Modified", ""),
            "date": exc.headers.get("Date", ""),
        }
        error = f"HTTPError {exc.code}: {exc.reason}"
    except (URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        error = f"{type(exc).__name__}: {exc}"

    if body:
        (output / ("index.json" if payload is not None else "index-response.bin")).write_bytes(body)
    report = build_report(
        http_status=status_code,
        headers=headers,
        raw_body=body,
        payload=payload,
        error=error,
    )
    (output / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (output / "report.md").write_text(render_markdown(report), encoding="utf-8")
    return report


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["index_summary"]
    lines = [
        "# xGTables Understat archive index probe",
        "",
        f"- Retrieved: {report['retrieved_at_utc']}",
        f"- HTTP status: {report['source']['http_status']}",
        f"- Response bytes: {report['source']['response_size_bytes']}",
        f"- Response SHA-256: {report['source']['response_sha256'] or '—'}",
        f"- Index status: **{report['qualification']['decision']}**",
        f"- History paths: {summary['history_path_count']}",
        f"- Target paths: {summary['target_path_count']}",
        f"- Target leagues with paths: {summary['target_leagues_found']}/5",
        "",
        "| League | Paths | Fixtures file | Shots file |",
        "|---|---:|---:|---:|",
    ]
    for league, item in summary["coverage_by_league"].items():
        lines.append(
            f"| {item['competition']} | {item['path_count']} | "
            f"{item['fixtures_path_found']} | {item['shots_path_found']} |"
        )
    lines.extend(
        [
            "",
            "## Boundaries",
            "",
            "- Exactly one index request; no retries and no access-control bypass.",
            "- No historical data files were downloaded in this discovery step.",
            "- 2025/26 Understat xG is a different model from 2026/27 Sportmonks xG; do not compare directly.",
            "- No canonical ingestion, training or prediction is enabled.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    report = collect(args.output_dir)
    print(json.dumps({
        "http_status": report["source"]["http_status"],
        "index_status": report["qualification"]["decision"],
        "target_path_count": report["index_summary"]["target_path_count"],
        "target_leagues_found": report["index_summary"]["target_leagues_found"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
