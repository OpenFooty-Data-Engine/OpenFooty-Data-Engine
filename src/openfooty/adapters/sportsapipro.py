"""Bounded SportsAPI Pro secondary-source statistics collection.

This collector writes a quarantine export only. It never writes canonical
fixtures, results or match statistics. Canonical promotion is a separate
operation and requires the existing ST-06 scoped approval.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping

from ..source_control import require_source_operation, source_permission_snapshot

SOURCE_ID = "sportsapipro"
API_ROOT = "https://v2.football.sportsapipro.com"
CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "sportsapipro_competitions.json"
PARSER_VERSION = "sportsapipro-statistics-quarantine-v1"
USER_AGENT = "OpenFooty-Data-Engine/0.1 SportsAPI Pro secondary statistics collector"
DEFAULT_LOOKBACK_DAYS = 7
DEFAULT_MAX_MATCHES = 40
DEFAULT_MAX_REQUESTS = 80
DEFAULT_MAX_SCHEDULE_PAGES = 1
TIMEOUT_SECONDS = 45
MIN_REQUEST_INTERVAL_SECONDS = 6.1

REQUESTED_METRICS = {
    "shots": "totalShotsOnGoal",
    "shots_on_target": "shotsOnGoal",
    "possession": "ballPossession",
    "corners": "cornerKicks",
    "fouls": "fouls",
}

PERCENT_KEYS = {
    "ballPossession",
    "duelWonPercent",
    "wonTacklePercent",
    "groundDuelsPercentage",
    "aerialDuelsPercentage",
    "dribblesPercentage",
}
DECIMAL_KEYS = {
    "expectedGoals",
    "expectedGoalsOnTarget",
    "goalsPrevented",
    "avgRating",
    "topSpeed",
    "kilometersCoveredOutfieldPlayers",
    "metersCoveredHighSpeedRunning",
    "metersCoveredSprinting",
}
PITCHAPI_METRIC_MAP = {
    "ballPossession": "BallPossesion",
    "totalShotsOnGoal": "total_shots",
    "shotsOnGoal": "ShotsOnTarget",
    "cornerKicks": "corners",
    "fouls": "fouls",
    "expectedGoals": "expected_goals",
    "expectedGoalsOnTarget": "expected_goals_on_target",
    "passes": "passes",
    "accuratePasses": "accurate_passes",
    "yellowCards": "yellow_cards",
    "offsides": "Offsides",
    "goalkeeperSaves": "keeper_saves",
    "totalTackle": "matchstats.headers.tackles",
    "interceptionWon": "interceptions",
    "totalClearance": "clearances",
    "bigChanceCreated": "big_chance",
}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _clean(value: object) -> str:
    return str(value or "").strip()


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _number(value: object) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(",", "")
    if not text:
        return None
    match = re.search(r"[-+]?\d+(?:\.\d+)?", text)
    if match is None:
        return None
    return float(match.group(0))


def _format_value(value: float) -> str:
    if value.is_integer():
        return str(int(value))
    return f"{value:.6f}".rstrip("0").rstrip(".")


def _name_key(value: object) -> str:
    text = _clean(value).casefold()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def _identity_key(value: object) -> str:
    tokens = [
        token for token in _name_key(value).split()
        if token not in {
            "fc", "cf", "sc", "sv", "ac", "afc", "cfc", "club", "calcio",
            "the", "de", "of", "do", "da", "dos", "das", "del", "la", "le",
            "el", "st", "saint", "clube", "cp",
        }
    ]
    return " ".join(tokens)


def _read_config(path: str | Path = CONFIG_PATH) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("source_id") != SOURCE_ID:
        raise ValueError(f"{path} is not a SportsAPI Pro competition map")
    competitions = payload.get("competitions")
    if not isinstance(competitions, list) or not competitions:
        raise ValueError(f"{path} has no competitions")
    seen: set[str] = set()
    for competition in competitions:
        if not isinstance(competition, dict):
            raise ValueError("SportsAPI Pro competition entry must be an object")
        for field in ("competition_id", "name", "slug"):
            if not _clean(competition.get(field)):
                raise ValueError(f"SportsAPI Pro competition entry is missing {field}")
        if competition["competition_id"] in seen:
            raise ValueError(f"Duplicate SportsAPI Pro competition ID: {competition['competition_id']}")
        seen.add(competition["competition_id"])
    return payload


def _season_id(competition_id: str, season: str) -> str:
    if "/" in season:
        start, end = season.split("/", 1)
        label = f"{start}-{end[-2:]}" if len(end) == 4 else f"{start}-{end}"
    else:
        label = season
    return f"{competition_id}:{label}"


def _season_label(value: object, fallback: str) -> str:
    text = _clean(value)
    if re.fullmatch(r"\d{2}/\d{2}", text):
        start, end = text.split("/", 1)
        return f"20{start}/{end}"
    return text or fallback


def _request_json(
    url: str,
    *,
    api_key: str,
    opener: Callable[..., Any] = urllib.request.urlopen,
    sleeper: Callable[[float], None] = time.sleep,
    min_interval: float = MIN_REQUEST_INTERVAL_SECONDS,
    last_request_at: list[float] | None = None,
    attempts: int = 2,
) -> tuple[dict[str, Any] | None, bytes, str, int | None, str | None]:
    headers = {
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
        "x-api-key": api_key,
    }
    last_error: Exception | None = None
    for attempt in range(attempts):
        if last_request_at is not None and last_request_at:
            elapsed = time.monotonic() - last_request_at[0]
            if elapsed < min_interval:
                sleeper(min_interval - elapsed)
        if last_request_at is not None:
            last_request_at[:] = [time.monotonic()]
        request = urllib.request.Request(url, headers=headers)
        try:
            with opener(request, timeout=TIMEOUT_SECONDS) as response:
                status_code = getattr(response, "status", None) or response.getcode()
                raw = response.read()
            if status_code != 200:
                return None, raw, f"HTTP {status_code}", status_code, None
            payload = json.loads(raw.decode("utf-8"))
            if not isinstance(payload, dict):
                return None, raw, "response is not a JSON object", status_code, None
            return payload, raw, "", status_code, None
        except urllib.error.HTTPError as exc:
            raw = exc.read() if hasattr(exc, "read") else b""
            last_error = exc
            if exc.code in {401, 402, 403}:
                return None, raw, f"HTTP {exc.code}", exc.code, "provider_access_blocked"
            if exc.code not in {429, 500, 502, 503, 504} or attempt == attempts - 1:
                return None, raw, f"HTTP {exc.code}", exc.code, None
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            delay = float(retry_after) if retry_after and retry_after.isdigit() else 2 ** attempt
            sleeper(min(delay, 30))
        except urllib.error.URLError as exc:
            last_error = exc
            if attempt == attempts - 1:
                return None, b"", f"transport error: {exc.reason}", None, None
            sleeper(2 ** attempt)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            return None, b"", f"invalid JSON: {type(exc).__name__}", None, None
    return None, b"", f"request failed: {last_error}", None, None


def _event_competition(event: Mapping[str, Any], competitions: list[dict[str, Any]]) -> dict[str, Any] | None:
    tournament = event.get("tournament") if isinstance(event.get("tournament"), dict) else {}
    unique = tournament.get("uniqueTournament") if isinstance(tournament.get("uniqueTournament"), dict) else {}
    tournament_id = unique.get("id", tournament.get("id"))
    slug = _clean(unique.get("slug") or tournament.get("slug")).casefold()
    for competition in competitions:
        configured_id = competition.get("unique_tournament_id")
        if configured_id is None:
            if slug and slug == _clean(competition.get("slug")).casefold():
                return competition
            continue
        if tournament_id is None:
            continue
        try:
            if int(tournament_id) == int(configured_id):
                return competition
        except (TypeError, ValueError):
            continue
    return None


def _score(value: object) -> int | None:
    if isinstance(value, dict):
        for key in ("current", "display", "normaltime"):
            parsed = _number(value.get(key))
            if parsed is not None:
                return int(parsed)
        return None
    parsed = _number(value)
    return int(parsed) if parsed is not None else None


def _unit(key: str, display: str) -> str:
    text = display.casefold()
    if key in PERCENT_KEYS or text.endswith("%"):
        return "percent"
    if "km/h" in text:
        return "kmh"
    if text.endswith("km"):
        return "km"
    if key in DECIMAL_KEYS or "." in display:
        return "decimal"
    return "count"


def _metric_value(key: str, item: Mapping[str, Any], side: str) -> tuple[float | None, str]:
    display = _clean(item.get(f"{side}"))
    explicit = item.get(f"{side}Value")
    unit = _unit(key, display)
    if unit == "percent" and "%" in display:
        match = re.search(r"([-+]?\d+(?:\.\d+)?)\s*%", display)
        if match is not None:
            return float(match.group(1)), display
    value = _number(explicit)
    if value is None:
        value = _number(display)
    return value, display


def _metric_rows(statistics: Mapping[str, Any]) -> list[dict[str, Any]]:
    data = statistics.get("data") if isinstance(statistics.get("data"), dict) else {}
    periods = data.get("statistics") if isinstance(data.get("statistics"), list) else []
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for period in periods:
        if not isinstance(period, dict) or _clean(period.get("period")).upper() != "ALL":
            continue
        for group in period.get("groups", []):
            if not isinstance(group, dict):
                continue
            group_name = _clean(group.get("groupName"))
            for item in group.get("statisticsItems", []):
                if not isinstance(item, dict):
                    continue
                key = _clean(item.get("key"))
                if not key or key in seen:
                    continue
                seen.add(key)
                home_value, home_display = _metric_value(key, item, "home")
                away_value, away_display = _metric_value(key, item, "away")
                if home_value is None and away_value is None:
                    continue
                rows.append({
                    "statistic": key,
                    "name": _clean(item.get("name")),
                    "group": group_name,
                    "unit": _unit(key, home_display or away_display),
                    "home_value": home_value,
                    "away_value": away_value,
                    "home_display": home_display,
                    "away_display": away_display,
                })
    return rows


def _event_observation(
    event: Mapping[str, Any],
    competition: dict[str, Any],
    statistics: Mapping[str, Any],
    *,
    season: str,
    source_url: str,
    retrieved_at_utc: str,
    raw_sha256: str,
) -> dict[str, Any] | None:
    home_score = _score(event.get("homeScore"))
    away_score = _score(event.get("awayScore"))
    start_timestamp = _number(event.get("startTimestamp"))
    home_team = event.get("homeTeam") if isinstance(event.get("homeTeam"), dict) else {}
    away_team = event.get("awayTeam") if isinstance(event.get("awayTeam"), dict) else {}
    if home_score is None or away_score is None or start_timestamp is None:
        return None
    if not _clean(home_team.get("name")) or not _clean(away_team.get("name")):
        return None
    metrics = _metric_rows(statistics)
    if not metrics:
        return None
    kickoff = datetime.fromtimestamp(start_timestamp, timezone.utc)
    event_season = event.get("season") if isinstance(event.get("season"), dict) else {}
    season_label = _season_label(event_season.get("year"), season)
    tournament = event.get("tournament") if isinstance(event.get("tournament"), dict) else {}
    unique = tournament.get("uniqueTournament") if isinstance(tournament.get("uniqueTournament"), dict) else {}
    venue = event.get("venue") if isinstance(event.get("venue"), dict) else {}
    return {
        "source_id": SOURCE_ID,
        "source_event_id": str(event.get("id") or ""),
        "competition_id": competition["competition_id"],
        "competition_name": competition["name"],
        "season_id": _season_id(competition["competition_id"], season_label),
        "season_label": season_label,
        "unique_tournament_id": unique.get("id", tournament.get("id")),
        "kickoff_utc": _iso(kickoff),
        "status": _clean((event.get("status") or {}).get("type")),
        "home_team_id": str(home_team.get("id") or ""),
        "home_team": _clean(home_team.get("name")),
        "away_team_id": str(away_team.get("id") or ""),
        "away_team": _clean(away_team.get("name")),
        "home_goals": home_score,
        "away_goals": away_score,
        "venue": _clean(venue.get("name")),
        "source_url": source_url,
        "source_retrieved_at_utc": retrieved_at_utc,
        "raw_sha256": raw_sha256,
        "metrics": metrics,
    }


def _metric_row_csv(observation: Mapping[str, Any]) -> Iterable[dict[str, Any]]:
    for metric in observation["metrics"]:
        for side in ("home", "away"):
            value = metric.get(f"{side}_value")
            if value is None:
                continue
            yield {
                "source_id": SOURCE_ID,
                "source_event_id": observation["source_event_id"],
                "competition_id": observation["competition_id"],
                "season_id": observation["season_id"],
                "kickoff_utc": observation["kickoff_utc"],
                "home_team": observation["home_team"],
                "away_team": observation["away_team"],
                "side": side,
                "team_id": observation[f"{side}_team_id"],
                "team_name": observation[f"{side}_team"],
                "statistic": metric["statistic"],
                "statistic_name": metric["name"],
                "metric_family": metric["group"],
                "value": _format_value(float(value)),
                "unit": metric["unit"],
                "display": metric.get(f"{side}_display"),
                "source_url": observation["source_url"],
                "retrieved_at_utc": observation["source_retrieved_at_utc"],
                "raw_sha256": observation["raw_sha256"],
            }


def _coverage(observations: list[dict[str, Any]]) -> dict[str, Any]:
    by_competition: dict[str, dict[str, Any]] = {}
    metric_counts: Counter[str] = Counter()
    family_counts: Counter[str] = Counter()
    observations_with_all = 0
    for observation in observations:
        competition_id = observation["competition_id"]
        row = by_competition.setdefault(competition_id, {
            "competition_name": observation["competition_name"],
            "observations": 0,
            "metrics_present": Counter(),
        })
        row["observations"] += 1
        present = {metric["statistic"] for metric in observation["metrics"]}
        for label, key in REQUESTED_METRICS.items():
            if key in present:
                row["metrics_present"][label] += 1
                metric_counts[label] += 1
        for metric in observation["metrics"]:
            family_counts[metric["group"]] += 1
        if all(key in present for key in REQUESTED_METRICS.values()):
            observations_with_all += 1
    for row in by_competition.values():
        row["metrics_present"] = dict(sorted(row["metrics_present"].items()))
    present_labels = [label for label in REQUESTED_METRICS if metric_counts[label]]
    missing_labels = [label for label in REQUESTED_METRICS if not metric_counts[label]]
    if observations and not missing_labels:
        status = "QUALIFIED_ALL_REQUESTED_METRICS"
    elif present_labels:
        status = "PARTIAL_REQUESTED_METRICS"
    else:
        status = "NO_REQUESTED_METRICS"
    return {
        "status": status,
        "observations": len(observations),
        "observations_with_all_requested_metrics": observations_with_all,
        "requested_metrics": {
            label: {
                "key": key,
                "observations_with_metric": metric_counts[label],
            }
            for label, key in REQUESTED_METRICS.items()
        },
        "missing_requested_metrics": missing_labels,
        "metric_families": dict(sorted(family_counts.items())),
        "by_competition": dict(sorted(by_competition.items())),
    }


def _load_json(path: str | Path) -> dict[str, Any]:
    candidate = Path(path)
    if candidate.is_dir():
        preferred = candidate / "pitchapi_statistics.json"
        files = [preferred] if preferred.is_file() else []
        files.extend(sorted(item for item in candidate.glob("*.json") if item != preferred))
        for item in files:
            payload = json.loads(item.read_text(encoding="utf-8"))
            if isinstance(payload, dict) and isinstance(payload.get("observations"), list):
                return payload
        return {}
    if not candidate.is_file():
        return {}
    payload = json.loads(candidate.read_text(encoding="utf-8"))
    return payload if isinstance(payload, dict) else {}


def _pitchapi_lookup(payload: Mapping[str, Any]) -> dict[tuple[str, str, str], dict[str, Any]]:
    lookup: dict[tuple[str, str, str], dict[str, Any]] = {}
    for observation in payload.get("observations", []):
        if not isinstance(observation, dict):
            continue
        key = (
            _clean(observation.get("kickoff_utc"))[:10],
            _identity_key(observation.get("home_team")),
            _identity_key(observation.get("away_team")),
        )
        if all(key):
            lookup[key] = observation
    return lookup


def _compare_with_pitchapi(
    observations: list[dict[str, Any]],
    pitchapi_payload: Mapping[str, Any],
) -> dict[str, Any]:
    lookup = _pitchapi_lookup(pitchapi_payload)
    compared = 0
    exact = 0
    near = 0
    different = 0
    missing = 0
    matches: list[dict[str, Any]] = []
    for observation in observations:
        key = (
            observation["kickoff_utc"][:10],
            _identity_key(observation["home_team"]),
            _identity_key(observation["away_team"]),
        )
        other = lookup.get(key)
        if other is None:
            continue
        compared += 1
        other_metrics: dict[str, dict[str, str]] = {}
        for team in other.get("teams", []):
            if isinstance(team, dict) and team.get("home_away") in {"home", "away"}:
                other_metrics[team["home_away"]] = team.get("metrics", {})
        row = {
            "sportsapipro_event_id": observation["source_event_id"],
            "pitchapi_event_id": other.get("source_event_id"),
            "competition_id": observation["competition_id"],
            "kickoff_utc": observation["kickoff_utc"],
            "home_team": observation["home_team"],
            "away_team": observation["away_team"],
            "metrics_compared": 0,
            "exact": 0,
            "near": 0,
            "different": 0,
            "missing": 0,
            "examples": [],
        }
        for metric in observation["metrics"]:
            pitchapi_key = PITCHAPI_METRIC_MAP.get(metric["statistic"])
            if not pitchapi_key:
                continue
            for side in ("home", "away"):
                value = metric.get(f"{side}_value")
                if value is None:
                    continue
                other_value = _number(other_metrics.get(side, {}).get(pitchapi_key))
                if other_value is None:
                    missing += 1
                    row["missing"] += 1
                    continue
                row["metrics_compared"] += 1
                delta = abs(float(value) - other_value)
                if delta <= 0.001:
                    exact += 1
                    row["exact"] += 1
                elif delta <= max(0.5, abs(other_value) * 0.02):
                    near += 1
                    row["near"] += 1
                else:
                    different += 1
                    row["different"] += 1
                    if len(row["examples"]) < 5:
                        row["examples"].append({
                            "statistic": metric["statistic"],
                            "side": side,
                            "sportsapipro": value,
                            "pitchapi": other_value,
                        })
        matches.append(row)
    total = exact + near + different
    exact_ratio = (exact / total) if total else None
    if total >= 10 and exact_ratio is not None and exact_ratio >= 0.9:
        assessment = "LIKELY_COMMON_UPSTREAM_OR_REPACKAGED"
    elif total >= 10 and exact_ratio is not None and exact_ratio >= 0.5:
        assessment = "PARTIAL_VALUE_OVERLAP"
    elif total:
        assessment = "DIFFERENT_VALUES_NOT_PROOF_OF_INDEPENDENCE"
    else:
        assessment = "NO_COMPARABLE_OVERLAP"
    return {
        "compared_fixtures": compared,
        "metrics_compared": total,
        "exact": exact,
        "near": near,
        "different": different,
        "missing_in_pitchapi": missing,
        "exact_ratio": exact_ratio,
        "assessment": assessment,
        "conclusion": (
            "SportsAPI Pro documents itself as an aggregator. Upstream independence "
            "is not established by API access or score agreement. This comparison "
            "measures value overlap only; it cannot prove independence."
        ),
        "matches": matches,
    }


def _covered_fixture_keys(data_dir: str | Path | None, source_id: str) -> set[tuple[str, str, str, str]]:
    if not data_dir:
        return set()
    try:
        from ..csv_store import CsvStore
    except ImportError:
        return set()
    store = CsvStore(Path(data_dir))
    try:
        teams = {row.get("team_id"): row.get("name") for row in store.read("teams")}
        covered_ids = {
            row.get("fixture_id") for row in store.read("match_statistics")
            if _clean(row.get("source_id")) == source_id
        }
        if not covered_ids:
            return set()
        keys: set[tuple[str, str, str, str]] = set()
        for fixture in store.read("fixtures"):
            if fixture.get("fixture_id") not in covered_ids:
                continue
            keys.add((
                _clean(fixture.get("competition_id")),
                _clean(fixture.get("kickoff_date")),
                _identity_key(teams.get(fixture.get("home_team_id"))),
                _identity_key(teams.get(fixture.get("away_team_id"))),
            ))
        return keys
    except (FileNotFoundError, KeyError):
        return set()


def _event_is_covered(
    event: Mapping[str, Any],
    competition: dict[str, Any],
    covered: set[tuple[str, str, str, str]],
) -> bool:
    start_timestamp = _number(event.get("startTimestamp"))
    if start_timestamp is None:
        return False
    home_team = event.get("homeTeam") if isinstance(event.get("homeTeam"), dict) else {}
    away_team = event.get("awayTeam") if isinstance(event.get("awayTeam"), dict) else {}
    day = datetime.fromtimestamp(start_timestamp, timezone.utc).date().isoformat()
    key = (
        competition["competition_id"],
        day,
        _identity_key(home_team.get("name")),
        _identity_key(away_team.get("name")),
    )
    return key in covered


def collect_sportsapipro_statistics(
    output_dir: str | Path,
    *,
    archive_dir: str | Path | None = None,
    config_path: str | Path = CONFIG_PATH,
    lookback_days: int = DEFAULT_LOOKBACK_DAYS,
    max_matches: int = DEFAULT_MAX_MATCHES,
    max_requests: int = DEFAULT_MAX_REQUESTS,
    max_schedule_pages: int = DEFAULT_MAX_SCHEDULE_PAGES,
    season: str | None = None,
    api_key: str | None = None,
    opener: Callable[..., Any] = urllib.request.urlopen,
    sleeper: Callable[[float], None] = time.sleep,
    min_interval: float = MIN_REQUEST_INTERVAL_SECONDS,
    now: datetime | None = None,
    compare_pitchapi_artifact: str | Path | None = None,
    data_dir: str | Path | None = None,
    skip_covered_by: str | None = None,
) -> dict[str, Any]:
    require_source_operation(SOURCE_ID, "quarantine_collection")
    config = _read_config(config_path)
    competitions = config["competitions"]
    season = season or _clean(config.get("season")) or "2026/27"
    api_key = (api_key or os.environ.get("SPORTSAPI_PRO_API_KEY", "")).strip()
    output = Path(output_dir)
    raw_dir = output / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    archive = Path(archive_dir) if archive_dir else raw_dir
    archive.mkdir(parents=True, exist_ok=True)
    if not api_key:
        report = {
            "schema_version": 1,
            "source_id": SOURCE_ID,
            "parser_version": PARSER_VERSION,
            "generated_at_utc": _iso(now or _now()),
            "status": "SKIPPED_SECRET_MISSING",
            "reason": "SPORTSAPI_PRO_API_KEY is not configured; no provider request was sent.",
            "requests_attempted": 0,
            "observations_collected": 0,
        }
        _write_outputs(output, report, [], [])
        return report

    current = (now or _now()).astimezone(timezone.utc)
    dates = [current.date() - timedelta(days=offset) for offset in range(max(1, lookback_days))]
    covered = _covered_fixture_keys(data_dir, skip_covered_by) if skip_covered_by else set()
    last_request_at: list[float] = []
    requests_attempted = 0
    schedule_requests = 0
    statistics_requests = 0
    errors: list[dict[str, Any]] = []
    raw_files: list[dict[str, Any]] = []
    candidates: list[tuple[dict[str, Any], dict[str, Any], str]] = []
    seen_event_ids: set[str] = set()
    access_blocked = False

    for schedule_date in dates:
        if requests_attempted >= max_requests:
            break
        pages = max(1, max_schedule_pages)
        for page in range(1, pages + 1):
            if requests_attempted >= max_requests:
                break
            url = f"{API_ROOT}/api/schedule/{schedule_date.isoformat()}"
            if page > 1:
                url += f"?page={page}"
            payload, raw, error, status_code, block = _request_json(
                url,
                api_key=api_key,
                opener=opener,
                sleeper=sleeper,
                min_interval=min_interval,
                last_request_at=last_request_at,
            )
            requests_attempted += 1
            schedule_requests += 1
            raw_name = f"sportsapipro_schedule_{schedule_date.isoformat()}_p{page}.raw"
            raw_path = archive / raw_name
            if raw:
                raw_path.write_bytes(raw)
                raw_files.append({"name": raw_name, "url": url, "sha256": _sha256(raw), "bytes": len(raw)})
            if payload is None:
                errors.append({
                    "stage": "schedule",
                    "date": schedule_date.isoformat(),
                    "url": url,
                    "http_status": status_code,
                    "error": error,
                })
                if block:
                    access_blocked = True
                    break
                continue
            events = payload.get("events")
            if not isinstance(events, list):
                errors.append({
                    "stage": "schedule",
                    "date": schedule_date.isoformat(),
                    "url": url,
                    "error": "response has no events array",
                })
                continue
            for event in events:
                if not isinstance(event, dict):
                    continue
                status = _clean((event.get("status") or {}).get("type")).casefold()
                if status != "finished":
                    continue
                competition = _event_competition(event, competitions)
                if competition is None:
                    continue
                event_id = _clean(event.get("id"))
                if not event_id or event_id in seen_event_ids:
                    continue
                if covered and _event_is_covered(event, competition, covered):
                    continue
                seen_event_ids.add(event_id)
                candidates.append((event, competition, schedule_date.isoformat()))
            if access_blocked:
                break
            total_pages = payload.get("totalPages")
            if isinstance(total_pages, int) and page >= total_pages:
                break
        if access_blocked:
            break

    candidates.sort(key=lambda item: _number(item[0].get("startTimestamp")) or 0, reverse=True)
    observations: list[dict[str, Any]] = []
    for event, competition, _schedule_date in candidates[:max(0, max_matches)]:
        if requests_attempted >= max_requests:
            break
        event_id = _clean(event.get("id"))
        url = f"{API_ROOT}/api/match/{event_id}/statistics"
        payload, raw, error, status_code, block = _request_json(
            url,
            api_key=api_key,
            opener=opener,
            sleeper=sleeper,
            min_interval=min_interval,
            last_request_at=last_request_at,
        )
        requests_attempted += 1
        statistics_requests += 1
        raw_name = f"sportsapipro_match_{event_id}_statistics.raw"
        raw_path = archive / raw_name
        if raw:
            raw_path.write_bytes(raw)
            raw_files.append({"name": raw_name, "url": url, "sha256": _sha256(raw), "bytes": len(raw)})
        if payload is None:
            errors.append({
                "stage": "statistics",
                "event_id": event_id,
                "url": url,
                "http_status": status_code,
                "error": error,
            })
            if block:
                access_blocked = True
                break
            continue
        observation = _event_observation(
            event,
            competition,
            payload,
            season=season,
            source_url=url,
            retrieved_at_utc=_iso(_now()),
            raw_sha256=_sha256(raw),
        )
        if observation is None:
            errors.append({
                "stage": "normalize",
                "event_id": event_id,
                "error": "event has no usable score, kickoff or statistics",
            })
            continue
        observations.append(observation)
        if access_blocked:
            break

    coverage = _coverage(observations)
    provenance: dict[str, Any] = {
        "source_id": SOURCE_ID,
        "provider_role": "secondary_quarantine_qualification",
        "primary_source": "pitchapi",
        "upstream_lineage": "NOT_ESTABLISHED",
        "aggregator_disclosure": (
            "SportsAPI Pro terms describe aggregation of public information, original "
            "processing and licensed third-party data. Per-record upstream lineage is "
            "not exposed in the reviewed documentation."
        ),
        "independent_from_pitchapi": "NOT_ESTABLISHED",
    }
    if compare_pitchapi_artifact:
        pitchapi_payload = _load_json(compare_pitchapi_artifact)
        if pitchapi_payload:
            provenance["pitchapi_comparison"] = _compare_with_pitchapi(observations, pitchapi_payload)
            assessment = provenance["pitchapi_comparison"].get("assessment")
            if assessment == "LIKELY_COMMON_UPSTREAM_OR_REPACKAGED":
                provenance["independent_from_pitchapi"] = "NOT_INDEPENDENT_OBSERVED_HIGH_VALUE_OVERLAP"
            elif assessment == "DIFFERENT_VALUES_NOT_PROOF_OF_INDEPENDENCE":
                provenance["independent_from_pitchapi"] = "NOT_PROVEN_VALUES_DIFFER"
        else:
            provenance["pitchapi_comparison"] = {"assessment": "COMPARISON_ARTIFACT_NOT_FOUND"}
    if access_blocked:
        status = "PROVIDER_ACCESS_BLOCKED"
    elif observations:
        status = "COLLECTED_QUARANTINE"
    elif candidates:
        status = "NO_USABLE_STATISTICS"
    else:
        status = "NO_TARGET_FIXTURES"
    report = {
        "schema_version": 1,
        "source_id": SOURCE_ID,
        "parser_version": PARSER_VERSION,
        "generated_at_utc": _iso(now or _now()),
        "status": status,
        "season": season,
        "lookback_days": lookback_days,
        "dates_checked": [item.isoformat() for item in dates],
        "request_budget": {
            "max_requests": max_requests,
            "max_matches": max_matches,
            "max_schedule_pages": max_schedule_pages,
            "documented_daily_cap": 100,
        },
        "requests_attempted": requests_attempted,
        "schedule_requests": schedule_requests,
        "statistics_requests": statistics_requests,
        "target_fixtures_seen": len(candidates),
        "covered_fixtures_skipped": len(covered),
        "observations_collected": len(observations),
        "coverage": coverage,
        "provenance": provenance,
        "errors": errors,
        "raw_files": raw_files,
        "source_permission": source_permission_snapshot(SOURCE_ID),
    }
    _write_outputs(output, report, observations, raw_files)
    return report


def _write_outputs(
    output: Path,
    report: dict[str, Any],
    observations: list[dict[str, Any]],
    raw_files: list[dict[str, Any]],
) -> None:
    output.mkdir(parents=True, exist_ok=True)
    export = {
        "schema_version": 1,
        "source_id": SOURCE_ID,
        "parser_version": PARSER_VERSION,
        "generated_at_utc": report["generated_at_utc"],
        "season": report.get("season"),
        "source_permission": report.get("source_permission"),
        "observations": observations,
    }
    (output / "sportsapipro_statistics.json").write_text(
        json.dumps(export, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    rows = [row for observation in observations for row in _metric_row_csv(observation)]
    if rows:
        with (output / "sportsapipro_metric_rows.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    (output / "report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (output / "report.md").write_text(_report_markdown(report), encoding="utf-8")
    (output / "raw_manifest.json").write_text(
        json.dumps({"source_id": SOURCE_ID, "raw_files": raw_files}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _report_markdown(report: Mapping[str, Any]) -> str:
    coverage = report.get("coverage", {})
    lines = [
        f"# SportsAPI Pro secondary statistics — {report.get('generated_at_utc')}",
        "",
        f"- Status: `{report.get('status')}`",
        f"- Requests attempted: {report.get('requests_attempted')}",
        f"- Target fixtures seen: {report.get('target_fixtures_seen')}",
        f"- Observations collected: {report.get('observations_collected')}",
        f"- Coverage status: `{coverage.get('status')}`",
        f"- Independent from PitchAPI: `{report.get('provenance', {}).get('independent_from_pitchapi')}`",
        "",
        "## Requested metric coverage",
        "",
        "| Metric | Key | Observations |",
        "| --- | --- | ---: |",
    ]
    for label, item in coverage.get("requested_metrics", {}).items():
        lines.append(f"| {label} | `{item.get('key')}` | {item.get('observations_with_metric')} |")
    lines.extend(["", "## Metric families", ""])
    for family, count in coverage.get("metric_families", {}).items():
        lines.append(f"- {family}: {count}")
    errors = report.get("errors", [])
    if errors:
        lines.extend(["", "## Errors", ""])
        for error in errors[:20]:
            lines.append(f"- {error}")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="data/quarantine/sportsapipro_statistics")
    parser.add_argument("--archive-dir", default=None)
    parser.add_argument("--config", default=str(CONFIG_PATH))
    parser.add_argument("--lookback-days", type=int, default=DEFAULT_LOOKBACK_DAYS)
    parser.add_argument("--max-matches", type=int, default=DEFAULT_MAX_MATCHES)
    parser.add_argument("--max-requests", type=int, default=DEFAULT_MAX_REQUESTS)
    parser.add_argument("--max-schedule-pages", type=int, default=DEFAULT_MAX_SCHEDULE_PAGES)
    parser.add_argument("--season", default=None)
    parser.add_argument("--compare-pitchapi-artifact", default=None)
    parser.add_argument("--data-dir", default=None)
    parser.add_argument("--skip-covered-by", default=None)
    args = parser.parse_args(argv)
    report = collect_sportsapipro_statistics(
        args.output_dir,
        archive_dir=args.archive_dir,
        config_path=args.config,
        lookback_days=args.lookback_days,
        max_matches=args.max_matches,
        max_requests=args.max_requests,
        max_schedule_pages=args.max_schedule_pages,
        season=args.season,
        compare_pitchapi_artifact=args.compare_pitchapi_artifact,
        data_dir=args.data_dir,
        skip_covered_by=args.skip_covered_by,
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report.get("status") in {"COLLECTED_QUARANTINE", "NO_TARGET_FIXTURES"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
