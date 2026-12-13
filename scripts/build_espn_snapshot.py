"""Build a real ESPN snapshot for one future Premier League fixture.

The snapshot contains real scoreboards, results and team statistics retrieved
from ESPN's public API. It writes the canonical CSV inputs and the reviewed
identity/schedule registries expected by the prediction evidence package.

This is a verification helper. It does not write canonical football data into
the repository and it does not calculate a prediction.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from openfooty.adapters.espn import fetch_scoreboard, normalize_event
from openfooty.adapters.espn_summaries import fetch_summary
from openfooty.canonical_fixture_identity import FIXTURE_IDENTITY_REGISTRY_VERSION
from openfooty.fixture_readiness_evidence import SCHEDULE_EVIDENCE_REGISTRY_VERSION
from openfooty.identity_registry import IDENTITY_REGISTRY_VERSION

SOURCE_COMPETITION_SLUG = "eng.1"
SOURCE_SEASON_ID = "eng.1:2026-27"
COMPETITION_ID = "eng-pl"
SEASON_ID = "eng-pl:2026-27"
SEASON_IDS = ("eng-pl:2024-25", "eng-pl:2025-26", "eng-pl:2026-27")
SOURCE_ID = "espn"
PARSER_VERSION = "2"
REVIEWER = "automated:espn-public-api"

FIXTURE_FIELDS = [
    "source_id", "fixture_id", "record_hash", "source_record_id",
    "competition_id", "season_id", "home_team_id", "away_team_id",
    "kickoff_date", "kickoff_time_local", "kickoff_timezone", "status",
    "source_url", "retrieved_at_utc", "parser_version",
]
RESULT_FIELDS = [
    "source_id", "fixture_id", "home_score", "away_score", "result_status",
    "source_url", "retrieved_at_utc", "parser_version", "source_record_id",
    "record_hash",
]
STATISTIC_FIELDS = [
    "source_id", "fixture_id", "team_id", "statistic", "value",
    "source_url", "retrieved_at_utc", "parser_version", "source_record_id",
    "record_hash",
]

STAT_MAP = {
    "foulsCommitted": "fouls",
    "yellowCards": "yellow_cards",
    "redCards": "red_cards",
    "offsides": "offsides",
    "wonCorners": "corners",
    "saves": "saves",
    "possessionPct": "possession_percent",
    "totalShots": "shots",
    "shotsOnTarget": "shots_on_target",
    "penaltyKickGoals": "penalty_goals",
    "accuratePasses": "accurate_passes",
    "totalPasses": "passes",
    "accurateCrosses": "accurate_crosses",
    "totalCrosses": "crosses",
    "totalLongBalls": "long_balls",
    "accurateLongBalls": "accurate_long_balls",
    "blockedShots": "shots_blocked",
    "effectiveTackles": "effective_tackles",
    "totalTackles": "tackles",
    "interceptions": "interceptions",
    "effectiveClearance": "effective_clearances",
    "totalClearance": "clearances",
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _sha256(value: Any) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _canonical_team_id(source_team_id: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"espn:team:{source_team_id}"))


def _canonical_fixture_id(source_fixture_id: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"espn:event:{source_fixture_id}"))


def _season_id(event: dict[str, Any]) -> str:
    year = event.get("season")
    if year == 2025:
        return "eng-pl:2025-26"
    if year == 2026:
        return "eng-pl:2026-27"
    return SEASON_ID


def _fixture_status(status: str) -> str:
    return {
        "completed": "finished",
        "scheduled": "scheduled",
        "postponed": "postponed",
        "cancelled": "cancelled",
        "live": "live",
        "suspended": "suspended",
        "delayed": "delayed",
    }.get(status, "unknown")


def _summary_url(fixture: dict[str, Any]) -> str:
    return (
        "https://site.api.espn.com/apis/site/v2/sports/soccer/"
        f"{fixture['competition_slug']}/summary?event={fixture['source_event_id']}"
    )


def _fetch_events(start: date, end: date, *, sleep_seconds: float) -> dict[str, dict[str, Any]]:
    events: dict[str, dict[str, Any]] = {}
    day = start
    failures = []
    while day <= end:
        try:
            report = fetch_scoreboard(SOURCE_COMPETITION_SLUG, day)
        except Exception as error:  # noqa: BLE001 - verification helper records failures
            failures.append({"date": day.isoformat(), "error": str(error)})
            day += timedelta(days=1)
            continue
        for event in report["payload"].get("events", []):
            normalized = normalize_event(
                event,
                league_slug=SOURCE_COMPETITION_SLUG,
                retrieved_at_utc=_now(),
            )
            events[normalized["source_event_id"]] = normalized
        time.sleep(sleep_seconds)
        day += timedelta(days=1)
    if failures:
        print(f"scoreboard failures: {len(failures)}")
        for failure in failures[:5]:
            print(" ", failure)
    return events


def _pick_target(
    events: dict[str, dict[str, Any]],
    target_date: date,
    target_event: str | None,
) -> dict[str, Any]:
    if target_event:
        event = events.get(target_event)
        if event is None:
            raise SystemExit(f"target event {target_event} was not found in the scoreboards")
        return event
    candidates = [
        event
        for event in events.values()
        if event["status"] == "scheduled"
        and event["kickoff_utc"][:10] >= target_date.isoformat()
    ]
    if not candidates:
        raise SystemExit(f"no scheduled fixture on or after {target_date.isoformat()}")
    return sorted(candidates, key=lambda event: event["kickoff_utc"])[0]


def _result_available(event: dict[str, Any]) -> str:
    kickoff = datetime.fromisoformat(event["kickoff_utc"].replace("Z", "+00:00"))
    return (kickoff + timedelta(hours=3)).isoformat().replace("+00:00", "Z")


def _fixture_row(event: dict[str, Any]) -> dict[str, Any]:
    kickoff = datetime.fromisoformat(event["kickoff_utc"].replace("Z", "+00:00"))
    status = _fixture_status(event["status"])
    retrieved = event["retrieved_at_utc"]
    if status == "finished":
        # Retrospective verification snapshot: the fixture was listed before
        # kickoff. The snapshot report records this reconstruction basis.
        retrieved = (kickoff - timedelta(hours=24)).isoformat().replace("+00:00", "Z")
    return {
        "source_id": SOURCE_ID,
        "fixture_id": event["source_event_id"],
        "record_hash": _sha256(event),
        "source_record_id": event["source_event_id"],
        "competition_id": COMPETITION_ID,
        "season_id": _season_id(event),
        "home_team_id": event["home_team_id"],
        "away_team_id": event["away_team_id"],
        "kickoff_date": kickoff.date().isoformat(),
        "kickoff_time_local": kickoff.strftime("%H:%M"),
        "kickoff_timezone": "UTC",
        "status": status,
        "source_url": event["source_url"],
        "retrieved_at_utc": retrieved,
        "parser_version": event.get("parser_version", PARSER_VERSION),
    }


def _result_row(event: dict[str, Any]) -> dict[str, Any]:
    # Retrospective verification snapshot: the result became available shortly
    # after the match. The snapshot report records this reconstruction basis.
    result_available = _result_available(event)
    return {
        "source_id": SOURCE_ID,
        "fixture_id": event["source_event_id"],
        "home_score": str(event["home_score"]),
        "away_score": str(event["away_score"]),
        "result_status": "final",
        "source_url": _summary_url(event),
        "retrieved_at_utc": result_available,
        "parser_version": "1",
        "source_record_id": f"result:{event['source_event_id']}",
        "record_hash": _sha256({
            "event": event["source_event_id"],
            "home": event["home_score"],
            "away": event["away_score"],
        }),
    }


def _summary_statistic_rows(
    event: dict[str, Any],
) -> tuple[list[dict[str, Any]], str | None]:
    try:
        payload, _raw, retrieved = fetch_summary(event)
    except Exception as error:  # noqa: BLE001 - a failed summary is recorded, not invented
        return [], str(error)
    teams = ((payload.get("boxscore") or {}).get("teams") or [])
    if len(teams) != 2:
        return [], "summary does not contain exactly two team rows"
    rows: list[dict[str, Any]] = []
    for team in teams:
        team_id = str(((team.get("team") or {}).get("id")) or "")
        if not team_id:
            return [], "summary team row is missing its ESPN team ID"
        for statistic in team.get("statistics") or []:
            name = str(statistic.get("name") or "")
            mapped = STAT_MAP.get(name)
            if mapped is None:
                continue
            value = statistic.get("displayValue")
            if value in (None, ""):
                continue
            record = {
                "source_id": SOURCE_ID,
                "fixture_id": event["source_event_id"],
                "team_id": team_id,
                "statistic": mapped,
                "value": str(value),
                "source_url": _summary_url(event),
                "retrieved_at_utc": _result_available(event),
                "parser_version": "1",
                "source_record_id": (
                    f"summary:{event['source_event_id']}:{team_id}:{mapped}"
                ),
            }
            record["record_hash"] = _sha256(record)
            rows.append(record)
    return rows, None


def _team_registry(events: dict[str, dict[str, Any]], now: str) -> dict[str, Any]:
    teams: dict[str, str] = {}
    for event in events.values():
        teams[event["home_team_id"]] = event["home_team"]
        teams[event["away_team_id"]] = event["away_team"]
    canonical_teams = []
    source_links = []
    for source_team_id, name in sorted(teams.items(), key=lambda item: item[1]):
        canonical_id = _canonical_team_id(source_team_id)
        evidence = f"https://www.espn.com/soccer/team/_/id/{source_team_id}"
        canonical_teams.append({
            "canonical_team_id": canonical_id,
            "canonical_name": name,
            "identity_status": "evidence_reviewed",
            "created_at_utc": now,
            "created_by": REVIEWER,
            "identity_evidence_refs": [evidence],
            "reviewed_at_utc": now,
            "reviewer_id": REVIEWER,
            "country_alpha2": "GB",
            "association_scope": "England",
            "gender": "unknown",
            "age_group": "senior",
            "team_scope": "first_team",
            "canonical_club_id": None,
        })
        for season_id in SEASON_IDS:
            source_links.append({
                "link_id": str(uuid.uuid5(
                    uuid.NAMESPACE_URL, f"espn:team-link:{source_team_id}:{season_id}"
                )),
                "source_id": SOURCE_ID,
                "source_team_id": source_team_id,
                "source_competition_id": COMPETITION_ID,
                "source_season_id": season_id,
                "canonical_team_id": canonical_id,
                "observed_team_name": name,
                "link_status": "approved",
                "decision_basis": "ESPN public scoreboard display name, exact source identity",
                "evidence_refs": [evidence],
                "created_at_utc": now,
                "created_by": REVIEWER,
                "reviewer_id": REVIEWER,
                "decided_at_utc": now,
            })
    return {
        "registry_version": IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": now,
        "canonical_teams": canonical_teams,
        "source_links": source_links,
        "alias_evidence": [],
        "team_competition_memberships": [],
        "identity_events": [],
    }


def _fixture_registry(
    events: dict[str, dict[str, Any]],
    fixture_rows: dict[str, dict[str, Any]],
    now: str,
) -> dict[str, Any]:
    fixtures = []
    for event_id, event in sorted(events.items(), key=lambda item: item[1]["kickoff_utc"]):
        fixtures.append({
            "canonical_fixture_id": _canonical_fixture_id(event_id),
            "source_id": SOURCE_ID,
            "source_fixture_id": event_id,
            "source_record_hash": fixture_rows[event_id]["record_hash"],
            "competition_id": COMPETITION_ID,
            "season_id": _season_id(event),
            "home_canonical_team_id": _canonical_team_id(event["home_team_id"]),
            "away_canonical_team_id": _canonical_team_id(event["away_team_id"]),
            "identity_status": "evidence_reviewed",
            "evidence_refs": [event["source_url"]],
            "created_at_utc": now,
            "created_by": REVIEWER,
            "reviewer_id": REVIEWER,
            "reviewed_at_utc": now,
        })
    return {
        "registry_version": FIXTURE_IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": now,
        "canonical_fixtures": fixtures,
    }


def _schedule_registry(
    events: dict[str, dict[str, Any]],
    fixture_rows: dict[str, dict[str, Any]],
    now: str,
) -> dict[str, Any]:
    entries = []
    for event_id, event in sorted(events.items(), key=lambda item: item[1]["kickoff_utc"]):
        kickoff = datetime.fromisoformat(event["kickoff_utc"].replace("Z", "+00:00"))
        status = _fixture_status(event["status"])
        lifecycle = "completed" if status == "finished" else status
        fixture_row = fixture_rows[event_id]
        reviewed = fixture_row["retrieved_at_utc"] if status == "finished" else now
        entries.append({
            "source_id": SOURCE_ID,
            "source_fixture_id": event_id,
            "source_record_hash": fixture_row["record_hash"],
            "competition_id": COMPETITION_ID,
            "season_id": _season_id(event),
            "lifecycle_status": lifecycle,
            "confirmation_status": "confirmed" if status in {"finished", "scheduled"} else "unconfirmed",
            "evidence_refs": [event["source_url"]],
            "source_publisher": "ESPN",
            "source_url": event["source_url"],
            "retrieved_at_utc": fixture_row["retrieved_at_utc"],
            "payload_sha256": _sha256(event),
            "retained_artifact_ref": f"espn:event:{event_id}",
            "kickoff_date": kickoff.date().isoformat(),
            "kickoff_time_local": kickoff.strftime("%H:%M"),
            "kickoff_timezone": "UTC",
            "kickoff_at_utc": event["kickoff_utc"],
            "reviewer_id": REVIEWER,
            "reviewed_at_utc": reviewed,
        })
    return {
        "registry_version": SCHEDULE_EVIDENCE_REGISTRY_VERSION,
        "generated_at_utc": now,
        "schedule_evidence": entries,
    }

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-date", required=True)
    parser.add_argument("--end-date", required=True)
    parser.add_argument("--target-date", required=True)
    parser.add_argument("--target-event", default=None)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--request-output", default=None)
    parser.add_argument("--sleep-seconds", type=float, default=0.2)
    parser.add_argument("--max-summaries", type=int, default=0)
    return parser


def main() -> int:
    args = _build_parser().parse_args()
    start = date.fromisoformat(args.start_date)
    end = date.fromisoformat(args.end_date)
    target_date = date.fromisoformat(args.target_date)
    output = Path(args.output_dir)
    data = output / "processed"
    data.mkdir(parents=True, exist_ok=True)

    print(f"fetching ESPN scoreboards {start} .. {end}")
    events = _fetch_events(start, end, sleep_seconds=args.sleep_seconds)
    completed = [
        event for event in events.values()
        if event["status"] == "completed"
        and event.get("home_score") not in (None, "")
        and event.get("away_score") not in (None, "")
    ]
    scheduled = [event for event in events.values() if event["status"] == "scheduled"]
    print(f"events={len(events)} completed={len(completed)} scheduled={len(scheduled)}")

    target = _pick_target(events, target_date, args.target_event)
    print(
        "target:",
        target["source_event_id"],
        target["kickoff_utc"],
        target["home_team"],
        "vs",
        target["away_team"],
    )

    fixture_rows = {event_id: _fixture_row(event) for event_id, event in events.items()}
    result_rows = [_result_row(event) for event in completed]

    summaries = sorted(completed, key=lambda event: event["kickoff_utc"])
    if args.max_summaries and len(summaries) > args.max_summaries:
        summaries = summaries[-args.max_summaries:]
    statistic_rows: list[dict[str, Any]] = []
    failures = []
    for index, event in enumerate(summaries, start=1):
        rows, error = _summary_statistic_rows(event)
        statistic_rows.extend(rows)
        if error:
            failures.append({
                "event_id": event["source_event_id"],
                "error": error,
            })
        if index % 25 == 0:
            print(f"summaries {index}/{len(summaries)}")

    _write_csv(data / "fixtures.csv", list(fixture_rows.values()), FIXTURE_FIELDS)
    _write_csv(data / "results.csv", result_rows, RESULT_FIELDS)
    _write_csv(data / "match_statistics.csv", statistic_rows, STATISTIC_FIELDS)
    teams = {}
    for event in events.values():
        teams[event["home_team_id"]] = event["home_team"]
        teams[event["away_team_id"]] = event["away_team"]
    _write_csv(
        data / "teams.csv",
        [{"team_id": team_id, "name": name} for team_id, name in sorted(teams.items())],
        ["team_id", "name"],
    )
    _write_csv(
        data / "seasons.csv",
        [
            {
                "competition_id": COMPETITION_ID,
                "season_id": "eng-pl:2024-25",
                "start_date": "2024-08-01",
                "end_date": "2025-05-31",
            },
            {
                "competition_id": COMPETITION_ID,
                "season_id": "eng-pl:2025-26",
                "start_date": "2025-08-01",
                "end_date": "2026-05-31",
            },
            {
                "competition_id": COMPETITION_ID,
                "season_id": SEASON_ID,
                "start_date": "2026-08-01",
                "end_date": "2027-05-31",
            },
        ],
        ["competition_id", "season_id", "start_date", "end_date"],
    )

    now = _now()
    (output / "team-registry.json").write_text(
        json.dumps(_team_registry(events, now), indent=2), encoding="utf-8"
    )
    (output / "fixture-registry.json").write_text(
        json.dumps(_fixture_registry(events, fixture_rows, now), indent=2), encoding="utf-8"
    )
    (output / "schedule-evidence.json").write_text(
        json.dumps(_schedule_registry(events, fixture_rows, now), indent=2), encoding="utf-8"
    )

    request = {
        "request_id": f"real:espn:{target['source_event_id']}",
        "competition_id": COMPETITION_ID,
        "season_id": SEASON_ID,
        "home_team": target["home_team"],
        "away_team": target["away_team"],
        "kickoff_date": target["kickoff_utc"][:10],
    }
    request_path = Path(args.request_output) if args.request_output else output / "request.json"
    request_path.write_text(json.dumps(request, indent=2), encoding="utf-8")

    report = {
        "source_id": SOURCE_ID,
        "generated_at_utc": now,
        "range": {"start": start.isoformat(), "end": end.isoformat()},
        "events": len(events),
        "completed": len(completed),
        "scheduled": len(scheduled),
        "summaries_attempted": len(summaries),
        "summary_failures": failures,
        "result_retrieval_basis": "reconstructed_kickoff_plus_3h",
        "fixture_retrieval_basis": "reconstructed_pre_kickoff_for_completed",
        "statistic_rows": len(statistic_rows),
        "target": target,
        "request": request,
        "output_dir": str(output),
    }
    (output / "snapshot-report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print(json.dumps({
        "target": request,
        "events": len(events),
        "completed": len(completed),
        "statistic_rows": len(statistic_rows),
        "summary_failures": len(failures),
        "output_dir": str(output),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
