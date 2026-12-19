"""Collect PitchAPI match statistics into a quarantine export.

The collector reads the reviewed target-league map, fetches each league's
current-season match list, selects recently finished matches, and fetches the
team-level statistics endpoint. Raw responses are retained under the archive
directory; the normalized export is consumed by the canonical ingestion step.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from ..source_control import require_source_operation, source_permission_snapshot

SOURCE_ID = "pitchapi"
API_ROOT = "https://api.pitchapi.dev/v1"
CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "pitchapi_competitions.json"
PARSER_VERSION = "pitchapi-statistics-export-v1"
USER_AGENT = "OpenFooty-Data-Engine/0.1 PitchAPI statistics collector"
DEFAULT_LOOKBACK_DAYS = 7
DEFAULT_MAX_MATCHES = 220
DEFAULT_MAX_REQUESTS = 260
TIMEOUT_SECONDS = 45
MIN_REQUEST_INTERVAL_SECONDS = 0.25

PERCENT_KEYS = {
    "ballPossession",
    "possession",
    "possessionPct",
    "passAccuracy",
    "aerialDuelsWonPercentage",
    "duelWonPercentage",
}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _clean(value: object) -> str:
    return str(value or "").strip()


def _number(value: object) -> float | None:
    if value is None:
        return None
    text = str(value).strip().replace(",", "")
    if not text:
        return None
    match = re.match(r"^[-+]?\d+(?:\.\d+)?", text)
    if match is None:
        return None
    return float(match.group(0))


def _format_value(value: float) -> str:
    if value.is_integer():
        return str(int(value))
    return f"{value:.6f}".rstrip("0").rstrip(".")


def _unit(key: str, item: dict[str, Any]) -> str:
    title = _clean(item.get("title")).casefold()
    format_type = _clean(item.get("format_type") or item.get("formatType")).casefold()
    if format_type == "percentage" or "possession" in title or key in PERCENT_KEYS:
        return "percent"
    if "double" in format_type or "float" in format_type:
        return "decimal"
    return "count"


def _read_config(path: str | Path = CONFIG_PATH) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("source_id") != SOURCE_ID:
        raise ValueError(f"{path} is not a PitchAPI competition map")
    leagues = payload.get("leagues")
    if not isinstance(leagues, list) or not leagues:
        raise ValueError(f"{path} has no leagues")
    seen: set[str] = set()
    for league in leagues:
        if not isinstance(league, dict):
            raise ValueError("PitchAPI league entry must be an object")
        for field in ("competition_id", "league_id", "name"):
            if not _clean(league.get(field)):
                raise ValueError(f"PitchAPI league entry is missing {field}")
        if league["league_id"] in seen:
            raise ValueError(f"Duplicate PitchAPI league ID: {league['league_id']}")
        seen.add(league["league_id"])
    return payload


def _season_id(competition_id: str, season: str) -> str:
    if "/" in season:
        start, end = season.split("/", 1)
        label = f"{start}-{end[-2:]}" if len(end) == 4 else f"{start}-{end}"
    else:
        label = season
    return f"{competition_id}:{label}"


def _season_label(season: str) -> str:
    if "/" in season:
        start, end = season.split("/", 1)
        return f"{start}/{end[-2:]}" if len(end) == 4 else season
    return season


def _request_json(
    url: str,
    *,
    api_key: str,
    opener: Callable[..., Any] = urllib.request.urlopen,
    sleeper: Callable[[float], None] = time.sleep,
    attempts: int = 2,
) -> tuple[dict[str, Any], bytes, str, int]:
    headers = {
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
        "X-API-KEY": api_key,
    }
    last_error: Exception | None = None
    for attempt in range(attempts):
        request = urllib.request.Request(url, headers=headers)
        try:
            with opener(request, timeout=TIMEOUT_SECONDS) as response:
                status_code = getattr(response, "status", None) or response.getcode()
                raw = response.read()
            if status_code != 200:
                raise RuntimeError(f"PitchAPI returned HTTP {status_code} for {url}")
            payload = json.loads(raw.decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("PitchAPI response must be a JSON object")
            return payload, raw, _iso(_now()), status_code
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code not in {429, 500, 502, 503, 504} or attempt == attempts - 1:
                raise
            retry_after = exc.headers.get("Retry-After")
            delay = float(retry_after) if retry_after and retry_after.isdigit() else 2 ** attempt
            sleeper(min(delay, 30))
        except urllib.error.URLError as exc:
            last_error = exc
            if attempt == attempts - 1:
                raise
            sleeper(2 ** attempt)
    raise RuntimeError(f"PitchAPI request failed: {last_error}")


def _period_all(payload: dict[str, Any]) -> list[dict[str, Any]]:
    data = payload.get("data")
    if not isinstance(data, dict):
        return []
    periods = data.get("periods")
    if not isinstance(periods, list):
        return []
    for period in periods:
        if isinstance(period, dict) and _clean(period.get("period")).casefold() in {"all", "match"}:
            groups = period.get("groups")
            return [group for group in groups if isinstance(group, dict)] if isinstance(groups, list) else []
    return []


def _team_metrics(
    payload: dict[str, Any],
) -> tuple[dict[str, dict[str, object]], list[dict[str, str]]]:
    metrics: dict[str, dict[str, object]] = {"home": {}, "away": {}}
    conflicts: list[dict[str, str]] = []
    for group in _period_all(payload):
        items = group.get("items")
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            key = _clean(item.get("key"))
            if not key:
                continue
            for side in ("home", "away"):
                display = item.get(side)
                numeric = _number(item.get(f"{side}Value"))
                if numeric is None:
                    numeric = _number(display)
                if numeric is None:
                    continue
                formatted = _format_value(numeric)
                previous = metrics[side].get(key)
                if previous is not None:
                    if previous["value"] != formatted:
                        conflicts.append({
                            "side": side,
                            "statistic": key,
                            "first_value": str(previous["value"]),
                            "later_value": formatted,
                        })
                    continue
                metrics[side][key] = {
                    "value": formatted,
                    "unit": _unit(key, item),
                }
    return metrics, conflicts


def _match_row(
    match: dict[str, Any],
    league: dict[str, Any],
    season: str,
    retrieved_at: str,
) -> dict[str, Any] | None:
    match_id = _clean(match.get("id"))
    home = match.get("home_team") if isinstance(match.get("home_team"), dict) else {}
    away = match.get("away_team") if isinstance(match.get("away_team"), dict) else {}
    kickoff = _clean(match.get("time_utc"))
    home_goals = match.get("score_home")
    away_goals = match.get("score_away")
    if not match_id or not kickoff or home_goals is None or away_goals is None:
        return None
    if not _clean(home.get("id")) or not _clean(away.get("id")):
        return None
    return {
        "source_id": SOURCE_ID,
        "source_event_id": match_id,
        "competition_id": league["competition_id"],
        "season_id": _season_id(league["competition_id"], season),
        "season_label": _season_label(season),
        "league_id": league["league_id"],
        "league_name": league["name"],
        "kickoff_utc": kickoff,
        "status": _clean(match.get("status")),
        "home_team_id": _clean(home.get("id")),
        "home_team": _clean(home.get("name")),
        "away_team_id": _clean(away.get("id")),
        "away_team": _clean(away.get("name")),
        "home_goals": int(home_goals),
        "away_goals": int(away_goals),
        "source_retrieved_at_utc": retrieved_at,
        "source_url": f"{API_ROOT}/matches/{match_id}/stats",
    }


def collect_pitchapi_statistics(
    *,
    archive_dir: str | Path,
    output_dir: str | Path,
    export_path: str | Path | None = None,
    config_path: str | Path = CONFIG_PATH,
    lookback_days: int = DEFAULT_LOOKBACK_DAYS,
    max_matches: int = DEFAULT_MAX_MATCHES,
    max_requests: int = DEFAULT_MAX_REQUESTS,
    now: datetime | None = None,
    api_key: str | None = None,
    opener: Callable[..., Any] = urllib.request.urlopen,
    sleeper: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    require_source_operation(SOURCE_ID, "collection")
    key = api_key or os.environ.get("PITCHAPI_API_KEY", "")
    if not key:
        raise RuntimeError("PITCHAPI_API_KEY is not configured")
    config = _read_config(config_path)
    season = _clean(config.get("season"))
    if not season:
        raise ValueError("PitchAPI competition map has no season")
    archive = Path(archive_dir)
    output = Path(output_dir)
    archive.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True, exist_ok=True)
    run_started = now or _now()
    window_start = run_started - timedelta(days=max(0, lookback_days))
    requests_attempted = 0
    observations: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    league_reports: list[dict[str, Any]] = []

    def request(url: str) -> tuple[dict[str, Any], bytes, str]:
        nonlocal requests_attempted
        if requests_attempted >= max_requests:
            raise RuntimeError(f"PitchAPI request budget exhausted at {max_requests}")
        requests_attempted += 1
        payload, raw, retrieved_at, _ = _request_json(
            url, api_key=key, opener=opener, sleeper=sleeper
        )
        if requests_attempted > 1:
            sleeper(MIN_REQUEST_INTERVAL_SECONDS)
        return payload, raw, retrieved_at

    candidates: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
    for league in config["leagues"]:
        league_url = (
            f"{API_ROOT}/leagues/{league['league_id']}/matches"
            f"?season={urllib.parse.quote(season, safe='')}&status=all"
        )
        try:
            payload, raw, retrieved_at = request(league_url)
        except Exception as exc:
            errors.append({"league_id": league["league_id"], "error": f"{type(exc).__name__}: {exc}"})
            continue
        (archive / f"league_{league['league_id']}.json").write_bytes(raw)
        data = payload.get("data")
        matches = data.get("matches") if isinstance(data, dict) else None
        if not isinstance(matches, list):
            errors.append({"league_id": league["league_id"], "error": "response has no data.matches"})
            continue
        finished: list[dict[str, Any]] = []
        for match in matches:
            if not isinstance(match, dict):
                continue
            if _clean(match.get("status")) != "finished":
                continue
            kickoff = _clean(match.get("time_utc"))
            try:
                kickoff_dt = datetime.fromisoformat(kickoff.replace("Z", "+00:00"))
            except ValueError:
                continue
            if kickoff_dt < window_start:
                continue
            if match.get("score_home") is None or match.get("score_away") is None:
                continue
            finished.append(match)
        for match in finished:
            row = _match_row(match, league, season, retrieved_at)
            if row is not None and row["source_event_id"] not in candidates:
                candidates[row["source_event_id"]] = (row, league)
        league_reports.append({
            "league_id": league["league_id"],
            "competition_id": league["competition_id"],
            "match_count": len(matches),
            "finished_in_window": len(finished),
            "selected_for_statistics": 0,
        })

    selected = sorted(
        candidates.values(), key=lambda pair: pair[0]["kickoff_utc"], reverse=True
    )[:max_matches]
    selected_counts = Counter(pair[1]["competition_id"] for pair in selected)
    for report in league_reports:
        report["selected_for_statistics"] = selected_counts.get(report["competition_id"], 0)

    for row, league in selected:
        match_id = row["source_event_id"]
        if requests_attempted >= max_requests:
            errors.append({
                "league_id": league["league_id"],
                "source_event_id": match_id,
                "error": "request budget exhausted before match statistics",
            })
            break
        stats_url = f"{API_ROOT}/matches/{match_id}/stats"
        try:
            stats_payload, stats_raw, stats_retrieved_at = request(stats_url)
        except Exception as exc:
            errors.append({
                "league_id": league["league_id"],
                "source_event_id": match_id,
                "error": f"{type(exc).__name__}: {exc}",
            })
            continue
        (archive / f"match_{match_id}_stats.json").write_bytes(stats_raw)
        metrics, conflicts = _team_metrics(stats_payload)
        if not metrics["home"] and not metrics["away"]:
            errors.append({
                "league_id": league["league_id"],
                "source_event_id": match_id,
                "error": "statistics response has no All-period metrics",
            })
            continue
        row["source_retrieved_at_utc"] = stats_retrieved_at
        row["teams"] = [
            {
                "home_away": "home",
                "team_id": row["home_team_id"],
                "team_name": row["home_team"],
                "metrics": {key: value["value"] for key, value in sorted(metrics["home"].items())},
                "metric_units": {key: value["unit"] for key, value in sorted(metrics["home"].items())},
            },
            {
                "home_away": "away",
                "team_id": row["away_team_id"],
                "team_name": row["away_team"],
                "metrics": {key: value["value"] for key, value in sorted(metrics["away"].items())},
                "metric_units": {key: value["unit"] for key, value in sorted(metrics["away"].items())},
            },
        ]
        row["metric_conflicts"] = conflicts
        observations.append(row)

    export = {
        "schema_version": 1,
        "source_id": SOURCE_ID,
        "parser_version": PARSER_VERSION,
        "generated_at_utc": _iso(_now()),
        "season": season,
        "lookback_days": lookback_days,
        "observations": observations,
        "source_permission": source_permission_snapshot(SOURCE_ID),
    }
    export_file = Path(export_path) if export_path else output / "pitchapi_statistics.json"
    export_file.parent.mkdir(parents=True, exist_ok=True)
    export_file.write_text(json.dumps(export, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    report = {
        "schema_version": 1,
        "report_type": "pitchapi_statistics_collection",
        "generated_at_utc": _iso(_now()),
        "source_id": SOURCE_ID,
        "season": season,
        "lookback_days": lookback_days,
        "requests_attempted": requests_attempted,
        "max_requests": max_requests,
        "league_count": len(config["leagues"]),
        "observation_count": len(observations),
        "metric_row_count": sum(
            len(team.get("metrics") or {})
            for observation in observations
            for team in observation.get("teams") or []
        ),
        "metric_conflict_count": sum(len(observation.get("metric_conflicts") or []) for observation in observations),
        "errors": errors,
        "leagues": league_reports,
        "export_path": str(export_file),
        "archive_dir": str(archive),
        "source_permission": source_permission_snapshot(SOURCE_ID),
        "prediction_use": False,
        "training_use": False,
    }
    report_path = output / f"pitchapi_collection_{_iso(_now()).replace(':', '').replace('-', '')}.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# PitchAPI statistics collection",
        "",
        f"- Generated UTC: {report['generated_at_utc']}",
        f"- Requests attempted: {report['requests_attempted']} / {report['max_requests']}",
        f"- Leagues: {report['league_count']}",
        f"- Observations: {report['observation_count']}",
        f"- Metric rows: {report['metric_row_count']}",
        f"- Metric conflicts: {report['metric_conflict_count']}",
        f"- Errors: {len(report['errors'])}",
        "",
        "Only completed matches in the configured lookback window are collected.",
        "Raw league and match-statistics responses are retained in the archive.",
    ]
    for league in report.get("leagues") or []:
        lines.append(
            f"- {league['competition_id']}: {league['match_count']} matches, "
            f"{league['finished_in_window']} finished in window, "
            f"{league['selected_for_statistics']} selected"
        )
    if report.get("errors"):
        lines.extend(["", "## Errors", ""])
        lines.extend(f"- {json.dumps(row, sort_keys=True)}" for row in report["errors"][:50])
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-dir", required=True)
    parser.add_argument("--output-dir", default="diagnostics")
    parser.add_argument("--export-path", default="")
    parser.add_argument("--config", default=str(CONFIG_PATH))
    parser.add_argument("--lookback-days", type=int, default=DEFAULT_LOOKBACK_DAYS)
    parser.add_argument("--max-matches", type=int, default=DEFAULT_MAX_MATCHES)
    parser.add_argument("--max-requests", type=int, default=DEFAULT_MAX_REQUESTS)
    args = parser.parse_args()
    report = collect_pitchapi_statistics(
        archive_dir=args.archive_dir,
        output_dir=args.output_dir,
        export_path=args.export_path or None,
        config_path=args.config,
        lookback_days=args.lookback_days,
        max_matches=args.max_matches,
        max_requests=args.max_requests,
    )
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    markdown_path = output / "pitchapi_collection.md"
    markdown_path.write_text(render_markdown(report), encoding="utf-8")
    print(json.dumps({
        "status": "COLLECTED",
        "requests_attempted": report["requests_attempted"],
        "observations": report["observation_count"],
        "metric_rows": report["metric_row_count"],
        "errors": len(report["errors"]),
        "export": report["export_path"],
    }, sort_keys=True))
    return 0 if not report["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
