"""Incremental, team-level ESPN match-summary quarantine collector.

Only boxscore.teams statistics are retained. Player-level statistics, athlete
details, news text, odds and recaps are intentionally ignored.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from ..source_control import (
    SourceControlError,
    require_source_operation,
    source_permission_snapshot,
)

SOURCE_ID = "espn"
API_ROOT = "https://site.api.espn.com/apis/site/v2/sports/soccer"
PARSER_VERSION = "1"
MAX_REQUESTS_PER_RUN = 10
TIMEOUT_SECONDS = 45
USER_AGENT = "OpenFooty-Data-Engine/0.1 ESPN team-summary collector"
QUALIFIED_LEAGUES = {
    "eng.1", "fra.1", "por.1", "esp.2", "ita.2", "ger.1", "uefa.champions",
}
CORE_METRICS = (
    "possessionPct",
    "totalShots",
    "shotsOnTarget",
    "totalPasses",
    "accuratePasses",
    "effectiveTackles",
    "totalTackles",
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_utc(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timestamp must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_utc(value: object, field: str) -> datetime:
    raw = str(value or "").strip()
    if not raw:
        raise ValueError(f"Missing timestamp: {field}")
    parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"Timezone-naive timestamp: {field}")
    return parsed.astimezone(timezone.utc)


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def canonical_sha256(payload: Any) -> str:
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return sha256_bytes(encoded)


def parse_numeric(value: object) -> float | None:
    if value is None or str(value).strip() == "":
        return None
    try:
        return float(str(value).replace(",", "").strip())
    except ValueError:
        return None


def event_key(fixture: dict[str, Any]) -> str:
    return (
        f"{fixture['season_label']}/{fixture['competition_slug']}/"
        f"{fixture['source_event_id']}"
    )


def select_completed_fixtures(
    report: dict[str, Any],
    *,
    season_year: int | None = None,
    season_years: set[int] | None = None,
) -> list[dict[str, Any]]:
    if report.get("source_id") != SOURCE_ID:
        raise ValueError("Fixture report is not from the ESPN source")
    fixtures = report.get("fixtures")
    if not isinstance(fixtures, list):
        raise ValueError("ESPN fixture report must contain fixtures[]")

    if season_years is None:
        if season_year is None:
            season_year = 2026
        season_years = {int(season_year)}
    else:
        season_years = {int(year) for year in season_years}
    if not season_years:
        raise ValueError("season_years must not be empty")

    selected: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in fixtures:
        if not isinstance(row, dict):
            raise ValueError("ESPN fixture row must be an object")
        if row.get("status") != "completed" or row.get("status_completed") is not True:
            continue
        if row.get("season") is None or int(row["season"]) not in season_years:
            continue
        slug = str(row.get("competition_slug") or "")
        if slug not in QUALIFIED_LEAGUES:
            raise ValueError(f"Unqualified ESPN competition slug: {slug!r}")
        event_id = str(row.get("source_event_id") or "")
        home_id = str(row.get("home_team_id") or "")
        away_id = str(row.get("away_team_id") or "")
        home_name = str(row.get("home_team") or "")
        away_name = str(row.get("away_team") or "")
        kickoff = iso_utc(parse_utc(row.get("kickoff_utc"), "kickoff_utc"))
        if not event_id or not home_id or not away_id or not home_name or not away_name:
            raise ValueError("Completed ESPN fixture is missing event/team identity")
        if home_id == away_id:
            raise ValueError(f"ESPN fixture {event_id} has identical home and away team IDs")
        row_season_year = int(row["season"])
        fixture = {
            "source_id": SOURCE_ID,
            "source_event_id": event_id,
            "competition_slug": slug,
            "season_year": row_season_year,
            "season_label": f"{row_season_year}/{str(row_season_year + 1)[-2:]}",
            "home_team_id": home_id,
            "home_team": home_name,
            "away_team_id": away_id,
            "away_team": away_name,
            "home_score": row.get("home_score"),
            "away_score": row.get("away_score"),
            "kickoff_utc": kickoff,
            "fixture_retrieved_at_utc": row.get("retrieved_at_utc"),
            "fixture_source_url": row.get("source_url"),
            "status": row.get("status"),
            "status_type": row.get("status_type"),
        }
        key = event_key(fixture)
        if key in seen:
            raise ValueError(f"Duplicate completed ESPN fixture identity: {key}")
        seen.add(key)
        selected.append(fixture)
    return sorted(selected, key=lambda item: (item["kickoff_utc"], item["competition_slug"], item["source_event_id"]))


def fetch_summary(
    fixture: dict[str, Any],
    *,
    opener: Callable[..., Any] = urllib.request.urlopen,
    sleeper: Callable[[float], None] = time.sleep,
    attempts: int = 2,
) -> tuple[dict[str, Any], bytes, str]:
    url = (
        f"{API_ROOT}/{fixture['competition_slug']}/summary"
        f"?event={fixture['source_event_id']}"
    )
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    for attempt in range(attempts):
        request = urllib.request.Request(url, headers=headers)
        try:
            with opener(request, timeout=TIMEOUT_SECONDS) as response:
                status_code = getattr(response, "status", None)
                if status_code is None:
                    status_code = response.getcode()
                if status_code != 200:
                    raise RuntimeError(f"ESPN returned HTTP {status_code} for {url}")
                raw = response.read()
            payload = json.loads(raw.decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("ESPN summary response must be a JSON object")
            retrieved_at = iso_utc(utc_now())
            sleeper(0.35)
            return payload, raw, retrieved_at
        except urllib.error.HTTPError as exc:
            if exc.code not in {429, 500, 502, 503, 504} or attempt == attempts - 1:
                raise
            retry_after = exc.headers.get("Retry-After")
            delay = float(retry_after) if retry_after and retry_after.isdigit() else 2 ** attempt
            sleeper(min(delay, 30))
        except urllib.error.URLError:
            if attempt == attempts - 1:
                raise
            sleeper(2 ** attempt)
    raise RuntimeError(f"Unable to retrieve ESPN summary for {fixture['source_event_id']}")


_FULL_MATCH_SCOPES = frozenset({
    "all", "full", "full_match", "fullmatch", "match", "total",
})


def _statistic_scope(statistic: dict[str, Any]) -> str | None:
    for key in ("period", "scope", "periodName", "period_name"):
        value = statistic.get(key)
        if value not in (None, ""):
            return str(value).strip()
    return None


def _is_full_match_scope(value: str) -> bool:
    normalized = value.strip().casefold().replace("-", "_").replace(" ", "_")
    return normalized in _FULL_MATCH_SCOPES


def build_observation(
    fixture: dict[str, Any],
    summary: dict[str, Any],
    raw_response: bytes,
    retrieved_at_utc: str,
) -> dict[str, Any]:
    boxscore = summary.get("boxscore") or {}
    rows = boxscore.get("teams")
    if not isinstance(rows, list) or len(rows) != 2:
        raise ValueError(
            f"ESPN event {fixture['source_event_id']} has no two-team boxscore"
        )

    teams: dict[str, dict[str, Any]] = {}
    for row in rows:
        side = str(row.get("homeAway") or "")
        if side not in {"home", "away"} or side in teams:
            raise ValueError(
                f"ESPN event {fixture['source_event_id']} has invalid/duplicate side {side!r}"
            )
        team = row.get("team") or {}
        team_id = str(team.get("id") or "")
        team_name = str(team.get("displayName") or team.get("name") or "")
        expected_id = fixture[f"{side}_team_id"]
        expected_name = fixture[f"{side}_team"]
        if team_id != expected_id or team_name.casefold() != expected_name.casefold():
            raise ValueError(
                f"ESPN event {fixture['source_event_id']} {side} summary identity "
                f"does not match the scoreboard fixture"
            )

        metrics: dict[str, float] = {}
        non_numeric_metrics: list[str] = []
        non_full_match_scopes: list[str] = []
        for statistic in row.get("statistics") or []:
            name = str(statistic.get("name") or "")
            if not name:
                continue
            scope = _statistic_scope(statistic)
            if scope is not None and not _is_full_match_scope(scope):
                non_full_match_scopes.append(f"{name}:{scope}")
                continue
            value = parse_numeric(statistic.get("displayValue"))
            if value is None:
                if statistic.get("displayValue") not in (None, ""):
                    non_numeric_metrics.append(name)
                continue
            metrics[name] = value
        missing_core = [name for name in CORE_METRICS if name not in metrics]
        teams[side] = {
            "team_id": team_id,
            "team_name": team_name,
            "home_away": side,
            "metrics": dict(sorted(metrics.items())),
            "metric_count": len(metrics),
            "missing_core_metrics": missing_core,
            "non_numeric_metrics": sorted(non_numeric_metrics),
            "non_full_match_metrics": sorted(non_full_match_scopes),
        }

    if set(teams) != {"home", "away"}:
        raise ValueError(f"ESPN event {fixture['source_event_id']} missing home/away team")
    ordered_teams = [teams["home"], teams["away"]]
    team_stats_hash = canonical_sha256(ordered_teams)

    def parse_score(value: object) -> int | None:
        raw = "" if value is None else str(value).strip()
        return int(raw) if raw.isdigit() else None

    home_score_raw = fixture.get("home_score")
    away_score_raw = fixture.get("away_score")
    home_goals = parse_score(home_score_raw)
    away_goals = parse_score(away_score_raw)
    match_result_hash = canonical_sha256({
        "home_score_raw": home_score_raw,
        "away_score_raw": away_score_raw,
        "home_goals": home_goals,
        "away_goals": away_goals,
    })
    record_hash = canonical_sha256({
        "team_stats_sha256": team_stats_hash,
        "match_result_sha256": match_result_hash,
    })
    summary_url = (
        f"{API_ROOT}/{fixture['competition_slug']}/summary"
        f"?event={fixture['source_event_id']}"
    )
    non_full_match_metrics = sorted(
        item for team in ordered_teams for item in team.get("non_full_match_metrics", [])
    )
    return {
        "schema_version": 1,
        "source_id": SOURCE_ID,
        "source_event_id": fixture["source_event_id"],
        "competition_slug": fixture["competition_slug"],
        "season_year": fixture["season_year"],
        "season_label": fixture["season_label"],
        "kickoff_utc": fixture["kickoff_utc"],
        "home_team_id": fixture["home_team_id"],
        "home_team": fixture["home_team"],
        "away_team_id": fixture["away_team_id"],
        "away_team": fixture["away_team"],
        "home_score_raw": home_score_raw,
        "away_score_raw": away_score_raw,
        "home_goals": home_goals,
        "away_goals": away_goals,
        "score_complete": home_goals is not None and away_goals is not None,
        "match_result_sha256": match_result_hash,
        "record_sha256": record_hash,
        "status": "completed",
        "fixture_retrieved_at_utc": fixture.get("fixture_retrieved_at_utc"),
        "fixture_source_url": fixture.get("fixture_source_url"),
        "summary_source_url": summary_url,
        "source_retrieved_at_utc": retrieved_at_utc,
        "source_response_sha256": sha256_bytes(raw_response),
        "team_stats_sha256": team_stats_hash,
        "parser_version": PARSER_VERSION,
        "period_scope": "FULL_MATCH" if not non_full_match_metrics else "PERIOD_NOT_FULL_MATCH",
        "non_full_match_metrics": non_full_match_metrics,
        "teams": ordered_teams,
        "team_stats_missing_core_metric_count": sum(
            len(team["missing_core_metrics"]) for team in ordered_teams
        ),
        "data_boundary": (
            "Team-level boxscore statistics only. Player details, news text, leaders, "
            "odds, betting links and raw provider response are excluded."
        ),
        "canonical_ingestion": False,
        "prediction_use": False,
        "training_use": False,
    }


def load_archive_index(archive_dir: Path) -> dict[str, Any]:
    path = archive_dir / "archive_index.json"
    if not path.exists():
        return {
            "schema_version": 1,
            "archive_type": "espn_private_team_summary_archive",
            "observations": {},
            "revisions": {},
        }
    payload = json.loads(path.read_text(encoding="utf-8"))
    if (
        payload.get("schema_version") != 1
        or not isinstance(payload.get("observations"), dict)
        or not isinstance(payload.get("revisions"), dict)
    ):
        raise ValueError("Invalid ESPN summary archive_index.json")
    return payload


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _observation_path(archive_dir: Path, fixture: dict[str, Any]) -> Path:
    return (
        archive_dir
        / "observations"
        / fixture["season_label"]
        / fixture["competition_slug"]
        / f"{fixture['source_event_id']}.json"
    )


def _revision_path(
    archive_dir: Path, fixture: dict[str, Any], retrieved_at_utc: str
) -> Path:
    safe_timestamp = retrieved_at_utc.replace(":", "").replace("-", "")
    return (
        archive_dir
        / "revisions"
        / fixture["season_label"]
        / fixture["competition_slug"]
        / fixture["source_event_id"]
        / f"{safe_timestamp}.json"
    )


def apply_observation(
    archive_dir: Path,
    index: dict[str, Any],
    fixture: dict[str, Any],
    observation: dict[str, Any],
) -> str:
    key = event_key(fixture)
    entry = index["observations"].get(key)
    if entry is None:
        path = _observation_path(archive_dir, fixture)
        if path.exists():
            raise FileExistsError(
                f"Observation file exists but index entry is missing; refusing overwrite: {path}"
            )
        _write_json(path, observation)
        index["observations"][key] = {
            "path": path.relative_to(archive_dir).as_posix(),
            "source_event_id": fixture["source_event_id"],
            "competition_slug": fixture["competition_slug"],
            "season_year": fixture["season_year"],
            "kickoff_utc": fixture["kickoff_utc"],
            "team_stats_sha256": observation["team_stats_sha256"],
            "match_result_sha256": observation["match_result_sha256"],
            "record_sha256": observation["record_sha256"],
            "source_response_sha256": observation["source_response_sha256"],
            "last_source_response_sha256": observation["source_response_sha256"],
            "first_retrieved_at_utc": observation["source_retrieved_at_utc"],
            "last_checked_at_utc": observation["source_retrieved_at_utc"],
            "revision_count": 0,
        }
        index["revisions"].setdefault(key, [])
        return "new"

    entry["last_checked_at_utc"] = observation["source_retrieved_at_utc"]
    entry["last_source_response_sha256"] = observation["source_response_sha256"]
    if entry.get("record_sha256", entry.get("team_stats_sha256")) == observation["record_sha256"]:
        return "unchanged"

    revision_path = _revision_path(
        archive_dir, fixture, observation["source_retrieved_at_utc"]
    )
    if revision_path.exists():
        raise FileExistsError(f"Revision file already exists; refusing overwrite: {revision_path}")
    _write_json(revision_path, observation)
    index["revisions"].setdefault(key, []).append(
        revision_path.relative_to(archive_dir).as_posix()
    )
    entry["team_stats_sha256"] = observation["team_stats_sha256"]
    entry["match_result_sha256"] = observation["match_result_sha256"]
    entry["record_sha256"] = observation["record_sha256"]
    entry["source_response_sha256"] = observation["source_response_sha256"]
    entry["revision_count"] = len(index["revisions"][key])
    entry["latest_revision_path"] = revision_path.relative_to(archive_dir).as_posix()
    return "revision"


def rebuild_metric_coverage(
    archive_dir: Path, index: dict[str, Any]
) -> dict[str, Any]:
    coverage: dict[str, dict[str, Any]] = {}
    for key, entry in index["observations"].items():
        relative_path = entry.get("latest_revision_path") or entry["path"]
        observation_path = archive_dir / relative_path
        observation = json.loads(observation_path.read_text(encoding="utf-8"))
        slug = str(entry["competition_slug"])
        bucket = coverage.setdefault(
            slug,
            {"team_rows": 0, "missing_core_metric_team_rows": 0, "metrics": {}},
        )
        for team in observation.get("teams", []):
            bucket["team_rows"] += 1
            if team.get("missing_core_metrics"):
                bucket["missing_core_metric_team_rows"] += 1
            for metric in team.get("metrics", {}):
                bucket["metrics"][metric] = bucket["metrics"].get(metric, 0) + 1
    return {
        slug: {
            "team_rows": item["team_rows"],
            "missing_core_metric_team_rows": item["missing_core_metric_team_rows"],
            "metrics": dict(sorted(item["metrics"].items())),
        }
        for slug, item in sorted(coverage.items())
    }


def _should_recheck(
    fixture: dict[str, Any],
    entry: dict[str, Any],
    *,
    now: datetime,
    recheck_days: int,
) -> bool:
    if recheck_days <= 0:
        return False
    kickoff = parse_utc(fixture["kickoff_utc"], "kickoff_utc")
    if kickoff < now - timedelta(days=recheck_days):
        return False
    last_checked = entry.get("last_checked_at_utc")
    if not last_checked:
        return True
    return parse_utc(last_checked, "last_checked_at_utc") < now - timedelta(hours=20)


def export_observations(archive_dir: Path, output_path: Path) -> dict[str, Any]:
    """Export the latest archived observation for every ESPN event.

    The export is ingestion-ready but remains provider evidence: it carries the
    ESPN event identity, canonical-side team names and the original provenance
    needed to match a canonical fixture later.
    """
    index = load_archive_index(archive_dir)
    observations: list[dict[str, Any]] = []
    for key in sorted(index["observations"]):
        entry = index["observations"][key]
        relative_path = entry.get("latest_revision_path") or entry.get("path")
        if not relative_path:
            raise ValueError(f"ESPN archive entry {key} has no observation path")
        path = archive_dir / relative_path
        payload = json.loads(path.read_text(encoding="utf-8"))
        if payload.get("source_id") != SOURCE_ID:
            raise ValueError(f"ESPN archive observation {path} has the wrong source_id")
        if str(payload.get("source_event_id") or "") != str(entry.get("source_event_id") or ""):
            raise ValueError(f"ESPN archive observation {path} does not match its index entry")
        observations.append(payload)
    export = {
        "schema_version": 1,
        "source_id": SOURCE_ID,
        "generated_at_utc": iso_utc(utc_now()),
        "observation_count": len(observations),
        "observations": observations,
    }
    _write_json(output_path, export)
    return export


def collect_summaries(
    fixture_report: dict[str, Any],
    archive_dir: str | Path,
    *,
    output_dir: str | Path = "diagnostics",
    max_requests: int = MAX_REQUESTS_PER_RUN,
    recheck_days: int = 2,
    now: datetime | None = None,
    season_years: set[int] | None = None,
    fetcher: Callable[[dict[str, Any]], tuple[dict[str, Any], bytes, str]] = fetch_summary,
    control_path: str | Path | None = None,
) -> dict[str, Any]:
    if max_requests < 1 or max_requests > MAX_REQUESTS_PER_RUN:
        raise ValueError(f"max_requests must be between 1 and {MAX_REQUESTS_PER_RUN}")
    if recheck_days < 0 or recheck_days > 7:
        raise ValueError("recheck_days must be between 0 and 7")

    now = now or utc_now()
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    now = now.astimezone(timezone.utc)
    policy_error = ""
    try:
        require_source_operation(SOURCE_ID, "quarantine_collection", path=control_path)
    except SourceControlError as exc:
        policy_error = str(exc)
    fixtures = [] if policy_error else select_completed_fixtures(
        fixture_report, season_years=season_years
    )
    archive = Path(archive_dir)
    archive.mkdir(parents=True, exist_ok=True)
    index = load_archive_index(archive)

    pending = [
        fixture for fixture in fixtures
        if event_key(fixture) not in index["observations"]
    ]
    pending.sort(key=lambda item: (item["kickoff_utc"], item["competition_slug"]))
    rechecks = [
        fixture for fixture in fixtures
        if event_key(fixture) in index["observations"]
        and _should_recheck(
            fixture,
            index["observations"][event_key(fixture)],
            now=now,
            recheck_days=recheck_days,
        )
    ]
    rechecks.sort(key=lambda item: (item["kickoff_utc"], item["competition_slug"]))
    candidates = pending + rechecks
    selected = candidates[:max_requests]

    counts = {"new": 0, "unchanged": 0, "revision": 0}
    errors: list[str] = []
    attempts = 0
    successes = 0
    rate_limited = False
    for fixture in selected:
        attempts += 1
        try:
            summary, raw_response, retrieved_at = fetcher(fixture)
            observation = build_observation(
                fixture, summary, raw_response, retrieved_at
            )
            outcome = apply_observation(archive, index, fixture, observation)
            counts[outcome] += 1
            successes += 1
        except Exception as exc:
            errors.append(
                f"{fixture['competition_slug']} event {fixture['source_event_id']}: "
                f"{type(exc).__name__}: {exc}"
            )
            if isinstance(exc, urllib.error.HTTPError) and exc.code == 429:
                rate_limited = True
                break

    if attempts:
        index["updated_at_utc"] = iso_utc(now)
    index["metric_coverage_by_competition"] = rebuild_metric_coverage(archive, index)
    if attempts or index.get("metric_coverage_by_competition"):
        _write_json(archive / "archive_index.json", index)

    if policy_error:
        status = "BLOCKED_BY_POLICY"
    elif not fixtures:
        status = "NO_CANDIDATES"
    elif not candidates:
        status = "NO_STATISTICS"
    elif rate_limited:
        status = "RATE_LIMITED"
    elif attempts and successes == 0:
        status = "FAILED"
    elif errors:
        status = "PARTIAL"
    elif counts["new"] + counts["revision"] == 0:
        status = "NO_STATISTICS"
    else:
        status = "OBSERVED"

    report = {
        "schema_version": 1,
        "report_type": "espn_incremental_team_summary_collection",
        "generated_at_utc": iso_utc(now),
        "source_id": SOURCE_ID,
        "fixture_window_start": fixture_report.get("window", {}).get("start_date"),
        "fixture_window_days": fixture_report.get("window", {}).get("days"),
        "status": status,
        "completed_fixture_count": len(fixtures),
        "season_years": sorted(season_years) if season_years else [2026],
        "already_archived_before_run_count": len(fixtures) - len(pending),
        "pending_before_run_count": len(pending),
        "recheck_candidates_count": len(rechecks),
        "request_budget": max_requests,
        "requests_attempted": attempts,
        "max_http_attempts_upper_bound": max_requests * 2,
        "new_observation_count": counts["new"],
        "unchanged_recheck_count": counts["unchanged"],
        "revision_count": counts["revision"],
        "deferred_candidate_count": max(0, len(candidates) - len(selected)),
        "archive_observation_count": len(index["observations"]),
        "archive_revision_count": sum(len(items) for items in index["revisions"].values()),
        "metric_coverage_by_competition": index.get("metric_coverage_by_competition", {}),
        "errors": errors,
        "successful_request_count": successes,
        "failed_request_count": len(errors),
        "rate_limited": rate_limited,
        "policy_error": policy_error,
        "source_permissions": source_permission_snapshot(SOURCE_ID, path=control_path),
        "canonical_ingestion": False,
        "prediction_use": False,
        "training_use": False,
        "overall_pass": status in {"OBSERVED", "PARTIAL"},
        "data_boundary": (
            "Private append-only team-level archive. No player names, player statistics, "
            "news text, leaders, odds, betting links, recaps or raw provider payloads."
        ),
    }

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    stamp = report["generated_at_utc"][:10]
    _write_json(output / f"espn_summary_collection_{stamp}.json", report)
    lines = [
        "# ESPN completed match-summary collection",
        "",
        f"- Generated UTC: {report['generated_at_utc']}",
        f"- Completed fixtures in rolling window: {len(fixtures)}",
        f"- New observations: {counts['new']}",
        f"- Unchanged rechecks: {counts['unchanged']}",
        f"- Revisions: {counts['revision']}",
        f"- Summary events requested: {attempts}/{max_requests}",
        f"- Maximum HTTP attempts including one retry: {report['max_http_attempts_upper_bound']}",
        f"- Deferred candidates: {report['deferred_candidate_count']}",
        f"- Archive observations: {report['archive_observation_count']}",
        f"- Archive revisions: {report['archive_revision_count']}",
        f"- Status: {report['status']}",
        f"- Overall pass: {report['overall_pass']}",
        "",
        report["data_boundary"],
    ]
    if report["metric_coverage_by_competition"]:
        lines.extend(["", "## Metric coverage by competition", ""])
        for slug, coverage in report["metric_coverage_by_competition"].items():
            lines.append(
                f"### {slug}: {coverage['team_rows']} team rows; "
                f"{coverage['missing_core_metric_team_rows']} with missing core metrics"
            )
            lines.extend(
                f"- {metric}: {count}/{coverage['team_rows']}"
                for metric, count in coverage["metrics"].items()
            )
    if errors:
        lines.extend(["", "## Errors", ""])
        lines.extend(f"- {error}" for error in errors)
    (output / f"espn_summary_collection_{stamp}.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture-report", required=True, type=Path)
    parser.add_argument("--archive-dir", required=True, type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("diagnostics"))
    parser.add_argument("--max-requests", type=int, default=MAX_REQUESTS_PER_RUN)
    parser.add_argument("--recheck-days", type=int, default=2)
    parser.add_argument(
        "--season-years",
        default="2025,2026",
        help="Comma-separated in-scope season start years",
    )
    parser.add_argument(
        "--export-path",
        type=Path,
        help="Write ingestion-ready observations for every archived ESPN event",
    )
    args = parser.parse_args()
    fixture_report = json.loads(args.fixture_report.read_text(encoding="utf-8"))
    season_years = {
        int(item.strip())
        for item in str(args.season_years).split(",")
        if item.strip()
    }
    report = collect_summaries(
        fixture_report,
        args.archive_dir,
        output_dir=args.output_dir,
        max_requests=args.max_requests,
        recheck_days=args.recheck_days,
        season_years=season_years,
    )
    if args.export_path:
        export = export_observations(args.archive_dir, args.export_path)
        report["export_path"] = str(args.export_path)
        report["export_observation_count"] = export["observation_count"]
    print(json.dumps(report, indent=2, sort_keys=True))
    # Per-event failures are reported and evaluated by the workflow after
    # successful observations have been committed to the private archive branch.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
