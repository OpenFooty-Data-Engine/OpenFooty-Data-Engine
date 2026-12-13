#!/usr/bin/env python3
"""Bounded qualification audit for ESPN public soccer match-summary team stats.

The report contains team-level boxscore metrics only. It deliberately ignores
player statistics, athlete details, odds, betting links and free-text recaps.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_URL = "https://site.api.espn.com/apis/site/v2/sports/soccer"
PARSER_VERSION = "espn-team-summary-audit-v1"
CORE_METRICS = (
    "possessionPct",
    "totalShots",
    "shotsOnTarget",
    "totalPasses",
    "accuratePasses",
    "effectiveTackles",
    "totalTackles",
)

# Seven current-season samples cover the existing ESPN source expansion.
# Seven previous-season samples now cover every competition in the current ESPN expansion.
SAMPLES = (
    {"slug": "eng.1", "event_id": "401879233", "date": "20261121",
     "season_year": 2026, "home_id": "382", "away_id": "370"},
    {"slug": "fra.1", "event_id": "401876397", "date": "20261122",
     "season_year": 2026, "home_id": "6851", "away_id": "7868"},
    {"slug": "por.1", "event_id": "401885398", "date": "20261108",
     "season_year": 2026, "home_id": "3472", "away_id": "21607"},
    {"slug": "esp.2", "event_id": "401882300", "date": "20261122",
     "season_year": 2026, "home_id": "8447", "away_id": "92"},
    {"slug": "ita.2", "event_id": "401899547", "date": "20261122",
     "season_year": 2026, "home_id": "4055", "away_id": "3991"},
    {"slug": "ger.1", "event_id": "401884733", "date": "20261122",
     "season_year": 2026, "home_id": "3841", "away_id": "2950"},
    {"slug": "uefa.champions", "event_id": "401915306", "date": "20261104",
     "season_year": 2026, "home_id": "11420", "away_id": "382"},
    {"slug": "eng.1", "event_id": "740966", "date": "20260524",
     "season_year": 2025, "home_id": "331", "away_id": "360"},
    {"slug": "fra.1", "event_id": "746709", "date": "20260517",
     "season_year": 2025, "home_id": "6997", "away_id": "7868"},
    {"slug": "por.1", "event_id": "750544", "date": "20260516",
     "season_year": 2025, "home_id": "437", "away_id": "12215"},
    {"slug": "esp.2", "event_id": "748984", "date": "20260531",
     "season_year": 2025, "home_id": "6832", "away_id": "95"},
    {"slug": "ita.2", "event_id": "755090", "date": "20260508",
     "season_year": 2025, "home_id": "3257", "away_id": "106"},
    {"slug": "ger.1", "event_id": "747020", "date": "20260516",
     "season_year": 2025, "home_id": "132", "away_id": "122"},
    {"slug": "uefa.champions", "event_id": "401862897", "date": "20260530",
     "season_year": 2025, "home_id": "160", "away_id": "359"},
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_utc(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"Timezone-naive ESPN timestamp: {value}")
    return parsed.astimezone(timezone.utc)


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def request_json(url: str, attempts: int = 3) -> tuple[dict[str, Any], bytes, str]:
    headers = {
        "User-Agent": "OpenFooty-ESPN-Summary-Qualification/1.0",
        "Accept": "application/json",
    }
    for attempt in range(attempts):
        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                payload = response.read()
            retrieved_at = iso_utc(utc_now())
            decoded = json.loads(payload)
            if not isinstance(decoded, dict):
                raise ValueError(f"Expected JSON object from {url}")
            time.sleep(0.35)
            return decoded, payload, retrieved_at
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


def find_scoreboard_event(
    scoreboard: dict[str, Any], sample: dict[str, Any]
) -> dict[str, Any]:
    events = scoreboard.get("events")
    if not isinstance(events, list):
        raise ValueError("Scoreboard response has no events array")
    matches = [
        event for event in events
        if isinstance(event, dict) and str(event.get("id")) == sample["event_id"]
    ]
    if len(matches) != 1:
        raise ValueError(
            f"{sample['slug']} {sample['event_id']}: expected one event, found {len(matches)}"
        )
    event = matches[0]
    season = event.get("season") or {}
    if int(season.get("year", -1)) != sample["season_year"]:
        raise ValueError(
            f"{sample['slug']} {sample['event_id']}: season year "
            f"{season.get('year')} != {sample['season_year']}"
        )
    kickoff = parse_utc(str(event.get("date") or ""))
    if kickoff.strftime("%Y%m%d") != sample["date"]:
        raise ValueError(
            f"{sample['slug']} {sample['event_id']}: kickoff date "
            f"{kickoff.strftime('%Y%m%d')} != {sample['date']}"
        )

    competitions = event.get("competitions")
    if not isinstance(competitions, list) or not competitions:
        raise ValueError(f"{sample['event_id']}: missing competition record")
    competition = competitions[0]
    status = competition.get("status") or event.get("status") or {}
    status_type = status.get("type") or {}
    if not status_type.get("completed") and status_type.get("state") != "post":
        raise ValueError(f"{sample['event_id']}: event is not completed")

    competitors = competition.get("competitors")
    if not isinstance(competitors, list) or len(competitors) != 2:
        raise ValueError(f"{sample['event_id']}: expected exactly two competitors")
    team_ids: dict[str, str] = {}
    for competitor in competitors:
        home_away = competitor.get("homeAway")
        team_id = str(competitor.get("id") or (competitor.get("team") or {}).get("id") or "")
        if home_away not in {"home", "away"} or not team_id:
            raise ValueError(f"{sample['event_id']}: malformed competitor identity")
        team_ids[home_away] = team_id
    if team_ids.get("home") != sample["home_id"]:
        raise ValueError(
            f"{sample['event_id']}: home team {team_ids.get('home')} "
            f"!= expected {sample['home_id']}"
        )
    if team_ids.get("away") != sample["away_id"]:
        raise ValueError(
            f"{sample['event_id']}: away team {team_ids.get('away')} "
            f"!= expected {sample['away_id']}"
        )

    return {
        "event_id": str(event["id"]),
        "season_year": int(season["year"]),
        "season_slug": season.get("slug"),
        "kickoff_utc": iso_utc(kickoff),
        "home_team_id": team_ids["home"],
        "away_team_id": team_ids["away"],
        "home_team_name": next(
            str((item.get("team") or {}).get("displayName") or "")
            for item in competitors if item.get("homeAway") == "home"
        ),
        "away_team_name": next(
            str((item.get("team") or {}).get("displayName") or "")
            for item in competitors if item.get("homeAway") == "away"
        ),
        "status": status_type.get("name") or status_type.get("detail"),
    }


def extract_summary_teams(
    summary: dict[str, Any], fixture: dict[str, Any]
) -> tuple[list[dict[str, Any]], list[str]]:
    errors: list[str] = []
    boxscore = summary.get("boxscore") or {}
    teams = boxscore.get("teams")
    if not isinstance(teams, list) or len(teams) != 2:
        raise ValueError(f"{fixture['event_id']}: summary has no two-team boxscore")

    extracted: list[dict[str, Any]] = []
    seen_home_away: set[str] = set()
    for team_row in teams:
        team = team_row.get("team") or {}
        team_id = str(team.get("id") or "")
        home_away = team_row.get("homeAway")
        if home_away not in {"home", "away"}:
            errors.append(f"{fixture['event_id']}: invalid summary homeAway {home_away!r}")
            continue
        if home_away in seen_home_away:
            errors.append(f"{fixture['event_id']}: duplicate summary side {home_away}")
        seen_home_away.add(home_away)
        expected_id = (
            fixture["home_team_id"] if home_away == "home" else fixture["away_team_id"]
        )
        if team_id != expected_id:
            errors.append(
                f"{fixture['event_id']}: summary {home_away} team {team_id} "
                f"!= scoreboard team {expected_id}"
            )

        metrics: dict[str, float] = {}
        non_numeric_optional_metrics: list[str] = []
        for statistic in team_row.get("statistics") or []:
            name = statistic.get("name")
            value = statistic.get("displayValue")
            if not name or value is None:
                continue
            try:
                metrics[str(name)] = float(str(value).replace(",", ""))
            except ValueError:
                if str(name) in CORE_METRICS:
                    errors.append(
                        f"{fixture['event_id']} team {team_id}: "
                        f"non-numeric core metric {name}={value!r}"
                    )
                else:
                    non_numeric_optional_metrics.append(str(name))

        missing_core = [name for name in CORE_METRICS if name not in metrics]
        extracted.append({
            "team_id": team_id,
            "team_name": str(team.get("displayName") or team.get("name") or ""),
            "home_away": home_away,
            "metrics": metrics,
            "metric_count": len(metrics),
            "missing_core_metrics": missing_core,
            "non_numeric_optional_metrics": non_numeric_optional_metrics,
        })

    if seen_home_away != {"home", "away"}:
        errors.append(f"{fixture['event_id']}: summary does not contain home and away rows")
    if len(extracted) != 2:
        errors.append(f"{fixture['event_id']}: summary team extraction incomplete")
    for row in extracted:
        if row["missing_core_metrics"]:
            errors.append(
                f"{fixture['event_id']} {row['team_id']}: missing core metrics "
                + ", ".join(row["missing_core_metrics"])
            )
    return extracted, errors


def audit_sample(sample: dict[str, Any]) -> dict[str, Any]:
    scoreboard_url = (
        f"{BASE_URL}/{sample['slug']}/scoreboard?dates={sample['date']}"
    )
    scoreboard, scoreboard_bytes, scoreboard_retrieved = request_json(scoreboard_url)
    fixture = find_scoreboard_event(scoreboard, sample)
    summary_url = (
        f"{BASE_URL}/{sample['slug']}/summary?event={sample['event_id']}"
    )
    summary, summary_bytes, summary_retrieved = request_json(summary_url)
    teams, errors = extract_summary_teams(summary, fixture)
    return {
        "competition_slug": sample["slug"],
        "event_id": sample["event_id"],
        "season_year": sample["season_year"],
        "kickoff_utc": fixture["kickoff_utc"],
        "season_slug": fixture["season_slug"],
        "status": fixture["status"],
        "scoreboard_retrieved_at_utc": scoreboard_retrieved,
        "scoreboard_sha256": sha256_bytes(scoreboard_bytes),
        "summary_retrieved_at_utc": summary_retrieved,
        "summary_sha256": sha256_bytes(summary_bytes),
        "scoreboard_team_ids": {
            "home": fixture["home_team_id"],
            "away": fixture["away_team_id"],
        },
        "teams": teams,
        "warnings": [
            f"{sample['event_id']} team {team['team_id']}: non-numeric optional metrics "
            + ", ".join(team["non_numeric_optional_metrics"])
            for team in teams if team["non_numeric_optional_metrics"]
        ],
        "errors": errors,
        "pass": not errors and len(teams) == 2,
    }


def build_report() -> dict[str, Any]:
    report: dict[str, Any] = {
        "schema_version": "espn-team-summary-audit-v1",
        "parser_version": PARSER_VERSION,
        "source": "ESPN public soccer site API",
        "base_url": BASE_URL,
        "audited_at_utc": iso_utc(utc_now()),
        "samples": [],
        "errors": [],
        "warnings": [],
        "overall_pass": False,
        "core_metrics": list(CORE_METRICS),
        "limitations": [
            "No xG or tracked-shot coordinates were observed in the sampled team boxscores.",
            "No formation or team-sheet field is used by this audit.",
            "Metric availability varies by competition; absent values remain missing.",
            "The audit ignores player statistics, athlete details, odds, betting links and recaps.",
            "These are post-match observations for later fixtures, never features for the same match.",
        ],
    }
    metric_presence: Counter[str] = Counter()
    metric_presence_by_competition: dict[str, dict[str, Any]] = {}
    for sample in SAMPLES:
        try:
            result = audit_sample(sample)
        except Exception as exc:
            result = {
                "competition_slug": sample["slug"],
                "event_id": sample["event_id"],
                "season_year": sample["season_year"],
                "kickoff_utc": None,
                "teams": [],
                "errors": [f"{type(exc).__name__}: {exc}"],
                "pass": False,
            }
        report["samples"].append(result)
        competition_key = f"{sample['slug']}-{sample['season_year']}"
        competition_summary = metric_presence_by_competition.setdefault(
            competition_key, {"team_rows": 0, "metrics": Counter()}
        )
        for team in result.get("teams", []):
            metric_presence.update(team["metrics"].keys())
            competition_summary["team_rows"] += 1
            competition_summary["metrics"].update(team["metrics"].keys())
        report["errors"].extend(result.get("errors", []))
        report["warnings"].extend(result.get("warnings", []))

    report["metric_presence_team_rows"] = dict(sorted(metric_presence.items()))
    report["metric_presence_by_competition"] = {
        key: {
            "team_rows": value["team_rows"],
            "metrics": dict(sorted(value["metrics"].items())),
        }
        for key, value in sorted(metric_presence_by_competition.items())
    }
    report["sample_count"] = len(report["samples"])
    report["passed_sample_count"] = sum(
        sample["pass"] for sample in report["samples"]
    )
    report["team_rows_observed"] = sum(
        len(sample.get("teams", [])) for sample in report["samples"]
    )
    report["current_season_sample_count"] = sum(
        sample["season_year"] == 2026 for sample in report["samples"]
    )
    report["previous_season_sample_count"] = sum(
        sample["season_year"] == 2025 for sample in report["samples"]
    )
    report["overall_pass"] = (
        report["sample_count"] == len(SAMPLES)
        and report["passed_sample_count"] == len(SAMPLES)
        and not report["errors"]
    )
    return report


def write_reports(report: dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    date_stamp = report["audited_at_utc"][:10]
    json_path = output_dir / f"espn_team_summary_audit_{date_stamp}.json"
    md_path = output_dir / f"espn_team_summary_audit_{date_stamp}.md"
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    lines = [
        "# ESPN public match-summary team-statistics audit",
        "",
        f"- Audit time (UTC): {report['audited_at_utc']}",
        f"- Samples: {report.get('sample_count', 0)}",
        f"- Passed samples: {report.get('passed_sample_count', 0)}",
        f"- Team rows observed: {report.get('team_rows_observed', 0)}",
        f"- Current-season samples: {report.get('current_season_sample_count', 0)}",
        f"- Previous-season samples: {report.get('previous_season_sample_count', 0)}",
        f"- Overall pass: **{report['overall_pass']}**",
        "",
        "## Sample validation",
        "",
    ]
    for sample in report.get("samples", []):
        lines.append(
            f"- {sample['competition_slug']} / event {sample['event_id']} "
            f"({sample['season_year']}, {sample.get('kickoff_utc') or 'kickoff unavailable'}): "
            f"{'PASS' if sample['pass'] else 'FAIL'}; "
            f"teams={len(sample['teams'])}; "
            f"metric counts={[team['metric_count'] for team in sample.get('teams', [])]}"
        )
    lines.extend(["", "## Metric presence across team rows", ""])
    lines.extend(
        f"- {metric}: {count}/{report.get('team_rows_observed', 0)}"
        for metric, count in sorted(report.get("metric_presence_team_rows", {}).items())
    )
    lines.extend(["", "## Metric presence by competition and season", ""])
    for competition, coverage in sorted(
        report.get("metric_presence_by_competition", {}).items()
    ):
        lines.append(f"### {competition} ({coverage['team_rows']} team rows)")
        lines.extend(
            f"- {metric}: {count}/{coverage['team_rows']}"
            for metric, count in sorted(coverage["metrics"].items())
        )
        lines.append("")
    lines.extend(["", "## Limitations", ""])
    lines.extend(f"- {item}" for item in report["limitations"])
    if report.get("warnings"):
        lines.extend(["", "## Warnings (optional metrics preserved as missing)", ""])
        lines.extend(f"- {warning}" for warning in report["warnings"])
    if report.get("errors"):
        lines.extend(["", "## Errors", ""])
        lines.extend(f"- {error}" for error in report["errors"])
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run(output_dir: Path) -> dict[str, Any]:
    report = build_report()
    write_reports(report, output_dir)
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="diagnostics")
    args = parser.parse_args()
    report = run(Path(args.output_dir))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["overall_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
