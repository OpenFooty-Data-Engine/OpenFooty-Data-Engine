#!/usr/bin/env python3
"""Bounded audit of the public Fantasy Premier League availability snapshot.

Only aggregate team-level diagnostics are written. Player names, free-text news,
prices, fantasy scores, birth dates and unrelated fields are never emitted.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ENDPOINT = "https://fantasy.premierleague.com/api/bootstrap-static/"
PARSER_VERSION = "fpl-availability-audit-v1"
VALID_STATUSES = frozenset({"a", "d", "i", "s", "u", "n"})
VALID_CHANCES = frozenset({0, 25, 50, 75, 100})


def parse_utc(value: object, field: str) -> datetime:
    raw = str(value or "").strip()
    if not raw:
        raise ValueError(f"Missing timestamp field: {field}")
    parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"Timezone-naive timestamp in {field}: {raw}")
    return parsed.astimezone(timezone.utc)


def optional_chance(value: object, field: str, errors: list[str]) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        errors.append(f"{field}: boolean is not a valid chance")
        return None
    try:
        chance = int(value)
    except (TypeError, ValueError):
        errors.append(f"{field}: invalid chance value {value!r}")
        return None
    if chance not in VALID_CHANCES:
        errors.append(f"{field}: unexpected chance value {chance}")
        return None
    return chance


def build_report(payload: dict[str, Any], raw_bytes: bytes,
                 retrieved_at: datetime) -> dict[str, Any]:
    errors: list[str] = []
    teams = payload.get("teams")
    players = payload.get("elements")
    events = payload.get("events")
    if not isinstance(teams, list) or not isinstance(players, list):
        raise ValueError("Response must contain teams[] and elements[] arrays")
    if not isinstance(events, list) or not events:
        raise ValueError("Response must contain a non-empty events[] array")

    team_by_id: dict[int, str] = {}
    for team in teams:
        if not isinstance(team, dict) or not isinstance(team.get("id"), int):
            errors.append("A team row is missing an integer id")
            continue
        team_id = team["id"]
        if team_id in team_by_id:
            errors.append(f"Duplicate team id: {team_id}")
        team_by_id[team_id] = str(team.get("name") or f"team-{team_id}")

    summaries: dict[int, dict[str, Any]] = {
        team_id: {
            "team_id": team_id,
            "team_name": team_name,
            "player_records": 0,
            "status_counts": {},
            "position_status_counts": {},
            "position_chance_next_round_counts": {},
            "missing_position_count": 0,
            "chance_this_round_counts": {},
            "chance_next_round_counts": {},
            "news_timestamp_count": 0,
            "latest_news_added_utc": None,
        }
        for team_id, team_name in sorted(team_by_id.items())
    }
    seen_player_ids: set[int] = set()
    unknown_status_counts: dict[str, int] = {}
    missing_news_timestamp = 0
    future_news_timestamp = 0

    for index, player in enumerate(players):
        if not isinstance(player, dict):
            errors.append(f"Player row {index} is not an object")
            continue
        player_id = player.get("id")
        team_id = player.get("team")
        if not isinstance(player_id, int):
            errors.append(f"Player row {index} has no integer id")
            continue
        if player_id in seen_player_ids:
            errors.append(f"Duplicate player id: {player_id}")
        seen_player_ids.add(player_id)
        if not isinstance(team_id, int) or team_id not in summaries:
            errors.append(f"Player id {player_id} has unmapped team id {team_id!r}")
            continue

        summary = summaries[team_id]
        summary["player_records"] += 1
        position = player.get("element_type")
        if isinstance(position, bool) or not isinstance(position, int) or position not in {1, 2, 3, 4}:
            summary["missing_position_count"] += 1
            errors.append(f"Player id {player_id}: missing or invalid element_type")
            position_key = "<missing>"
        else:
            position_key = str(position)
        status = str(player.get("status") or "").strip().lower()
        if status not in VALID_STATUSES:
            key = status or "<missing>"
            unknown_status_counts[key] = unknown_status_counts.get(key, 0) + 1
        status_key = status or "<missing>"
        summary["status_counts"][status_key] = (
            summary["status_counts"].get(status_key, 0) + 1
        )
        summary["position_status_counts"].setdefault(position_key, {})
        summary["position_status_counts"][position_key][status_key] = (
            summary["position_status_counts"][position_key].get(status_key, 0) + 1
        )

        chance_next_for_position = optional_chance(
            player.get("chance_of_playing_next_round"),
            "chance_of_playing_next_round",
            errors,
        )
        chance_key = "null" if chance_next_for_position is None else str(chance_next_for_position)
        summary["position_chance_next_round_counts"].setdefault(position_key, {})
        summary["position_chance_next_round_counts"][position_key][chance_key] = (
            summary["position_chance_next_round_counts"][position_key].get(chance_key, 0) + 1
        )

        for field, output_key in (
            ("chance_of_playing_this_round", "chance_this_round_counts"),
            ("chance_of_playing_next_round", "chance_next_round_counts"),
        ):
            chance = (
                chance_next_for_position
                if field == "chance_of_playing_next_round"
                else optional_chance(player.get(field), field, errors)
            )
            bucket = "null" if chance is None else str(chance)
            summary[output_key][bucket] = summary[output_key].get(bucket, 0) + 1

        news_added = player.get("news_added")
        if not news_added:
            missing_news_timestamp += 1
            continue
        try:
            news_time = parse_utc(news_added, "news_added")
        except ValueError as exc:
            errors.append(f"Player id {player_id}: {exc}")
            continue
        if news_time > retrieved_at:
            future_news_timestamp += 1
        summary["news_timestamp_count"] += 1
        current_latest = summary["latest_news_added_utc"]
        if current_latest is None or news_time > parse_utc(current_latest, "latest_news_added_utc"):
            summary["latest_news_added_utc"] = news_time.isoformat().replace("+00:00", "Z")

    event_rows = []
    for event in events:
        if not isinstance(event, dict):
            continue
        event_rows.append({
            "id": event.get("id"),
            "name": event.get("name"),
            "deadline_time": event.get("deadline_time"),
            "finished": event.get("finished"),
            "is_current": event.get("is_current"),
            "is_next": event.get("is_next"),
        })

    total_statuses: dict[str, int] = {}
    for summary in summaries.values():
        for status, count in summary["status_counts"].items():
            total_statuses[status] = total_statuses.get(status, 0) + count

    return {
        "schema_version": "fpl-availability-audit-v1",
        "parser_version": PARSER_VERSION,
        "source": "official-fantasy-premier-league-public-api",
        "endpoint": ENDPOINT,
        "retrieved_at_utc": retrieved_at.isoformat().replace("+00:00", "Z"),
        "payload_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "team_count": len(team_by_id),
        "event_count": len(event_rows),
        "player_record_count": len(players),
        "unique_player_id_count": len(seen_player_ids),
        "unknown_status_counts": unknown_status_counts,
        "missing_news_timestamp_count": missing_news_timestamp,
        "future_news_timestamp_count": future_news_timestamp,
        "status_counts": total_statuses,
        "events": event_rows,
        "teams": list(summaries.values()),
        "errors": errors,
        "overall_pass": (
            len(team_by_id) == 20
            and len(event_rows) > 0
            and len(players) > 0
            and len(seen_player_ids) == len(players)
            and not errors
            and not unknown_status_counts
            and future_news_timestamp == 0
        ),
        "data_boundary": (
            "Aggregate team-level diagnostics only. No player names, free-text news, "
            "birth dates, prices, fantasy points, ownership or raw player records are emitted."
        ),
    }


def fetch_payload() -> tuple[dict[str, Any], bytes, datetime]:
    request = urllib.request.Request(
        ENDPOINT,
        headers={
            "User-Agent": "OpenFooty-Availability-Qualification/1.0",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        raw = response.read()
    retrieved_at = datetime.now(timezone.utc)
    payload = json.loads(raw)
    if not isinstance(payload, dict):
        raise ValueError("FPL endpoint response is not a JSON object")
    return payload, raw, retrieved_at


def write_reports(report: dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    date_stamp = (
        report["retrieved_at_utc"]
        .replace("-", "")
        .replace(":", "")
        .replace("T", "_")
        .replace("Z", "")
        .replace(".", "")
    )
    json_path = output_dir / f"fpl_availability_audit_{date_stamp}.json"
    md_path = output_dir / f"fpl_availability_audit_{date_stamp}.md"
    if json_path.exists() or md_path.exists():
        raise FileExistsError(f"Refusing to overwrite FPL availability audit report: {date_stamp}")
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    lines = [
        "# FPL public availability feed audit",
        "",
        f"- Retrieved UTC: {report['retrieved_at_utc']}",
        f"- Endpoint: {report['endpoint']}",
        f"- Payload SHA-256: {report['payload_sha256']}",
        f"- Teams: {report['team_count']}",
        f"- Events: {report.get('event_count', 0)}",
        f"- Player records: {report['player_record_count']}",
        f"- Unique player IDs: {report['unique_player_id_count']}",
        f"- Overall schema pass: {report['overall_pass']}",
        "",
        "## Status distribution",
        "",
    ]
    lines.extend(f"- {key}: {value}" for key, value in sorted(report["status_counts"].items()))
    lines.extend(["", "## Team-level counts", ""])
    for team in report["teams"]:
        lines.append(
            f"- {team['team_name']} (team {team['team_id']}): "
            f"{team['player_records']} player rows; statuses {team['status_counts']}; "
            f"position/status {team['position_status_counts']}; "
            f"latest news timestamp {team['latest_news_added_utc']}"
        )
    lines.extend([
        "",
        "## Timestamp diagnostics",
        "",
        f"- Rows without news_added: {report['missing_news_timestamp_count']}",
        f"- Future-dated news_added values: {report['future_news_timestamp_count']}",
        "",
        "## Data boundary",
        "",
        report["data_boundary"],
        "",
        "This is a current snapshot, not a historical archive. No historical availability "
        "backfill or prediction-ready feature is claimed.",
        "",
    ])
    if report["errors"]:
        lines.extend(["## Validation errors", ""])
        lines.extend(f"- {error}" for error in report["errors"])
    md_path.write_text("\n".join(lines), encoding="utf-8")


def run(output_dir: Path) -> dict[str, Any]:
    try:
        payload, raw, retrieved_at = fetch_payload()
        report = build_report(payload, raw, retrieved_at)
    except Exception as exc:
        now = datetime.now(timezone.utc)
        report = {
            "schema_version": "fpl-availability-audit-v1",
            "parser_version": PARSER_VERSION,
            "source": "official-fantasy-premier-league-public-api",
            "endpoint": ENDPOINT,
            "retrieved_at_utc": now.isoformat().replace("+00:00", "Z"),
            "payload_sha256": None,
            "team_count": 0,
            "event_count": 0,
            "player_record_count": 0,
            "unique_player_id_count": 0,
            "status_counts": {},
            "unknown_status_counts": {},
            "missing_news_timestamp_count": 0,
            "future_news_timestamp_count": 0,
            "teams": [],
            "errors": [f"{type(exc).__name__}: {exc}"],
            "overall_pass": False,
            "data_boundary": "Aggregate diagnostics only; no player-level data is emitted.",
        }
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
