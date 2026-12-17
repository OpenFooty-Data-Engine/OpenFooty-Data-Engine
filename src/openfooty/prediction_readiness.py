"""Fail-closed prediction-readiness gate for canonical fixtures.

A fixture is not prediction-ready merely because a fixture row exists. The gate
requires identity, schedule completeness, provenance, freshness, pre-kickoff
chronology and the minimum historical features the prediction system needs.
It never fetches data and never promotes anything.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .csv_store import CsvStore
from .prediction_data_adapter import _kickoff_utc

REPORT_VERSION = "prediction-readiness-v2"
CURRENT_SEASON_ALIASES = {"2026-27", "2026/27", "2026", "2627"}
DEFAULT_FRESHNESS_HOURS = 24
DEFAULT_MIN_HISTORICAL_MATCHES = 10
SHA256 = re.compile(r"^[0-9a-f]{64}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LOCAL_TIME = re.compile(r"^\d{2}:\d{2}(:\d{2})?$")
TERMINAL_STATUSES = {"postponed", "cancelled", "abandoned"}

REQUIRED_FIXTURE_FIELDS = (
    "fixture_id",
    "competition_id",
    "season_id",
    "home_team_id",
    "away_team_id",
    "kickoff_date",
    "kickoff_time_local",
    "kickoff_timezone",
    "status",
)
REQUIRED_PROVENANCE_FIELDS = (
    "source_id",
    "source_url",
    "retrieved_at_utc",
    "parser_version",
    "record_hash",
)


def _clean(value: object) -> str:
    return str(value or "").strip()


def _is_current(value: object, aliases: set[str]) -> bool:
    text = _clean(value)
    return text in aliases or any(
        text.endswith(separator + alias)
        for alias in aliases
        for separator in (":", "/", "_")
    )


def _parse_utc(value: object) -> datetime | None:
    text = _clean(value)
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _valid_local_time(value: object) -> bool:
    text = _clean(value)
    if not LOCAL_TIME.fullmatch(text):
        return False
    parts = [int(part) for part in text.split(":")]
    return 0 <= parts[0] <= 23 and 0 <= parts[1] <= 59 and (len(parts) == 2 or 0 <= parts[2] <= 59)


def _normalize_status(value: object) -> str:
    text = _clean(value).casefold()
    mapping = {
        "scheduled": "scheduled",
        "not started": "scheduled",
        "ns": "scheduled",
        "timed": "scheduled",
        "live": "live",
        "in play": "live",
        "finished": "completed",
        "completed": "completed",
        "played": "completed",
        "ft": "completed",
        "postponed": "postponed",
        "cancelled": "cancelled",
        "canceled": "cancelled",
        "abandoned": "abandoned",
    }
    return mapping.get(text, "unknown")


def assess_fixture_readiness(
    fixture: Mapping[str, str],
    *,
    results_by_fixture: Mapping[str, Mapping[str, str]],
    team_ids: set[str],
    performance_by_team: Mapping[str, list[Mapping[str, str]]],
    historical_matches_by_team: Mapping[str, list[Mapping[str, str]]] | None = None,
    now_utc: str | datetime | None = None,
    freshness_hours: int = DEFAULT_FRESHNESS_HOURS,
    min_historical_matches: int = DEFAULT_MIN_HISTORICAL_MATCHES,
) -> dict[str, Any]:
    """Return a deterministic readiness decision with explicit blockers."""
    now = _parse_utc(now_utc) if not isinstance(now_utc, datetime) else now_utc
    if now is None:
        now = datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    now = now.astimezone(timezone.utc)

    fixture_id = _clean(fixture.get("fixture_id"))
    blockers: list[str] = []
    evidence: dict[str, Any] = {
        "fixture_id": fixture_id,
        "competition_id": _clean(fixture.get("competition_id")),
        "season_id": _clean(fixture.get("season_id")),
        "status": _normalize_status(fixture.get("status")),
    }

    for field_name in REQUIRED_FIXTURE_FIELDS:
        if not _clean(fixture.get(field_name)):
            blockers.append(f"IDENTITY_OR_SCHEDULE_FIELD_MISSING:{field_name}")
    home_id = _clean(fixture.get("home_team_id"))
    away_id = _clean(fixture.get("away_team_id"))
    if home_id and away_id and home_id == away_id:
        blockers.append("SAME_HOME_AND_AWAY_TEAM")
    if home_id and home_id not in team_ids:
        blockers.append("HOME_TEAM_NOT_IN_CANONICAL_TEAMS")
    if away_id and away_id not in team_ids:
        blockers.append("AWAY_TEAM_NOT_IN_CANONICAL_TEAMS")

    for field_name in REQUIRED_PROVENANCE_FIELDS:
        if not _clean(fixture.get(field_name)):
            blockers.append(f"PROVENANCE_FIELD_MISSING:{field_name}")
    source_url = _clean(fixture.get("source_url"))
    if source_url and not source_url.startswith("https://"):
        blockers.append("SOURCE_URL_NOT_HTTPS")
    if not SHA256.fullmatch(_clean(fixture.get("record_hash")).lower()):
        blockers.append("RECORD_HASH_NOT_SHA256")
    kickoff_date = _clean(fixture.get("kickoff_date"))
    if kickoff_date and not DATE.fullmatch(kickoff_date):
        blockers.append("KICKOFF_DATE_NOT_ISO_DATE")
    elif kickoff_date and kickoff_date < now.date().isoformat():
        blockers.append("KICKOFF_DATE_IN_PAST")
    local_time = _clean(fixture.get("kickoff_time_local"))
    if local_time and not _valid_local_time(local_time):
        blockers.append("KICKOFF_LOCAL_TIME_NOT_HH_MM")
    timezone_name = _clean(fixture.get("kickoff_timezone"))
    if timezone_name:
        try:
            ZoneInfo(timezone_name)
        except (ZoneInfoNotFoundError, ValueError):
            blockers.append("KICKOFF_TIMEZONE_NOT_IANA")
    retrieved = _parse_utc(fixture.get("retrieved_at_utc"))
    if retrieved is None:
        blockers.append("RETRIEVED_AT_NOT_TIMEZONE_AWARE")
    elif retrieved > now:
        blockers.append("RETRIEVED_AT_IN_FUTURE")
    elif (now - retrieved).total_seconds() > freshness_hours * 3600:
        blockers.append("CANONICAL_ROW_STALE")

    kickoff_text, kickoff_reason = _kickoff_utc(dict(fixture))
    evidence["kickoff_utc"] = kickoff_text
    if kickoff_reason:
        blockers.append(f"KICKOFF_UNRESOLVED:{kickoff_reason}")
    else:
        kickoff = _parse_utc(kickoff_text)
        if kickoff is not None and kickoff <= now:
            blockers.append("KICKOFF_NOT_IN_FUTURE")
        if kickoff is not None and retrieved is not None and retrieved >= kickoff:
            blockers.append("ROW_RETRIEVED_AFTER_KICKOFF")

    status = _normalize_status(fixture.get("status"))
    if status == "unknown":
        blockers.append("UNKNOWN_FIXTURE_STATUS")
    if status in TERMINAL_STATUSES:
        blockers.append(f"FIXTURE_STATUS_{status.upper()}")
    if status == "completed":
        blockers.append("FIXTURE_ALREADY_COMPLETED")

    result = results_by_fixture.get(fixture_id, {})
    if status == "completed":
        for field_name in ("home_score", "away_score", "result_status"):
            if not _clean(result.get(field_name)):
                blockers.append(f"RESULT_FIELD_MISSING:{field_name}")
    elif any(
        _clean(result.get(field_name))
        for field_name in ("home_score", "away_score", "result_status")
    ):
        blockers.append("RESULT_PRESENT_BEFORE_COMPLETION")

    kickoff_instant = _parse_utc(evidence.get("kickoff_utc"))
    evidence["historical_match_contract"] = {
        "required": min_historical_matches,
        "weights": {"most_recent_five": 0.6, "previous_five": 0.4},
    }
    for team_id, side in ((home_id, "HOME"), (away_id, "AWAY")):
        rows = performance_by_team.get(team_id, [])
        if not rows:
            blockers.append(f"{side}_TEAM_PERFORMANCE_ROW_MISSING")
        played = 0
        for row in rows:
            try:
                played = max(played, int(_clean(row.get("matches_played")) or 0))
            except ValueError:
                continue
        actual_history = 0
        if historical_matches_by_team is not None:
            for row in historical_matches_by_team.get(team_id, []):
                row_kickoff = _parse_utc(row.get("kickoff_utc"))
                if kickoff_instant is not None and row_kickoff is not None:
                    if row_kickoff >= kickoff_instant:
                        continue
                if _clean(row.get("result_status")) or (
                    _clean(row.get("home_score")) and _clean(row.get("away_score"))
                ):
                    actual_history += 1
            played = actual_history
        evidence[f"{side.lower()}_historical_matches"] = played
        if played < min_historical_matches:
            blockers.append(f"{side}_TEAM_HISTORY_BELOW_MINIMUM")

    deduped = list(dict.fromkeys(blockers))
    capability_blockers = _capability_blockers(deduped)
    schedule_confirmed = not (
        capability_blockers["identity_schedule"]
        or capability_blockers["provenance"]
    )
    outcome_ready = (
        schedule_confirmed
        and not capability_blockers["history"]
        and not capability_blockers["outcome_chronology"]
    )
    exact_time_ready = outcome_ready and not capability_blockers["exact_time"]
    if exact_time_ready:
        readiness_level = "EXACT_TIME_READY"
    elif outcome_ready:
        readiness_level = "OUTCOME_PREDICTION_READY"
    elif schedule_confirmed:
        readiness_level = "SCHEDULE_CONFIRMED"
    else:
        readiness_level = "BLOCKED"
    return {
        "fixture_id": fixture_id,
        "competition_id": _clean(fixture.get("competition_id")),
        "season_id": _clean(fixture.get("season_id")),
        "status": "READY" if exact_time_ready else "BLOCKED",
        "readiness_level": readiness_level,
        "prediction_ready": exact_time_ready,
        "schedule_confirmed": schedule_confirmed,
        "outcome_prediction_ready": outcome_ready,
        "exact_time_ready": exact_time_ready,
        "blockers": deduped,
        "capability_blockers": capability_blockers,
        "evidence": evidence,
    }


def _capability_blockers(blockers: list[str]) -> dict[str, list[str]]:
    exact_only = {
        "KICKOFF_UNRESOLVED:kickoff_time_local_missing",
        "KICKOFF_UNRESOLVED:kickoff_timezone_missing",
        "KICKOFF_LOCAL_TIME_NOT_HH_MM",
        "KICKOFF_TIMEZONE_NOT_IANA",
    }
    chronology = {
        "KICKOFF_DATE_IN_PAST",
        "KICKOFF_NOT_IN_FUTURE",
        "ROW_RETRIEVED_AFTER_KICKOFF",
    }
    result: dict[str, list[str]] = {
        "identity_schedule": [],
        "provenance": [],
        "history": [],
        "outcome_chronology": [],
        "exact_time": [],
    }
    for blocker in blockers:
        if blocker in exact_only:
            result["exact_time"].append(blocker)
        elif blocker in chronology:
            result["outcome_chronology"].append(blocker)
        elif blocker.startswith("PROVENANCE_FIELD_MISSING:"):
            result["provenance"].append(blocker)
        elif blocker in {
            "SOURCE_URL_NOT_HTTPS",
            "RECORD_HASH_NOT_SHA256",
            "RETRIEVED_AT_NOT_TIMEZONE_AWARE",
            "RETRIEVED_AT_IN_FUTURE",
            "CANONICAL_ROW_STALE",
        }:
            result["provenance"].append(blocker)
        elif blocker.endswith("_TEAM_HISTORY_BELOW_MINIMUM") or blocker.endswith(
            "_TEAM_PERFORMANCE_ROW_MISSING"
        ):
            result["history"].append(blocker)
        elif blocker.startswith("IDENTITY_OR_SCHEDULE_FIELD_MISSING:"):
            field_name = blocker.rsplit(":", 1)[-1]
            if field_name in {"kickoff_time_local", "kickoff_timezone"}:
                result["exact_time"].append(blocker)
            else:
                result["identity_schedule"].append(blocker)
        else:
            result["identity_schedule"].append(blocker)
    return result


def build_prediction_readiness_report(
    store: CsvStore,
    *,
    current_season: str = "2026-27",
    generated_at_utc: str | None = None,
    freshness_hours: int = DEFAULT_FRESHNESS_HOURS,
    min_historical_matches: int = DEFAULT_MIN_HISTORICAL_MATCHES,
) -> dict[str, Any]:
    now = _parse_utc(generated_at_utc) or datetime.now(timezone.utc)
    aliases = set(CURRENT_SEASON_ALIASES) | {current_season}
    seasons = store.read("seasons")
    season_ids = {
        _clean(row.get("season_id"))
        for row in seasons
        if _clean(row.get("season_id"))
        and (
            _is_current(row.get("season_name"), aliases)
            or _is_current(row.get("season_id"), aliases)
        )
    }
    fixtures = [
        row for row in store.read("fixtures")
        if _clean(row.get("season_id")) in season_ids
        or _is_current(row.get("season_id"), aliases)
    ]
    fixture_ids = {_clean(row.get("fixture_id")) for row in fixtures}
    results_by_fixture = {
        _clean(row.get("fixture_id")): row
        for row in store.read("results")
        if _clean(row.get("fixture_id")) in fixture_ids
    }
    team_ids = {
        _clean(row.get("team_id")) for row in store.read("teams") if _clean(row.get("team_id"))
    }
    performance_by_team: dict[str, list[Mapping[str, str]]] = defaultdict(list)
    for row in store.read("team_performance"):
        team_id = _clean(row.get("team_id"))
        if team_id:
            performance_by_team[team_id].append(row)
    historical_matches_by_team: dict[str, list[Mapping[str, str]]] = defaultdict(list)
    fixture_by_id = {_clean(row.get("fixture_id")): row for row in store.read("fixtures")}
    for result in store.read("results"):
        fixture = fixture_by_id.get(_clean(result.get("fixture_id")))
        if fixture is None:
            continue
        match = {**fixture, **result}
        for team_id in (
            _clean(fixture.get("home_team_id")),
            _clean(fixture.get("away_team_id")),
        ):
            if team_id:
                historical_matches_by_team[team_id].append(match)

    assessments = [
        assess_fixture_readiness(
            fixture,
            results_by_fixture=results_by_fixture,
            team_ids=team_ids,
            performance_by_team=performance_by_team,
            historical_matches_by_team=historical_matches_by_team,
            now_utc=now,
            freshness_hours=freshness_hours,
            min_historical_matches=min_historical_matches,
        )
        for fixture in fixtures
    ]
    blocker_counts = Counter(
        blocker for assessment in assessments for blocker in assessment["blockers"]
    )
    by_competition: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "fixtures": 0, "ready": 0, "blocked": 0,
            "schedule_confirmed": 0, "outcome_prediction_ready": 0,
            "exact_time_ready": 0, "blockers": Counter(),
        }
    )
    for assessment in assessments:
        group = by_competition[assessment["competition_id"] or "unknown"]
        group["fixtures"] += 1
        group["ready"] += int(assessment["prediction_ready"])
        group["blocked"] += int(not assessment["prediction_ready"])
        group["schedule_confirmed"] += int(assessment["schedule_confirmed"])
        group["outcome_prediction_ready"] += int(assessment["outcome_prediction_ready"])
        group["exact_time_ready"] += int(assessment["exact_time_ready"])
        group["blockers"].update(assessment["blockers"])
    competition_rows = [
        {
            "competition_id": competition_id,
            "fixtures": values["fixtures"],
            "ready": values["ready"],
            "blocked": values["blocked"],
            "schedule_confirmed": values["schedule_confirmed"],
            "outcome_prediction_ready": values["outcome_prediction_ready"],
            "exact_time_ready": values["exact_time_ready"],
            "blockers": dict(sorted(values["blockers"].items())),
        }
        for competition_id, values in sorted(by_competition.items())
    ]
    ready = sum(assessment["prediction_ready"] for assessment in assessments)
    schedule_confirmed = sum(assessment["schedule_confirmed"] for assessment in assessments)
    outcome_ready = sum(assessment["outcome_prediction_ready"] for assessment in assessments)
    exact_time_ready = sum(assessment["exact_time_ready"] for assessment in assessments)
    generated = now.isoformat(timespec="seconds").replace("+00:00", "Z")
    payload = {
        "report_version": REPORT_VERSION,
        "generated_at_utc": generated,
        "current_season": current_season,
        "freshness_hours": freshness_hours,
        "freshness_policy": "ADP-01 schedule evidence maximum age",
        "min_historical_matches": min_historical_matches,
        "historical_window_weights": {"most_recent_five": 0.6, "previous_five": 0.4},
        "summary": {
            "fixtures_assessed": len(assessments),
            "schedule_confirmed": schedule_confirmed,
            "outcome_prediction_ready": outcome_ready,
            "exact_time_ready": exact_time_ready,
            "prediction_ready": ready,
            "blocked": len(assessments) - ready,
            "blocker_counts": dict(sorted(blocker_counts.items())),
            "note": (
                "READY means the fixture passed this local gate only. It is not "
                "an official verification, a model-selection decision or a "
                "guarantee of predictive quality."
            ),
        },
        "competitions": competition_rows,
        "fixtures": assessments,
    }
    payload["report_sha256"] = _sha256({
        "report_version": REPORT_VERSION,
        "current_season": current_season,
        "summary": payload["summary"],
        "competitions": competition_rows,
    })
    return payload


def _sha256(payload: Any) -> str:
    import hashlib

    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def write_readiness_report(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    digest = _clean(report.get("report_sha256"))
    if len(digest) != 64:
        raise ValueError("Prediction-readiness report is missing its SHA-256 digest")
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"prediction_readiness_{digest[:16]}.json"
    payload = json.dumps(dict(report), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists():
        if path.read_text(encoding="utf-8") != payload:
            raise FileExistsError(f"Refusing to overwrite a different readiness report: {path}")
        return path
    path.write_text(payload, encoding="utf-8")
    return path


def render_readiness_markdown(report: Mapping[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Prediction readiness",
        "",
        f"- Season: `{report['current_season']}`",
        f"- Fixtures assessed: {summary['fixtures_assessed']}",
        f"- Schedule confirmed: {summary['schedule_confirmed']}",
        f"- Outcome-prediction ready: {summary['outcome_prediction_ready']}",
        f"- Exact-time ready: {summary['exact_time_ready']}",
        f"- Prediction ready (exact time): {summary['prediction_ready']}",
        f"- Blocked: {summary['blocked']}",
        "",
        "| Competition | Fixtures | Schedule | Outcome | Exact time | Blocked |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in report["competitions"]:
        lines.append(
            f"| {row['competition_id']} | {row['fixtures']} | {row['schedule_confirmed']} | "
            f"{row['outcome_prediction_ready']} | {row['exact_time_ready']} | {row['blocked']} |"
        )
    lines.extend(["", "## Most common blockers", "", "| Blocker | Count |", "|---|---:|"])
    for blocker, count in sorted(
        summary["blocker_counts"].items(), key=lambda item: (-item[1], item[0])
    )[:40]:
        lines.append(f"| {blocker} | {count} |")
    lines.extend(["", "READY is a local gate result, not an official verification.", ""])
    return "\n".join(lines)


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default="data/processed")
    parser.add_argument("--output", default="data/processed")
    parser.add_argument("--season", default="2026-27")
    parser.add_argument("--freshness-hours", type=int, default=DEFAULT_FRESHNESS_HOURS)
    parser.add_argument(
        "--min-historical-matches", type=int, default=DEFAULT_MIN_HISTORICAL_MATCHES
    )
    args = parser.parse_args()
    report = build_prediction_readiness_report(
        CsvStore(args.data_dir),
        current_season=args.season,
        freshness_hours=args.freshness_hours,
        min_historical_matches=args.min_historical_matches,
    )
    path = write_readiness_report(report, args.output)
    path.with_suffix(".md").write_text(
        render_readiness_markdown(report), encoding="utf-8"
    )
    print(json.dumps({
        "status": "REPORT_WRITTEN",
        "report": str(path),
        "summary": report["summary"],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
