"""Audit Football Charts' public no-key league catalogue without ingesting data."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_URL = "https://api.football-charts.com/api/v1"
LEAGUES_URL = f"{BASE_URL}/leagues/"
OPENAPI_URL = f"{BASE_URL}/openapi.json"

TARGETS: dict[str, dict[str, list[str]]] = {
    "Premier League": {"countries": ["England"], "names": ["Premier League"]},
    "Championship": {"countries": ["England"], "names": ["Championship"]},
    "La Liga": {"countries": ["Spain"], "names": ["La Liga", "LaLiga"]},
    "Segunda División": {"countries": ["Spain"], "names": ["Segunda División", "Segunda Division", "LaLiga2", "La Liga 2"]},
    "Bundesliga": {"countries": ["Germany"], "names": ["Bundesliga"]},
    "2. Bundesliga": {"countries": ["Germany"], "names": ["2. Bundesliga"]},
    "Serie A": {"countries": ["Italy"], "names": ["Serie A"]},
    "Serie B": {"countries": ["Italy"], "names": ["Serie B"]},
    "Ligue 1": {"countries": ["France"], "names": ["Ligue 1"]},
    "Ligue 2": {"countries": ["France"], "names": ["Ligue 2"]},
    "UEFA Champions League": {"countries": ["Europe", "UEFA", "International"], "names": ["Champions League", "UEFA Champions League"]},
    "UEFA Europa League": {"countries": ["Europe", "UEFA", "International"], "names": ["Europa League", "UEFA Europa League"]},
    "UEFA Conference League": {"countries": ["Europe", "UEFA", "International"], "names": ["Conference League", "UEFA Conference League"]},
    "Eredivisie": {"countries": ["Netherlands"], "names": ["Eredivisie"]},
    "Primeira Liga": {"countries": ["Portugal"], "names": ["Primeira Liga", "Liga Portugal"]},
    "Premiership": {"countries": ["Scotland"], "names": ["Premiership", "Scottish Premiership"]},
    "Süper Lig": {"countries": ["Turkey", "Türkiye"], "names": ["Süper Lig", "Super Lig"]},
    "Saudi Pro League": {"countries": ["Saudi Arabia"], "names": ["Saudi Pro League", "Saudi Professional League"]},
    "FIFA World Cup": {"countries": ["International", "World", "FIFA"], "names": ["World Cup", "FIFA World Cup"]},
    "Africa Cup of Nations": {"countries": ["Africa", "International"], "names": ["Africa Cup of Nations", "AFCON"]},
}


def _normalise(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(char for char in value if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def _text(value: Any) -> str:
    if isinstance(value, dict):
        for key in ("name", "title", "label", "code", "season"):
            if isinstance(value.get(key), str):
                return value[key].strip()
        return ""
    return value.strip() if isinstance(value, str) else ""


def _field(record: dict[str, Any], keys: tuple[str, ...]) -> str:
    for key in keys:
        value = _text(record.get(key))
        if value:
            return value
    return ""


def _extract_records(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        direct = [item for item in payload if isinstance(item, dict)]
        if direct and any(_field(item, ("code", "slug", "league_code", "league_id", "id", "league")) for item in direct):
            return direct
        for item in payload:
            found = _extract_records(item)
            if found:
                return found
        return []
    if not isinstance(payload, dict):
        return []

    for key in ("leagues", "results", "data", "items", "competitions"):
        if key in payload:
            found = _extract_records(payload[key])
            if found:
                return found

    mapped = []
    for code, value in payload.items():
        if isinstance(value, dict):
            record = dict(value)
            record.setdefault("code", code)
            mapped.append(record)
    if mapped and any(_field(item, ("name", "league_name", "title")) for item in mapped):
        return mapped

    for value in payload.values():
        found = _extract_records(value)
        if found:
            return found
    return []


def _season_values(record: dict[str, Any]) -> list[str]:
    values: list[str] = []
    raw = record.get("seasons") or record.get("available_seasons") or []
    if isinstance(raw, list):
        for item in raw:
            value = _text(item)
            if value:
                values.append(value)
    elif isinstance(raw, dict):
        for key, value in raw.items():
            text_value = _text(value) or str(key)
            if text_value:
                values.append(text_value)
    for key in ("current_season", "previous_season", "season"):
        value = _text(record.get(key))
        if value:
            values.append(value)
    return sorted(set(values))


def _response_meta(path: str | Path, headers_path: str | Path | None) -> dict[str, Any]:
    body = Path(path).read_bytes()
    headers: dict[str, str] = {}
    http_status = None
    if headers_path and Path(headers_path).exists():
        for line in Path(headers_path).read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("HTTP/"):
                parts = line.split()
                http_status = parts[1] if len(parts) > 1 else None
            elif ":" in line:
                key, value = line.split(":", 1)
                headers[key.strip().casefold()] = value.strip()
    return {
        "file": Path(path).name,
        "size_bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "http_status": http_status,
        "http_content_type": headers.get("content-type"),
        "etag": headers.get("etag"),
        "last_modified": headers.get("last-modified"),
        "http_date": headers.get("date"),
    }


def audit_discovery(
    leagues_json: str | Path,
    openapi_json: str | Path,
    *,
    leagues_headers: str | Path | None = None,
    openapi_headers: str | Path | None = None,
    run_id: str | None = None,
    retrieved_at_utc: str | None = None,
) -> dict[str, Any]:
    leagues_payload = json.loads(Path(leagues_json).read_text(encoding="utf-8"))
    openapi_payload = json.loads(Path(openapi_json).read_text(encoding="utf-8"))
    records = _extract_records(leagues_payload)
    openapi_paths = openapi_payload.get("paths", {}) if isinstance(openapi_payload, dict) else {}
    normalised_paths = {str(path).removeprefix("/api/v1") for path in openapi_paths}
    documented_paths = {
        path: path in normalised_paths
        for path in (
            "/leagues/",
            "/leagues/{league}/table/",
            "/leagues/{league}/results/",
            "/leagues/{league}/fixtures/",
        )
    }

    canonical_records = []
    for record in records:
        code = _field(record, ("code", "slug", "league_code", "league_id", "id", "league"))
        name = _field(record, ("name", "league_name", "title", "competition_name", "league"))
        country = _field(record, ("country", "country_name", "region"))
        seasons = _season_values(record)
        canonical_records.append(
            {
                "code": code,
                "name": name,
                "country": country,
                "seasons": seasons,
            }
        )

    target_coverage = {}
    for target, aliases in TARGETS.items():
        name_aliases = {_normalise(value) for value in aliases["names"]}
        country_aliases = {_normalise(value) for value in aliases["countries"]}
        matches = [
            record
            for record in canonical_records
            if _normalise(record["name"]) in name_aliases
            and (not record["country"] or _normalise(record["country"]) in country_aliases)
        ]
        countries_present = all(record["country"] for record in matches)
        target_coverage[target] = {
            "covered": bool(matches),
            "mapping_status": (
                "EXACT_NAME_AND_COUNTRY"
                if matches and countries_present
                else "NAME_ONLY_COUNTRY_UNVERIFIED"
                if matches
                else "NOT_FOUND"
            ),
            "ambiguous": len(matches) > 1,
            "matches": matches,
            "current_season_available": any("2026-2027" in record["seasons"] for record in matches)
            if any(record["seasons"] for record in matches)
            else None,
            "previous_season_available": any("2025-2026" in record["seasons"] for record in matches)
            if any(record["seasons"] for record in matches)
            else None,
        }

    league_meta = _response_meta(leagues_json, leagues_headers)
    openapi_meta = _response_meta(openapi_json, openapi_headers)
    retrieved = retrieved_at_utc or datetime.now(timezone.utc).isoformat()
    current_coverage = sum(
        1 for value in target_coverage.values()
        if value["mapping_status"] == "EXACT_NAME_AND_COUNTRY"
        and not value["ambiguous"]
        and value["current_season_available"] is True
    )
    exact_targets = sum(
        1 for value in target_coverage.values()
        if value["mapping_status"] == "EXACT_NAME_AND_COUNTRY" and not value["ambiguous"]
    )
    name_only_targets = sum(
        1 for value in target_coverage.values()
        if value["mapping_status"] == "NAME_ONLY_COUNTRY_UNVERIFIED"
    )
    report = {
        "schema_version": 1,
        "report_type": "football_charts_free_api_coverage_discovery",
        "retrieved_at_utc": retrieved,
        "run_id": run_id,
        "source": {
            "source_id": "football-charts-free-api",
            "publisher": "Football Charts / Damir Devetak",
            "base_url": BASE_URL,
            "league_catalogue_url": LEAGUES_URL,
            "openapi_url": OPENAPI_URL,
            "api_key_used": False,
            "request_count": 2,
            "no_key_daily_limit_per_ip": 25,
            "daily_limit_headroom_estimate_after_this_run": 23,
            "daily_limit_headroom_caveat": "The 25/day limit is per shared IP; other callers may consume part of it.",
            "free_key_unconfirmed_daily_limit": 100,
            "free_key_confirmed_daily_limit": 200,
            "published_league_count": 98,
            "published_country_count": 44,
            "free_tier_use": "Personal/research projects with attribution; not public apps/sites/bots/channels.",
            "attribution": "Data by football-charts.com",
            "refresh_cadence": "Daily, approximately 06:00 UTC",
            "live_scores": False,
            "player_data": False,
            "free_api_per_match_advanced_stats": False,
            "paid_stats_note": "Per-match xG/shots/passes/possession/cards require a paid plan.",
        },
        "responses": {"league_catalogue": league_meta, "openapi": openapi_meta},
        "catalogue": {
            "record_count": len(canonical_records),
            "schema_recognised": any(record["code"] and record["name"] for record in canonical_records),
            "records": canonical_records,
            "openapi_documented_paths": documented_paths,
        },
        "target_competition_coverage": target_coverage,
        "summary": {
            "target_count": len(TARGETS),
            "targets_found": sum(1 for value in target_coverage.values() if value["covered"]),
            "targets_exactly_mapped": exact_targets,
            "targets_name_only_country_unverified": name_only_targets,
            "targets_with_current_season": current_coverage,
            "targets_not_found": [
                target for target, value in target_coverage.items() if not value["covered"]
            ],
            "ambiguous_targets": [
                target for target, value in target_coverage.items() if value["ambiguous"]
            ],
        },
        "qualification": {
            "status": "CANDIDATE_ONLY" if canonical_records else "UNAVAILABLE_OR_UNKNOWN_SCHEMA",
            "canonical_ingestion": False,
            "training_enabled": False,
            "prediction_enabled": False,
            "reason": (
                "Catalogue discovery only. Exact target coverage, current-season availability, "
                "fixture/result identity, freshness, score agreement and lifecycle semantics require "
                "separate bounded validation before any source integration."
            ),
        },
        "known_limits": [
            "Free API tier is for personal/research projects with attribution; public apps/sites/bots/channels require a commercial plan.",
            "No live scores or in-play data; data refreshes daily.",
            "No player data.",
            "Free API results do not include the paid per-match xG/shots/passes/possession/cards fields.",
            "The publisher's model probabilities are not independent labels and are not imported.",
            "This discovery makes only two no-key requests and does not collect fixtures, results or standings.",
        ],
    }
    return report


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Football Charts free API coverage discovery",
        "",
        f"- Retrieved: {report['retrieved_at_utc']}",
        f"- Catalogue records: {report['catalogue']['record_count']}",
        f"- Target coverage: {report['summary']['targets_found']}/{report['summary']['target_count']} found",
        f"- Current-season targets: {report['summary']['targets_with_current_season']}",
        f"- No-key requests: {report['source']['request_count']}/{report['source']['no_key_daily_limit_per_ip']}",
        f"- Qualification: **{report['qualification']['status']}**",
        "",
        "## Target competition coverage",
        "",
        "| Target | Mapping | Current season | Matches |",
        "|---|---|---:|---:|",
    ]
    for target, value in report["target_competition_coverage"].items():
        codes = ", ".join(item["code"] or "?" for item in value["matches"]) or "—"
        current = "yes" if value["current_season_available"] is True else (
            "no" if value["current_season_available"] is False else "unknown"
        )
        lines.append(f"| {target} | {value['mapping_status']} | {current} | {codes} |")
    lines.extend(
        [
            "",
            "## API surface",
            "",
        ]
    )
    for path, present in report["catalogue"]["openapi_documented_paths"].items():
        lines.append(f"- {path}: {'documented' if present else 'not found'}")
    lines.extend(
        [
            "",
            "## Operating limits",
            "",
            "- No API key used; two requests total, within the 25/day/IP no-key allowance (shared-IP headroom is only an estimate).",
            "- Daily refresh, not live scores; no player data.",
            "- Free tier is personal/research with attribution, not for a public app/site/bot/channel.",
            "- Per-match advanced statistics require a paid plan and are not used here.",
            "- No canonical ingestion, training, feature promotion or prediction.",
            "",
            "Attribution: Data by football-charts.com.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--leagues-json", required=True)
    parser.add_argument("--openapi-json", required=True)
    parser.add_argument("--leagues-headers")
    parser.add_argument("--openapi-headers")
    parser.add_argument("--run-id")
    parser.add_argument("--output-json", required=True)
    parser.add_argument("--output-markdown", required=True)
    args = parser.parse_args()
    report = audit_discovery(
        args.leagues_json,
        args.openapi_json,
        leagues_headers=args.leagues_headers,
        openapi_headers=args.openapi_headers,
        run_id=args.run_id,
    )
    json_path = Path(args.output_json)
    markdown_path = Path(args.output_markdown)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    markdown_path.write_text(render_markdown(report), encoding="utf-8")
    print(
        json.dumps(
            {
                "catalogue_records": report["catalogue"]["record_count"],
                "targets_found": report["summary"]["targets_found"],
                "current_season_targets": report["summary"]["targets_with_current_season"],
                "status": report["qualification"]["status"],
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
