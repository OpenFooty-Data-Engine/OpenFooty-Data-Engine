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
CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "cornerflick_competitions.json"
USER_AGENT = "OpenFooty-Data-Engine/1.0 (+https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine)"
DEFAULT_COMPETITIONS = (
    "premier-league", "la-liga", "serie-a", "bundesliga", "ligue-1",
    "championship", "primeira-liga", "eredivisie", "champions-league",
)
TIMEOUT_SECONDS = 30
PARSER_VERSION = "cornerflick-live-v2"
EXPORT_NAME = "cornerflick_statistics.json"
STATE_NAME = "state.json"

METRIC_MAP = {
    "possession": "ballPossession",
    "shots": "totalShotsOnGoal",
    "shots on target": "shotsOnGoal",
    "expected goals": "expectedGoals",
    "xg": "expectedGoals",
    "corners": "cornerKicks",
    "offsides": "offsides",
    "saves": "saves",
    "passes": "passes",
    "fouls": "fouls",
    "yellow cards": "yellowCards",
    "red cards": "redCards",
}
EXPECTED_METRICS = tuple(dict.fromkeys(METRIC_MAP.values()))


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


def _match_page_url(value: object) -> str:
    url = str(value or "").strip()
    if url.endswith("/data.json"):
        url = url[: -len("/data.json")]
    if re.match(r"^https://cornerflick\.com/football/[^/]+/matches/[^/]+$", url):
        return url
    return ""


def _season_rows(index_bytes: bytes) -> list[dict[str, str]]:
    text = index_bytes.decode("utf-8-sig")
    rows: list[dict[str, str]] = []
    seen: set[str] = set()
    for row in csv.DictReader(text.splitlines()):
        match_url = _match_page_url(
            row.get("url") or row.get("dataset_url") or row.get("match_url")
        )
        if not match_url or match_url in seen:
            continue
        seen.add(match_url)
        rows.append({
            "source_record_id": str(row.get("id") or match_url.rsplit("/", 1)[-1]).strip(),
            "match_url": match_url,
            "kickoff_at": str(row.get("kickoff_at") or "").strip(),
            "home_team": str(row.get("home_team") or "").strip(),
            "away_team": str(row.get("away_team") or "").strip(),
            "home_score": str(row.get("home_score") or "").strip(),
            "away_score": str(row.get("away_score") or "").strip(),
            "venue": str(row.get("venue") or "").strip(),
            "round": str(row.get("round") or "").strip(),
            "matchday": str(row.get("matchday") or "").strip(),
        })
    return rows


def _match_urls(index_bytes: bytes) -> list[str]:
    return [row["match_url"] for row in _season_rows(index_bytes)]


def _load_existing_observations(output: Path) -> list[dict[str, Any]]:
    path = output / "observations.jsonl"
    rows: list[Any] = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    else:
        export = output / EXPORT_NAME
        if export.is_file():
            try:
                payload = json.loads(export.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                payload = {}
            if isinstance(payload, dict):
                rows = list(payload.get("observations") or [])
    observations: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        source_url = str(row.get("source_url") or "")
        if not source_url or source_url in seen:
            continue
        seen.add(source_url)
        observations.append(row)
    return observations


def _metric_coverage(observations: list[dict[str, Any]]) -> dict[str, Any]:
    by_competition: dict[str, dict[str, Any]] = {}
    totals = {metric: {"matches": 0, "home_present": 0, "away_present": 0} for metric in EXPECTED_METRICS}
    for observation in observations:
        slug = str(observation.get("competition_slug") or "unknown")
        competition = by_competition.setdefault(slug, {
            "matches": 0,
            "matches_with_statistics": 0,
            "statistics_rows": 0,
            "complete_matches": 0,
            "metrics": {metric: 0 for metric in EXPECTED_METRICS},
        })
        statistics = [
            item for item in (observation.get("statistics") or [])
            if isinstance(item, dict) and item.get("metric")
        ]
        present = {str(item["metric"]) for item in statistics}
        competition["matches"] += 1
        competition["statistics_rows"] += len(statistics)
        if statistics:
            competition["matches_with_statistics"] += 1
        for metric in present:
            if metric in competition["metrics"]:
                competition["metrics"][metric] += 1
            totals.setdefault(metric, {"matches": 0, "home_present": 0, "away_present": 0})
            totals[metric]["matches"] += 1
        for item in statistics:
            metric = str(item["metric"])
            for side in ("home", "away"):
                if item.get(side) not in (None, ""):
                    totals[metric][f"{side}_present"] += 1
        if all(
            metric in present
            and any(item.get("home") not in (None, "") for item in statistics if item.get("metric") == metric)
            and any(item.get("away") not in (None, "") for item in statistics if item.get("metric") == metric)
            for metric in EXPECTED_METRICS
        ):
            competition["complete_matches"] += 1
    return {
        "expected_metrics": list(EXPECTED_METRICS),
        "totals": totals,
        "by_competition": dict(sorted(by_competition.items())),
    }


def _write_state(path: Path, observations: list[dict[str, Any]]) -> None:
    urls = sorted({str(row.get("source_url") or "") for row in observations if row.get("source_url")})
    last = observations[-1] if observations else {}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "schema_version": 1,
        "source_id": SOURCE_ID,
        "updated_at_utc": _utc_now(),
        "completed_count": len(urls),
        "completed_match_urls": urls,
        "last_successful_match_url": str(last.get("source_url") or ""),
        "last_successful_source_record_id": str(last.get("source_record_id") or ""),
    }, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _first(obj: Any, *keys: str) -> Any:
    if isinstance(obj, dict):
        for key in keys:
            value = obj.get(key)
            if value not in (None, ""):
                return value
    return None


def _metadata(payload: dict, index_row: dict[str, str]) -> dict[str, Any]:
    match = payload.get("match") if isinstance(payload.get("match"), dict) else {}
    meta = payload.get("meta") if isinstance(payload.get("meta"), dict) else {}
    teams = payload.get("teams") if isinstance(payload.get("teams"), dict) else {}
    home = teams.get("home") if isinstance(teams.get("home"), dict) else {}
    away = teams.get("away") if isinstance(teams.get("away"), dict) else {}
    competition = match.get("competition") if isinstance(match.get("competition"), dict) else {}
    score = match.get("score") if isinstance(match.get("score"), dict) else {}
    venue = match.get("venue") if isinstance(match.get("venue"), dict) else {}
    provenance = payload.get("provenance") or meta.get("provenance") or {}
    if not isinstance(provenance, dict):
        provenance = {}
    permanent_id = _first(match, "id", "match_id", "permanent_id") or _first(
        meta, "id", "match_id", "permanent_id"
    )
    return {
        "source_record_id": str(permanent_id or index_row["source_record_id"]),
        "competition_slug": str(competition.get("slug") or index_row.get("competition_slug") or ""),
        "competition_name": str(competition.get("name") or ""),
        "season": str(_first(match, "season", "season_id") or ""),
        "kickoff_utc": str(match.get("kickoff_at") or index_row.get("kickoff_at") or ""),
        "status": str(match.get("status") or ""),
        "home_team": str(home.get("name") or index_row.get("home_team") or ""),
        "away_team": str(away.get("name") or index_row.get("away_team") or ""),
        "home_goals": score.get("home", index_row.get("home_score")),
        "away_goals": score.get("away", index_row.get("away_score")),
        "venue": str(venue.get("name") or index_row.get("venue") or ""),
        "last_updated_at": str(_first(meta, "last_updated_at", "updated_at") or ""),
        "upstream_provider": str(
            _first(meta, "source", "provider") or _first(provenance, "provider", "source", "name") or ""
        ),
        "upstream_record_id": str(_first(provenance, "record_id", "match_id", "event_id") or ""),
        "upstream_source_url": str(_first(meta, "source_url") or ""),
        "license": str(_first(meta, "license") or ""),
    }


def _parse_stats(raw: bytes) -> list[dict]:
    text = raw.decode("utf-8-sig")
    rows = csv.DictReader(text.splitlines())
    result = []
    for row in rows:
        normalized = {str(k or "").strip().casefold().replace(" ", "_"): v for k, v in row.items()}
        metric = _first(normalized, "statistic", "stat", "metric", "label", "name", "measure", "type")
        home = _first(normalized, "home", "home_value", "home_stat", "home_total")
        away = _first(normalized, "away", "away_value", "away_stat", "away_total")
        if metric is None or (home in (None, "") and away in (None, "")):
            continue
        result.append({
            "metric": str(metric).strip(),
            "home": home,
            "away": away,
            "unit": _first(normalized, "unit", "units"),
            "period": _first(normalized, "period", "phase", "segment") or "full_time",
        })
    return result


def _embedded_stats(payload: dict) -> list[dict]:
    result = []
    for item in payload.get("statistics") or []:
        if not isinstance(item, dict):
            continue
        label = _first(item, "label", "metric", "name")
        home = item.get("home")
        away = item.get("away")
        if label is None or (home in (None, "") and away in (None, "")):
            continue
        result.append({
            "metric": str(label).strip(),
            "home": home,
            "away": away,
            "unit": _first(item, "unit", "units"),
            "period": _first(item, "period", "phase", "segment") or "full_time",
        })
    return result


def _unit(value: object) -> str:
    text = str(value or "").strip().casefold()
    if text in {"%", "percent", "percentage"}:
        return "percent"
    return "count" if text in {"", "count", "number"} else text


def _normalise_stats(stats: list[dict]) -> list[dict]:
    result = []
    for row in stats:
        source_metric = str(row.get("metric") or "").strip()
        key = METRIC_MAP.get(source_metric.casefold(), source_metric)
        unit = _unit(row.get("unit"))
        if key == "expectedGoals":
            unit = "decimal"
        result.append({
            "metric": key,
            "source_metric": source_metric,
            "home": row.get("home"),
            "away": row.get("away"),
            "unit": unit,
            "period": str(row.get("period") or "full_time"),
        })
    return result


def _competition_config(slug: str) -> dict[str, str]:
    if not CONFIG_PATH.is_file():
        return {}
    payload = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    if payload.get("source_id") != SOURCE_ID:
        return {}
    for competition in payload.get("competitions", []):
        if isinstance(competition, dict) and competition.get("slug") == slug:
            return competition
    return {}


def collect(
    output_dir: str | Path,
    *,
    competitions: tuple[str, ...] = DEFAULT_COMPETITIONS,
    max_matches: int = 250,
    gap_seconds: float = 0.5,
    resume: bool = True,
    state_path: str | Path | None = None,
    opener=urllib.request.urlopen,
) -> dict:
    require_source_operation(SOURCE_ID, "collection")
    output = Path(output_dir)
    raw_dir = output / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    existing_observations = _load_existing_observations(output) if resume else []
    existing_urls = {
        str(row.get("source_url") or "") for row in existing_observations
        if row.get("source_url")
    }
    report = {
        "schema_version": 2,
        "source_id": SOURCE_ID,
        "parser_version": PARSER_VERSION,
        "generated_at_utc": _utc_now(),
        "source_permission": source_permission_snapshot(SOURCE_ID),
        "competitions_requested": list(competitions),
        "season_indexes_fetched": 0,
        "matches_discovered": 0,
        "matches_pending": 0,
        "matches_skipped_existing": 0,
        "matches_fetched": 0,
        "existing_observations": len(existing_observations),
        "resume_enabled": resume,
        "matches_with_statistics": 0,
        "statistics_rows": 0,
        "errors": [],
        "observations": [],
        "canonical_match_statistics_written": False,
        "attribution": "Data by Cornerflick — cornerflick.com",
    }
    discovered: list[dict[str, str]] = []
    for competition in competitions:
        url = f"{BASE_URL}/football/leagues/{competition}/results/season.csv"
        try:
            raw, _ = _fetch(url, opener=opener)
            report["season_indexes_fetched"] += 1
            (raw_dir / f"season-{competition}.csv").write_bytes(raw)
            for row in _season_rows(raw):
                row["competition_slug"] = competition
                discovered.append(row)
        except Exception as exc:
            report["errors"].append({"competition": competition, "stage": "season_index",
                                     "url": url, "error": type(exc).__name__, "detail": str(exc)})
        time.sleep(gap_seconds)
    unique_by_url: dict[str, dict[str, str]] = {}
    for row in discovered:
        unique_by_url.setdefault(row["match_url"], row)
    unique = list(unique_by_url.values())
    unique.sort(key=lambda row: row.get("kickoff_at") or "", reverse=True)
    report["matches_discovered"] = len(unique)
    pending = [row for row in unique if not resume or row["match_url"] not in existing_urls]
    pending.sort(key=lambda row: row.get("kickoff_at") or "", reverse=True)
    report["matches_pending"] = len(pending)
    report["matches_skipped_existing"] = len(unique) - len(pending)
    selected = pending[:max_matches] if max_matches > 0 else pending
    observations_path = output / "observations.jsonl"
    observations: list[dict[str, Any]] = list(existing_observations)
    write_mode = "a" if resume and existing_observations else "w"
    with observations_path.open(write_mode, encoding="utf-8") as observations_handle:
        for index_row in selected:
            competition = index_row["competition_slug"]
            match_url = index_row["match_url"]
            try:
                base = match_url.rstrip("/")
                json_raw, json_retrieved = _fetch(base + "/data.json", opener=opener)
                stats_raw, stats_retrieved = _fetch(base + "/stats.csv", opener=opener)
                payload = json.loads(json_raw.decode("utf-8"))
                if not isinstance(payload, dict):
                    raise ValueError("data.json root must be an object")
                meta = _metadata(payload, index_row)
                if meta["status"] and meta["status"] != "finished":
                    continue
                stats = _normalise_stats(_parse_stats(stats_raw) or _embedded_stats(payload))
                config = _competition_config(competition)
                row = {
                    "source_id": SOURCE_ID,
                    **meta,
                    "competition_id": str(config.get("competition_id") or ""),
                    "season_id": str(config.get("season_id") or ""),
                    "source_url": match_url,
                    "data_json_url": base + "/data.json",
                    "stats_csv_url": base + "/stats.csv",
                    "data_json_sha256": _sha256(json_raw),
                    "stats_csv_sha256": _sha256(stats_raw),
                    "source_retrieved_at_utc": max(json_retrieved, stats_retrieved),
                    "source_last_updated_at": meta["last_updated_at"],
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
                observations_handle.write(
                    json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
                )
                observations.append(row)
                report["matches_fetched"] += 1
                report["statistics_rows"] += len(stats)
                if stats:
                    report["matches_with_statistics"] += 1
                report["observations"].append({
                    "source_record_id": row["source_record_id"],
                    "competition_slug": competition,
                    "competition_id": row["competition_id"],
                    "source_url": match_url,
                    "statistics_count": len(stats),
                    "upstream_provider": meta["upstream_provider"],
                    "data_json_sha256": row["data_json_sha256"],
                    "stats_csv_sha256": row["stats_csv_sha256"],
                })
            except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError,
                    RuntimeError, urllib.error.URLError) as exc:
                report["errors"].append({"competition": competition, "match_url": match_url,
                                         "stage": "match_files", "error": type(exc).__name__,
                                         "detail": str(exc)})
            time.sleep(gap_seconds)
    report["coverage"] = _metric_coverage(observations)
    export_path = output / EXPORT_NAME
    export_path.write_text(json.dumps({
        "schema_version": 2,
        "source_id": SOURCE_ID,
        "generated_at_utc": report["generated_at_utc"],
        "attribution": report["attribution"],
        "coverage": report["coverage"],
        "observations": observations,
    }, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    report["export_path"] = str(export_path)
    if report["errors"]:
        report["status"] = "PARTIAL" if report["matches_fetched"] else "FAILED"
    elif report["matches_fetched"]:
        report["status"] = "COMPLETED"
    else:
        report["status"] = "COMPLETED_NO_NEW_MATCHES"
    resolved_state_path = Path(state_path) if state_path is not None else output / STATE_NAME
    _write_state(resolved_state_path, observations)
    report["state_path"] = str(resolved_state_path)
    report["report_path"] = str(output / "report.json")
    (output / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="data/feature_snapshots/cornerflick_statistics")
    parser.add_argument("--competitions", default=",".join(DEFAULT_COMPETITIONS))
    parser.add_argument("--max-matches", type=int, default=250)
    parser.add_argument("--gap-seconds", type=float, default=0.5)
    parser.add_argument("--no-resume", action="store_true")
    parser.add_argument("--state-file", default=None)
    args = parser.parse_args()
    report = collect(
        args.output_dir,
        competitions=tuple(x.strip() for x in args.competitions.split(",") if x.strip()),
        max_matches=args.max_matches,
        gap_seconds=args.gap_seconds,
        resume=not args.no_resume,
        state_path=args.state_file,
    )
    print(json.dumps({
        key: report[key] for key in (
            "status", "season_indexes_fetched", "matches_discovered",
            "matches_pending", "matches_skipped_existing",
            "matches_fetched", "matches_with_statistics", "statistics_rows", "errors",
        )
    }, indent=2, ensure_ascii=False))
    return 0 if report["status"] in {
        "COMPLETED", "COMPLETED_NO_NEW_MATCHES", "PARTIAL"
    } else 1


if __name__ == "__main__":
    raise SystemExit(main())
