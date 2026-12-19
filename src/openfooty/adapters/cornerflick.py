"""Scheduled Cornerflick match-statistics collector.

Fetches public season indexes and per-match JSON/CSV files. Raw observations are
append-only and remain separate from canonical match_statistics promotion.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from ..source_control import require_source_operation, source_permission_snapshot

SOURCE_ID = "cornerflick"
BASE_URL = "https://cornerflick.com"
USER_AGENT = "OpenFooty-Data-Engine/1.0 (+https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine)"
DEFAULT_COMPETITIONS = (
    "premier-league", "la-liga", "serie-a", "bundesliga", "ligue-1",
    "championship", "primeira-liga", "eredivisie", "champions-league",
)
TIMEOUT_SECONDS = 30
PARSER_VERSION = "cornerflick-live-v1"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _fetch(url: str, *, opener=urllib.request.urlopen) -> tuple[bytes, str]:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != "cornerflick.com":
        raise ValueError(f"Refusing non-Cornerflick URL: {url}")
    request = urllib.request.Request(url, headers={
        "Accept": "application/json,text/csv,text/plain,*/*",
        "User-Agent": USER_AGENT,
    })
    with opener(request, timeout=TIMEOUT_SECONDS) as response:
        status = getattr(response, "status", None) or response.getcode()
        if status != 200:
            raise RuntimeError(f"Cornerflick returned HTTP {status}: {url}")
        return response.read(), _utc_now()


def _match_urls(index_bytes: bytes) -> list[str]:
    text = index_bytes.decode("utf-8-sig")
    rows = csv.DictReader(text.splitlines())
    urls: list[str] = []
    seen: set[str] = set()
    for row in rows:
        for value in row.values():
            if not value:
                continue
            for match in re.findall(
                r"https?://cornerflick\.com/football/[^\s,\"']+/matches/[^\s,\"']+",
                str(value),
            ):
                clean_url = match.rstrip(").]")
                if clean_url not in seen:
                    seen.add(clean_url)
                    urls.append(clean_url)
    return urls


def _first(obj: Any, *keys: str) -> Any:
    if isinstance(obj, dict):
        for key in keys:
            value = obj.get(key)
            if value not in (None, ""):
                return value
    return None


def _metadata(payload: dict, match_url: str) -> dict:
    match = payload.get("match") if isinstance(payload.get("match"), dict) else {}
    meta = payload.get("meta") if isinstance(payload.get("meta"), dict) else {}
    provenance = payload.get("provenance") or meta.get("provenance") or {}
    if not isinstance(provenance, dict):
        provenance = {"raw": provenance}
    permanent_id = _first(match, "id", "match_id", "permanent_id") or _first(
        payload, "id", "match_id", "permanent_id"
    )
    return {
        "source_record_id": str(permanent_id or match_url.rsplit("/", 1)[-1]),
        "competition": _first(match, "competition", "competition_name")
            or _first(payload, "competition", "competition_name"),
        "season": _first(match, "season", "season_id")
            or _first(payload, "season", "season_id"),
        "last_updated_at": _first(meta, "last_updated_at", "updated_at")
            or _first(payload, "last_updated_at", "updated_at"),
        "upstream_provider": _first(provenance, "provider", "source", "name"),
        "upstream_record_id": _first(provenance, "record_id", "match_id", "event_id"),
    }


def _parse_stats(raw: bytes) -> list[dict]:
    text = raw.decode("utf-8-sig")
    rows = csv.DictReader(text.splitlines())
    result = []
    for row in rows:
        normalized = {str(k or "").strip().casefold().replace(" ", "_"): v for k, v in row.items()}
        metric = _first(normalized, "statistic", "stat", "metric", "name", "measure", "type")
        home = _first(normalized, "home", "home_value", "home_stat", "home_total")
        away = _first(normalized, "away", "away_value", "away_stat", "away_total")
        if metric is None or (home in (None, "") and away in (None, "")):
            continue
        result.append({
            "metric": str(metric).strip(),
            "home": home,
            "away": away,
            "unit": _first(normalized, "unit", "units"),
            "period": _first(normalized, "period", "phase", "segment"),
        })
    return result


def collect(
    output_dir: str | Path,
    *,
    competitions: tuple[str, ...] = DEFAULT_COMPETITIONS,
    max_matches: int = 50,
    gap_seconds: float = 0.5,
    opener=urllib.request.urlopen,
) -> dict:
    require_source_operation(SOURCE_ID, "collection")
    output = Path(output_dir)
    raw_dir = output / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "schema_version": 1,
        "source_id": SOURCE_ID,
        "parser_version": PARSER_VERSION,
        "generated_at_utc": _utc_now(),
        "source_permission": source_permission_snapshot(SOURCE_ID),
        "competitions_requested": list(competitions),
        "season_indexes_fetched": 0,
        "matches_discovered": 0,
        "matches_fetched": 0,
        "matches_with_statistics": 0,
        "statistics_rows": 0,
        "errors": [],
        "observations": [],
        "canonical_match_statistics_written": False,
        "attribution": "Data by Cornerflick — cornerflick.com",
    }
    discovered: list[tuple[str, str]] = []
    for competition in competitions:
        url = f"{BASE_URL}/football/leagues/{competition}/results/season.csv"
        try:
            raw, retrieved = _fetch(url, opener=opener)
            report["season_indexes_fetched"] += 1
            (raw_dir / f"season-{competition}.csv").write_bytes(raw)
            for match_url in _match_urls(raw):
                discovered.append((competition, match_url))
        except Exception as exc:
            report["errors"].append({"competition": competition, "stage": "season_index",
                                     "url": url, "error": type(exc).__name__, "detail": str(exc)})
        time.sleep(gap_seconds)
    unique = list(dict.fromkeys(discovered))
    report["matches_discovered"] = len(unique)
    selected = unique[-max_matches:] if max_matches > 0 else unique
    observations_path = output / "observations.jsonl"
    for competition, match_url in selected:
        try:
            base = match_url.rstrip("/")
            json_raw, json_retrieved = _fetch(base + "/data.json", opener=opener)
            stats_raw, stats_retrieved = _fetch(base + "/stats.csv", opener=opener)
            payload = json.loads(json_raw.decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("data.json root must be an object")
            meta = _metadata(payload, match_url)
            stats = _parse_stats(stats_raw)
            row = {
                "source_id": SOURCE_ID,
                **meta,
                "competition_slug": competition,
                "source_url": match_url,
                "data_json_url": base + "/data.json",
                "stats_csv_url": base + "/stats.csv",
                "data_json_sha256": _sha256(json_raw),
                "stats_csv_sha256": _sha256(stats_raw),
                "retrieved_at_utc": max(json_retrieved, stats_retrieved),
                "source_last_updated_at": meta["last_updated_at"],
                "upstream_provider": meta["upstream_provider"],
                "upstream_record_id": meta["upstream_record_id"],
                "statistics": stats,
                "statistics_count": len(stats),
                "parser_version": PARSER_VERSION,
                "attribution": "Data by Cornerflick — cornerflick.com",
            }
            safe_id = re.sub(r"[^A-Za-z0-9._-]+", "_", row["source_record_id"])
            match_dir = raw_dir / competition / safe_id
            match_dir.mkdir(parents=True, exist_ok=True)
            (match_dir / "data.json").write_bytes(json_raw)
            (match_dir / "stats.csv").write_bytes(stats_raw)
            line = json.dumps(row, ensure_ascii=False, sort_keys=True)
            with observations_path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")
            report["matches_fetched"] += 1
            report["statistics_rows"] += len(stats)
            if stats:
                report["matches_with_statistics"] += 1
            report["observations"].append({
                "source_record_id": row["source_record_id"],
                "competition_slug": competition,
                "source_url": match_url,
                "statistics_count": len(stats),
                "upstream_provider": meta["upstream_provider"],
                "upstream_record_id": meta["upstream_record_id"],
                "data_json_sha256": row["data_json_sha256"],
                "stats_csv_sha256": row["stats_csv_sha256"],
            })
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError,
                RuntimeError, urllib.error.URLError) as exc:
            report["errors"].append({"competition": competition, "match_url": match_url,
                                     "stage": "match_files", "error": type(exc).__name__,
                                     "detail": str(exc)})
        time.sleep(gap_seconds)
    report["status"] = "COMPLETED" if not report["errors"] else (
        "PARTIAL" if report["matches_fetched"] else "FAILED"
    )
    report["report_path"] = str(output / "report.json")
    (output / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="data/feature_snapshots/cornerflick_statistics")
    parser.add_argument("--competitions", default=",".join(DEFAULT_COMPETITIONS))
    parser.add_argument("--max-matches", type=int, default=50)
    parser.add_argument("--gap-seconds", type=float, default=0.5)
    args = parser.parse_args()
    report = collect(
        args.output_dir,
        competitions=tuple(x.strip() for x in args.competitions.split(",") if x.strip()),
        max_matches=args.max_matches,
        gap_seconds=args.gap_seconds,
    )
    print(json.dumps({
        key: report[key] for key in (
            "status", "season_indexes_fetched", "matches_discovered",
            "matches_fetched", "matches_with_statistics", "statistics_rows", "errors",
        )
    }, indent=2, ensure_ascii=False))
    return 0 if report["status"] in {"COMPLETED", "PARTIAL"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
