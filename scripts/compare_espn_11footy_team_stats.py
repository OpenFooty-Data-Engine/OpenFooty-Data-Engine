#!/usr/bin/env python3
"""Compare ESPN team boxscores with retained 11footy feed statistics.

Only the match catalogue, team catalogue and team-statistics feed layer are read
from the archive. Player, event, lineup and report-layer tables are excluded.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

BASE_URL = "https://site.api.espn.com/apis/site/v2/sports/soccer"
PARSER_VERSION = "espn-11footy-overlap-v1"
SEASON_ID = "270"

# Five exact EPL overlaps from the retained 2026/27 archive.
SAMPLES = (
    {"event_id": "401879248", "date": "20261031",
     "kickoff_utc": "2026-10-31T12:30:00Z",
     "home": "Chelsea", "away": "Manchester United"},
    {"event_id": "401879246", "date": "20261101",
     "kickoff_utc": "2026-11-01T16:30:00Z",
     "home": "Liverpool", "away": "Arsenal"},
    {"event_id": "401878762", "date": "20261102",
     "kickoff_utc": "2026-11-02T20:00:00Z",
     "home": "Newcastle United", "away": "Everton"},
    {"event_id": "401878758", "date": "20261107",
     "kickoff_utc": "2026-11-07T12:30:00Z",
     "home": "Leeds United", "away": "Tottenham Hotspur"},
    {"event_id": "401879244", "date": "20261108",
     "kickoff_utc": "2026-11-08T14:00:00Z",
     "home": "Brighton & Hove Albion", "away": "Brentford"},
)

METRIC_MAP = {
    "shots": "totalShots",
    "shots_on_target": "shotsOnTarget",
    "shots_blocked": "blockedShots",
    "corners": "wonCorners",
    "fouls": "foulsCommitted",
    "offsides": "offsides",
    "yellow_cards": "yellowCards",
    "red_cards": "redCards",
    "possession_percent": "possessionPct",
    "passes": "totalPasses",
    "accurate_passes": "accuratePasses",
    "crosses": "totalCrosses",
    "accurate_crosses": "accurateCrosses",
    "long_balls": "totalLongBalls",
    "accurate_long_balls": "accurateLongBalls",
    "tackles": "totalTackles",
    "effective_tackles": "effectiveTackles",
    "interceptions": "interceptions",
    "clearances": "totalClearance",
    "effective_clearances": "effectiveClearance",
    "saves": "saves",
    "penalties_taken": "penaltyKickShots",
    "penalties_scored": "penaltyKickGoals",
}


def iso_utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_decimal(value: object) -> Decimal | None:
    if value is None or str(value).strip() == "":
        return None
    try:
        return Decimal(str(value).replace(",", "").strip())
    except InvalidOperation:
        return None


def normalize_name(value: object) -> str:
    return " ".join(str(value or "").casefold().split())


def load_archive(archive_path: Path) -> tuple[list[dict[str, str]], dict[str, str], list[dict[str, str]]]:
    with zipfile.ZipFile(archive_path) as archive:
        required = {"matches.csv", "teams.csv", "match_team_statistics.csv"}
        names = set(archive.namelist())
        missing = required - names
        if missing:
            raise ValueError("11footy archive missing required tables: " + ", ".join(sorted(missing)))
        matches = list(csv.DictReader(io.TextIOWrapper(archive.open("matches.csv"), encoding="utf-8")))
        teams_rows = list(csv.DictReader(io.TextIOWrapper(archive.open("teams.csv"), encoding="utf-8")))
        stats = list(csv.DictReader(io.TextIOWrapper(archive.open("match_team_statistics.csv"), encoding="utf-8")))

    team_names: dict[str, str] = {}
    for row in teams_rows:
        team_id = str(row["team_id"])
        if team_id in team_names:
            raise ValueError(f"Duplicate 11footy team id: {team_id}")
        team_names[team_id] = str(row["name"])
    feed_stats = [row for row in stats if row.get("layer") == "feed"]
    return matches, team_names, feed_stats


def find_archive_match(
    matches: list[dict[str, str]],
    team_names: dict[str, str],
    sample: dict[str, str],
) -> dict[str, str]:
    candidates = []
    for match in matches:
        if match.get("season_id") != SEASON_ID:
            continue
        if match.get("kickoff_utc") != sample["kickoff_utc"]:
            continue
        if match.get("status") not in {"played", "complete", "completed"}:
            continue
        home_name = team_names.get(str(match.get("home_team_id")))
        away_name = team_names.get(str(match.get("away_team_id")))
        if (
            normalize_name(home_name) == normalize_name(sample["home"])
            and normalize_name(away_name) == normalize_name(sample["away"])
        ):
            candidates.append(match)
    if len(candidates) != 1:
        raise ValueError(
            f"Expected one 11footy match for {sample['home']} vs {sample['away']} "
            f"at {sample['kickoff_utc']}; found {len(candidates)}"
        )
    return candidates[0]


def parse_espn_team_stats(summary: dict[str, Any]) -> dict[str, dict[str, Any]]:
    boxscore = summary.get("boxscore") or {}
    rows = boxscore.get("teams")
    if not isinstance(rows, list) or len(rows) != 2:
        raise ValueError("ESPN summary does not contain exactly two team boxscores")
    result: dict[str, dict[str, Any]] = {}
    for row in rows:
        side = str(row.get("homeAway") or "")
        if side not in {"home", "away"} or side in result:
            raise ValueError(f"Invalid/duplicate ESPN team side: {side!r}")
        team = row.get("team") or {}
        stats: dict[str, Decimal] = {}
        for item in row.get("statistics") or []:
            name = item.get("name")
            value = parse_decimal(item.get("displayValue"))
            if name and value is not None:
                stats[str(name)] = value
        result[side] = {
            "team_id": str(team.get("id") or ""),
            "team_name": str(team.get("displayName") or team.get("name") or ""),
            "metrics": stats,
        }
    if set(result) != {"home", "away"}:
        raise ValueError("ESPN summary is missing a home or away team")
    return result


def compare_metric_maps(
    archive_stats: dict[str, object],
    espn_stats: dict[str, Decimal],
) -> dict[str, Any]:
    comparisons: dict[str, Any] = {}
    missing: list[str] = []
    mismatches: list[str] = []
    for archive_key, espn_key in METRIC_MAP.items():
        archive_value = parse_decimal(archive_stats.get(archive_key))
        espn_value = espn_stats.get(espn_key)
        if archive_value is None or espn_value is None:
            missing.append(archive_key)
            continue
        equal = archive_value == espn_value
        comparisons[archive_key] = {
            "11footy": str(archive_value),
            "espn": str(espn_value),
            "equal": equal,
        }
        if not equal:
            mismatches.append(archive_key)
    return {
        "comparisons": comparisons,
        "compared_metric_count": len(comparisons),
        "missing_metrics": missing,
        "mismatched_metrics": mismatches,
        "exact_match_count": sum(item["equal"] for item in comparisons.values()),
    }


def request_json(url: str, attempts: int = 3) -> tuple[dict[str, Any], bytes, str]:
    headers = {
        "User-Agent": "OpenFooty-ESPN-11footy-Comparison/1.0",
        "Accept": "application/json",
    }
    for attempt in range(attempts):
        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                raw = response.read()
            retrieved_at = iso_utc_now()
            payload = json.loads(raw)
            if not isinstance(payload, dict):
                raise ValueError(f"Expected JSON object from {url}")
            time.sleep(0.35)
            return payload, raw, retrieved_at
        except urllib.error.HTTPError as exc:
            if exc.code not in {429, 500, 502, 503, 504} or attempt == attempts - 1:
                raise
            retry_after = exc.headers.get("Retry-After")
            delay = float(retry_after) if retry_after and retry_after.isdigit() else 2 ** attempt
            time.sleep(min(delay, 30))
        except urllib.error.URLError:
            if attempt == attempts - 1:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError(f"Unable to retrieve {url}")


def get_event(scoreboard: dict[str, Any], sample: dict[str, str]) -> dict[str, Any]:
    events = scoreboard.get("events")
    matches = [
        event for event in events or []
        if isinstance(event, dict) and str(event.get("id")) == sample["event_id"]
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected one ESPN event {sample['event_id']}, found {len(matches)}")
    event = matches[0]
    season = event.get("season") or {}
    if int(season.get("year", -1)) != 2026:
        raise ValueError(f"ESPN event {sample['event_id']} is not season 2026")
    kickoff = datetime.fromisoformat(str(event.get("date")).replace("Z", "+00:00"))
    if kickoff.tzinfo is None or kickoff.utcoffset() is None:
        raise ValueError("ESPN event kickoff is timezone-naive")
    kickoff_text = kickoff.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    if kickoff_text != sample["kickoff_utc"]:
        raise ValueError(f"ESPN kickoff mismatch: {kickoff_text}")

    competition = (event.get("competitions") or [None])[0]
    if not isinstance(competition, dict):
        raise ValueError("ESPN event missing competition object")
    status = competition.get("status") or event.get("status") or {}
    status_type = status.get("type") or {}
    if not status_type.get("completed") and status_type.get("state") != "post":
        raise ValueError("ESPN event is not completed")

    sides: dict[str, dict[str, str]] = {}
    for competitor in competition.get("competitors") or []:
        side = competitor.get("homeAway")
        team = competitor.get("team") or {}
        if side not in {"home", "away"} or side in sides:
            raise ValueError(f"Invalid ESPN competitor side {side!r}")
        sides[side] = {
            "name": str(team.get("displayName") or ""),
            "team_id": str(competitor.get("id") or team.get("id") or ""),
            "score": str(competitor.get("score") or ""),
        }
    if set(sides) != {"home", "away"}:
        raise ValueError("ESPN event missing home or away competitor")
    if normalize_name(sides["home"]["name"]) != normalize_name(sample["home"]):
        raise ValueError("ESPN home team does not match expected identity")
    if normalize_name(sides["away"]["name"]) != normalize_name(sample["away"]):
        raise ValueError("ESPN away team does not match expected identity")
    return {
        "kickoff_utc": kickoff_text,
        "season_year": int(season["year"]),
        "home": sides["home"],
        "away": sides["away"],
        "status": status_type.get("name") or status_type.get("detail"),
    }


def audit_sample(
    sample: dict[str, str],
    matches: list[dict[str, str]],
    team_names: dict[str, str],
    feed_stats: list[dict[str, str]],
) -> dict[str, Any]:
    scoreboard_url = f"{BASE_URL}/eng.1/scoreboard?dates={sample['date']}"
    scoreboard, scoreboard_bytes, scoreboard_retrieved = request_json(scoreboard_url)
    event = get_event(scoreboard, sample)
    archive_match = find_archive_match(matches, team_names, sample)

    if str(archive_match.get("home_goals")) != event["home"]["score"]:
        raise ValueError(f"11footy/ESPN home score mismatch for event {sample['event_id']}")
    if str(archive_match.get("away_goals")) != event["away"]["score"]:
        raise ValueError(f"11footy/ESPN away score mismatch for event {sample['event_id']}")

    match_id = str(archive_match["match_id"])
    match_rows = [
        row for row in feed_stats if str(row.get("match_id")) == match_id
    ]
    home_rows = [
        row for row in match_rows
        if str(row.get("team_id")) == str(archive_match["home_team_id"])
    ]
    away_rows = [
        row for row in match_rows
        if str(row.get("team_id")) == str(archive_match["away_team_id"])
    ]
    if len(home_rows) != 1 or len(away_rows) != 1:
        raise ValueError(
            f"Expected exactly one feed row per team for match {match_id}; "
            f"home={len(home_rows)}, away={len(away_rows)}"
        )
    home_archive = home_rows[0]
    away_archive = away_rows[0]

    summary_url = f"{BASE_URL}/eng.1/summary?event={sample['event_id']}"
    summary, summary_bytes, summary_retrieved = request_json(summary_url)
    espn_stats = parse_espn_team_stats(summary)

    team_results = []
    for side, archive_row in (("home", home_archive), ("away", away_archive)):
        summary_team = espn_stats[side]
        if summary_team["team_id"] != event[side]["team_id"]:
            raise ValueError(f"ESPN summary {side} team ID differs from scoreboard")
        if normalize_name(summary_team["team_name"]) != normalize_name(event[side]["name"]):
            raise ValueError(f"ESPN summary {side} team name differs from scoreboard")
        comparison = compare_metric_maps(archive_row, summary_team["metrics"])
        team_results.append({
            "side": side,
            "team_name": event[side]["name"],
            "11footy_team_id": str(archive_match[f"{side}_team_id"]),
            "espn_team_id": event[side]["team_id"],
            **comparison,
        })

    return {
        "event_id": sample["event_id"],
        "match_id_11footy": match_id,
        "kickoff_utc": event["kickoff_utc"],
        "home_team": event["home"]["name"],
        "away_team": event["away"]["name"],
        "score": f"{event['home']['score']}-{event['away']['score']}",
        "scoreboard_retrieved_at_utc": scoreboard_retrieved,
        "scoreboard_sha256": hashlib.sha256(scoreboard_bytes).hexdigest(),
        "summary_retrieved_at_utc": summary_retrieved,
        "summary_sha256": hashlib.sha256(summary_bytes).hexdigest(),
        "teams": team_results,
        "compared_metric_count": sum(t["compared_metric_count"] for t in team_results),
        "mismatch_count": sum(len(t["mismatched_metrics"]) for t in team_results),
        "missing_metric_count": sum(len(t["missing_metrics"]) for t in team_results),
        "pass": (
            all(t["compared_metric_count"] >= 20 for t in team_results)
            and all(not t["mismatched_metrics"] for t in team_results)
        ),
    }


def build_report(archive_path: Path) -> dict[str, Any]:
    report: dict[str, Any] = {
        "schema_version": "espn-11footy-overlap-audit-v1",
        "parser_version": PARSER_VERSION,
        "audited_at_utc": iso_utc_now(),
        "source_a": "11footy retained match_team_statistics.csv layer=feed",
        "source_b": "ESPN public soccer scoreboard and match-summary API",
        "season_id": SEASON_ID,
        "metric_mapping": METRIC_MAP,
        "samples": [],
        "errors": [],
        "overall_pass": False,
        "boundary": (
            "Only matches.csv, teams.csv and match_team_statistics.csv layer=feed are read. "
            "No player, event, lineup, report-layer, odds or betting data is accessed."
        ),
    }
    try:
        matches, team_names, feed_stats = load_archive(archive_path)
        report["archive_match_rows"] = len(matches)
        report["archive_team_rows"] = len(team_names)
        report["archive_feed_stat_rows"] = len(feed_stats)
        for sample in SAMPLES:
            try:
                result = audit_sample(sample, matches, team_names, feed_stats)
            except Exception as exc:
                result = {
                    "event_id": sample["event_id"],
                    "kickoff_utc": sample["kickoff_utc"],
                    "home_team": sample["home"],
                    "away_team": sample["away"],
                    "teams": [],
                    "compared_metric_count": 0,
                    "mismatch_count": 0,
                    "missing_metric_count": 0,
                    "errors": [f"{type(exc).__name__}: {exc}"],
                    "pass": False,
                }
            report["samples"].append(result)
            report["errors"].extend(result.get("errors", []))
        report["sample_count"] = len(report["samples"])
        report["passed_sample_count"] = sum(sample["pass"] for sample in report["samples"])
        report["compared_metric_count"] = sum(
            sample["compared_metric_count"] for sample in report["samples"]
        )
        report["mismatch_count"] = sum(
            sample["mismatch_count"] for sample in report["samples"]
        )
        report["missing_metric_count"] = sum(
            sample["missing_metric_count"] for sample in report["samples"]
        )
        report["overall_pass"] = (
            report["sample_count"] == len(SAMPLES)
            and report["passed_sample_count"] == len(SAMPLES)
            and report["mismatch_count"] == 0
            and not report["errors"]
        )
    except Exception as exc:
        report["errors"].append(f"{type(exc).__name__}: {exc}")
        report["sample_count"] = len(report["samples"])
        report["passed_sample_count"] = 0
        report["compared_metric_count"] = 0
        report["mismatch_count"] = 0
        report["missing_metric_count"] = 0
    return report


def write_reports(report: dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = report["audited_at_utc"][:10]
    json_path = output_dir / f"espn_11footy_overlap_{stamp}.json"
    md_path = output_dir / f"espn_11footy_overlap_{stamp}.md"
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    lines = [
        "# ESPN / 11footy team-statistics overlap audit",
        "",
        f"- Audit time (UTC): {report['audited_at_utc']}",
        f"- Samples: {report.get('sample_count', 0)}",
        f"- Passed samples: {report.get('passed_sample_count', 0)}",
        f"- Compared metric values: {report.get('compared_metric_count', 0)}",
        f"- Exact mismatches: {report.get('mismatch_count', 0)}",
        f"- Missing metric pairs: {report.get('missing_metric_count', 0)}",
        f"- Overall pass: **{report['overall_pass']}**",
        "",
        "## Match-level results",
        "",
    ]
    for sample in report.get("samples", []):
        lines.append(
            f"- Event {sample['event_id']}: {sample['home_team']} vs {sample['away_team']} "
            f"({sample['kickoff_utc']}), {sample.get('score', 'score unavailable')}; "
            f"{'PASS' if sample['pass'] else 'FAIL'}; "
            f"compared={sample['compared_metric_count']}; "
            f"mismatches={sample['mismatch_count']}; "
            f"missing={sample['missing_metric_count']}"
        )
        for team in sample.get("teams", []):
            lines.append(
                f"  - {team['side']} {team['team_name']}: "
                f"{team['exact_match_count']}/{team['compared_metric_count']} exact"
            )
    lines.extend(["", "## Boundary", "", report["boundary"]])
    if report.get("errors"):
        lines.extend(["", "## Errors", ""])
        lines.extend(f"- {error}" for error in report["errors"])
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run(archive_path: Path, output_dir: Path) -> dict[str, Any]:
    report = build_report(archive_path)
    write_reports(report, output_dir)
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", required=True)
    parser.add_argument("--output-dir", default="diagnostics")
    args = parser.parse_args()
    report = run(Path(args.archive), Path(args.output_dir))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["overall_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
