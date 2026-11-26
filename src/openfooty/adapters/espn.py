"""ESPN public scoreboard adapter for bounded Layer 4 fixture collection.

Only competitions that pass independent full-round schedule reconciliation are configured.
Provider-native event IDs, time-valid flags and raw status fields are preserved.
This collector writes a separate quarantine report and never updates canonical
fixtures or prediction inputs.
"""
from __future__ import annotations

import argparse
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from ..source_control import require_source_operation, source_permission_snapshot

SOURCE_ID = "espn"
API_ROOT = "https://site.api.espn.com/apis/site/v2/sports/soccer"
PARSER_VERSION = "2"
MAX_REQUESTS_PER_RUN = 50
TIMEOUT_SECONDS = 25
USER_AGENT = "OpenFooty-Data-Engine/0.1 (+https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine)"
# These seven competitions passed bounded official-schedule reconciliation.
# The 2026-11-25 expansion adds Bundesliga and UEFA Champions League. Seven
# days require 49 requests, remaining within the 50-request hard cap.
QUALIFIED_LEAGUES = {
    "eng.1": "Premier League",
    "fra.1": "Ligue 1",
    "por.1": "Primeira Liga",
    "esp.2": "Spanish Segunda División",
    "ita.2": "Italian Serie B",
    "ger.1": "Bundesliga",
    "uefa.champions": "UEFA Champions League",
}


def _utc_timestamp(value: str) -> str:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("ESPN event date must include an explicit timezone")
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _status(event: dict) -> dict:
    competition = (event.get("competitions") or [{}])[0]
    status = competition.get("status") or event.get("status") or {}
    status_type = status.get("type") or {}
    raw_name = str(status_type.get("name") or "UNKNOWN").upper()
    state = str(status_type.get("state") or "unknown").lower()
    mapping = {
        "STATUS_SCHEDULED": "scheduled",
        "STATUS_IN_PROGRESS": "live",
        "STATUS_HALFTIME": "live",
        "STATUS_FULL_TIME": "completed",
        "STATUS_FINAL": "completed",
        "STATUS_POSTPONED": "postponed",
        "STATUS_CANCELED": "cancelled",
        "STATUS_CANCELLED": "cancelled",
        "STATUS_SUSPENDED": "suspended",
        "STATUS_DELAYED": "delayed",
    }
    mapped_status = mapping.get(raw_name)
    if mapped_status is not None:
        normalized_status = mapped_status
        classification_basis = "status_type"
    elif state == "in" and status_type.get("completed") is not True:
        # ESPN uses additional phase-specific values such as STATUS_SECOND_HALF.
        # Preserve the raw type, but use its explicit in-progress state as a
        # conservative fallback rather than misclassifying an active match.
        normalized_status = "live"
        classification_basis = "provider_state"
    else:
        normalized_status = "unknown"
        classification_basis = "unmapped_status_type"
    return {
        "status": normalized_status,
        "status_type": raw_name,
        "status_state": state,
        "status_completed": status_type.get("completed"),
        "status_detail": status_type.get("detail"),
        "status_description": status_type.get("description"),
        "status_classification_basis": classification_basis,
    }


def normalize_event(event: dict, *, league_slug: str, retrieved_at_utc: str) -> dict:
    if league_slug not in QUALIFIED_LEAGUES:
        raise ValueError(f"Unqualified ESPN league slug: {league_slug}")
    event_id = event.get("id")
    kickoff = event.get("date")
    competition = (event.get("competitions") or [{}])[0]
    competitors = competition.get("competitors") or []
    home = next((item for item in competitors if item.get("homeAway") == "home"), None)
    away = next((item for item in competitors if item.get("homeAway") == "away"), None)
    if not event_id or not kickoff or not home or not away:
        raise ValueError("ESPN event is missing its ID, UTC kickoff, or ordered team identities")
    home_team = home.get("team") or {}
    away_team = away.get("team") or {}
    if not home_team.get("id") or not home_team.get("displayName"):
        raise ValueError("ESPN home-team identity is incomplete")
    if not away_team.get("id") or not away_team.get("displayName"):
        raise ValueError("ESPN away-team identity is incomplete")
    return {
        "source_id": SOURCE_ID,
        "source_event_id": str(event_id),
        "competition_slug": league_slug,
        "competition_name": QUALIFIED_LEAGUES[league_slug],
        "season": (event.get("season") or {}).get("year"),
        "home_team_id": str(home_team["id"]),
        "home_team": home_team["displayName"],
        "home_score": home.get("score"),
        "away_team_id": str(away_team["id"]),
        "away_team": away_team["displayName"],
        "away_score": away.get("score"),
        "kickoff_utc": _utc_timestamp(str(kickoff)),
        "venue": (competition.get("venue") or {}).get("fullName"),
        "time_valid": competition.get("timeValid"),
        **_status(event),
        "source_url": f"{API_ROOT}/{league_slug}/scoreboard?dates={kickoff[:10].replace('-', '')}",
        "retrieved_at_utc": retrieved_at_utc,
        "parser_version": PARSER_VERSION,
    }


def fetch_scoreboard(league_slug: str, match_date: date, *, opener=urlopen) -> dict:
    require_source_operation(SOURCE_ID, "quarantine_collection")
    if league_slug not in QUALIFIED_LEAGUES:
        raise ValueError(f"Unqualified ESPN league slug: {league_slug}")
    url = f"{API_ROOT}/{league_slug}/scoreboard?dates={match_date:%Y%m%d}"
    request = Request(url, headers={"Accept": "application/json", "User-Agent": USER_AGENT})
    try:
        with opener(request, timeout=TIMEOUT_SECONDS) as response:
            status_code = getattr(response, "status", None)
            if status_code is None:
                status_code = response.getcode()
            if status_code != 200:
                raise RuntimeError(f"ESPN returned HTTP {status_code} for {url}")
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError:
        raise
    if not isinstance(payload, dict) or not isinstance(payload.get("events", []), list):
        raise ValueError(f"ESPN returned an invalid scoreboard payload for {url}")
    return {"url": url, "payload": payload}



def _snapshot_competition_slugs(snapshot: dict) -> list[str] | None:
    slugs = snapshot.get("competition_slugs")
    if not isinstance(slugs, list):
        competitions = snapshot.get("competitions")
        if not isinstance(competitions, list):
            return None
        slugs = [
            item.get("slug") if isinstance(item, dict) else None
            for item in competitions
        ]
    if not slugs or any(
        not isinstance(slug, str) or not slug.strip() for slug in slugs
    ):
        return None
    normalized = [slug.strip() for slug in slugs]
    if len(normalized) != len(set(normalized)):
        return None
    return sorted(normalized)


def compare_snapshots(
    previous_report: dict,
    current_fixtures: list[dict],
    *,
    current_competition_slugs: list[str] | None = None,
    current_season: str = "2026/27",
    current_window_days: int = 7,
) -> dict:
    previous_fixtures = previous_report.get("fixtures")
    if not isinstance(previous_fixtures, list):
        raise ValueError("Previous ESPN snapshot must contain a fixtures list")

    previous = {str(item["source_event_id"]): item for item in previous_fixtures}
    current = {str(item["source_event_id"]): item for item in current_fixtures}
    previous_scope = _snapshot_competition_slugs(previous_report)
    current_scope = sorted(
        {
            str(slug).strip()
            for slug in (current_competition_slugs or QUALIFIED_LEAGUES.keys())
            if str(slug).strip()
        }
    )
    previous_window = previous_report.get("window")
    previous_window_days = (
        previous_window.get("days") if isinstance(previous_window, dict) else None
    )

    baseline_reason = None
    if previous_scope is None:
        baseline_reason = "previous_competition_scope_unknown"
    elif previous_scope != current_scope:
        baseline_reason = "competition_scope_changed"
    elif previous_report.get("season") != current_season:
        baseline_reason = "season_scope_changed"
    elif previous_window_days != current_window_days:
        baseline_reason = "window_scope_changed"

    if baseline_reason is not None:
        return {
            "baseline": False,
            "baseline_established": True,
            "comparison_performed": False,
            "baseline_reason": baseline_reason,
            "previous_competition_slugs": previous_scope or [],
            "current_competition_slugs": current_scope,
            "previous_season": previous_report.get("season"),
            "current_season": current_season,
            "previous_window_days": previous_window_days,
            "current_window_days": current_window_days,
            "previous_fixture_count": len(previous),
            "current_fixture_count": len(current),
            "added_event_ids": [],
            "missing_event_ids_not_cancellation": [],
            "kickoff_changed": [],
            "status_changed": [],
            "time_valid_changed": [],
            "identity_changed": [],
            "counts": None,
            "automatic_corrections": 0,
            "missing_means_cancelled": False,
            "interpretation": (
                "The prior snapshot is not comparable to the current competition, "
                "season or window scope. This run establishes the current baseline; "
                "no added or missing fixture conclusions are drawn."
            ),
        }

    previous_ids = set(previous)
    current_ids = set(current)
    added = sorted(current_ids - previous_ids)
    missing = sorted(previous_ids - current_ids)
    kickoff_changed = []
    status_changed = []
    time_valid_changed = []
    identity_changed = []
    for event_id in sorted(previous_ids & current_ids):
        before = previous[event_id]
        after = current[event_id]
        if before.get("kickoff_utc") != after.get("kickoff_utc"):
            kickoff_changed.append({
                "source_event_id": event_id,
                "previous_kickoff_utc": before.get("kickoff_utc"),
                "current_kickoff_utc": after.get("kickoff_utc"),
            })
        if before.get("time_valid") != after.get("time_valid"):
            time_valid_changed.append({
                "source_event_id": event_id,
                "previous_time_valid": before.get("time_valid"),
                "current_time_valid": after.get("time_valid"),
            })
        if before.get("status_type") != after.get("status_type"):
            status_changed.append({
                "source_event_id": event_id,
                "previous_status_type": before.get("status_type"),
                "current_status_type": after.get("status_type"),
                "previous_status": before.get("status"),
                "current_status": after.get("status"),
            })
        if (
            before.get("home_team_id") != after.get("home_team_id")
            or before.get("away_team_id") != after.get("away_team_id")
        ):
            identity_changed.append({
                "source_event_id": event_id,
                "previous_home_team_id": before.get("home_team_id"),
                "current_home_team_id": after.get("home_team_id"),
                "previous_away_team_id": before.get("away_team_id"),
                "current_away_team_id": after.get("away_team_id"),
            })
    return {
        "baseline": True,
        "baseline_established": False,
        "comparison_performed": True,
        "baseline_reason": "compatible_snapshot_scope",
        "previous_competition_slugs": previous_scope,
        "current_competition_slugs": current_scope,
        "previous_season": previous_report.get("season"),
        "current_season": current_season,
        "previous_window_days": previous_window_days,
        "current_window_days": current_window_days,
        "previous_fixture_count": len(previous),
        "current_fixture_count": len(current),
        "added_event_ids": added,
        "missing_event_ids_not_cancellation": missing,
        "kickoff_changed": kickoff_changed,
        "status_changed": status_changed,
        "time_valid_changed": time_valid_changed,
        "identity_changed": identity_changed,
        "counts": {
            "added": len(added),
            "missing_from_current_window": len(missing),
            "kickoff_changed": len(kickoff_changed),
            "status_changed": len(status_changed),
            "time_valid_changed": len(time_valid_changed),
            "identity_changed": len(identity_changed),
        },
        "automatic_corrections": 0,
        "missing_means_cancelled": False,
    }


def collect_window(
    output_dir: str | Path,
    *,
    start_date: date,
    days: int = 7,
    fetcher=fetch_scoreboard,
    retrieved_at: datetime | None = None,
    previous_file: str | Path | None = None,
    control_path: str | Path | None = None,
) -> dict:
    require_source_operation(SOURCE_ID, "quarantine_collection", path=control_path)
    if days < 1 or days > 14:
        raise ValueError("days must be between 1 and 14")
    request_budget = days * len(QUALIFIED_LEAGUES)
    if request_budget > MAX_REQUESTS_PER_RUN:
        raise ValueError(
            f"Requested window requires {request_budget} ESPN calls; "
            f"maximum is {MAX_REQUESTS_PER_RUN} per run."
        )
    retrieved_at = retrieved_at or datetime.now(timezone.utc)
    if retrieved_at.tzinfo is None or retrieved_at.utcoffset() is None:
        raise ValueError("retrieved_at must be timezone-aware")
    retrieved_at_utc = retrieved_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    fixtures = []
    requests = []
    for offset in range(days):
        match_date = start_date + timedelta(days=offset)
        for league_slug in QUALIFIED_LEAGUES:
            response = fetcher(league_slug, match_date)
            requests.append(response["url"])
            payload = response["payload"]
            for event in payload.get("events") or []:
                fixture = normalize_event(
                    event, league_slug=league_slug, retrieved_at_utc=retrieved_at_utc
                )
                if fixture["season"] is not None and int(fixture["season"]) != 2026:
                    raise ValueError("ESPN event season does not match the configured 2026/27 season")
                fixtures.append(fixture)
    ids = [item["source_event_id"] for item in fixtures]
    duplicate_ids = sorted({item for item in ids if ids.count(item) > 1})
    natural_keys = [
        (
            item["competition_slug"],
            item["season"],
            item["home_team_id"],
            item["away_team_id"],
            item["kickoff_utc"],
        )
        for item in fixtures
    ]
    duplicate_natural_keys = sorted(
        {key for key in natural_keys if natural_keys.count(key) > 1}
    )
    if duplicate_ids or duplicate_natural_keys:
        raise ValueError(
            f"ESPN duplicate fixtures detected: ids={duplicate_ids}, natural_keys={duplicate_natural_keys}"
        )
    report = {
        "report_id": "espn_layer4_fixture_quarantine",
        "generated_at_utc": retrieved_at_utc,
        "source_id": SOURCE_ID,
        "season": "2026/27",
        "window": {"start_date": start_date.isoformat(), "days": days},
        "competition_count": len(QUALIFIED_LEAGUES),
        "competition_slugs": list(QUALIFIED_LEAGUES.keys()),
        "request_count": len(requests),
        "fixture_count": len(fixtures),
        "unique_source_event_ids": len(set(ids)),
        "status_counts": {
            status: sum(item["status"] == status for item in fixtures)
            for status in sorted({item["status"] for item in fixtures})
        },
        "competitions": [
            {
                "slug": slug,
                "name": name,
                "fixture_count": sum(item["competition_slug"] == slug for item in fixtures),
            }
            for slug, name in QUALIFIED_LEAGUES.items()
        ],
        "requests": requests,
        "fixtures": fixtures,
        "storage_boundary": "quarantine_only",
        "source_permissions": source_permission_snapshot(SOURCE_ID, path=control_path),
        "canonical_ingestion": False,
        "prediction_use": False,
        "training_use": False,
    }
    if previous_file and Path(previous_file).is_file():
        previous_report = json.loads(Path(previous_file).read_text(encoding="utf-8"))
        report["snapshot_diff"] = compare_snapshots(
            previous_report,
            fixtures,
            current_competition_slugs=list(QUALIFIED_LEAGUES.keys()),
            current_season="2026/27",
            current_window_days=days,
        )
    else:
        report["snapshot_diff"] = {
            "baseline": False,
            "baseline_established": True,
            "comparison_performed": False,
            "baseline_reason": "no_previous_snapshot",
            "previous_competition_slugs": [],
            "current_competition_slugs": list(QUALIFIED_LEAGUES.keys()),
            "current_season": "2026/27",
            "current_window_days": days,
            "current_fixture_count": len(fixtures),
            "added_event_ids": [],
            "missing_event_ids_not_cancellation": [],
            "kickoff_changed": [],
            "status_changed": [],
            "time_valid_changed": [],
            "identity_changed": [],
            "counts": None,
            "reason": "No previous compatible ESPN quarantine snapshot was available; this run establishes the baseline.",
            "automatic_corrections": 0,
            "missing_means_cancelled": False,
        }
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    path = output / "espn_fixtures.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {
        "source_id": SOURCE_ID,
        "decision": "QUARANTINE_COLLECTION_CAPTURED",
        "request_count": len(requests),
        "fixture_count": len(fixtures),
        "unique_source_event_ids": len(set(ids)),
        "status_counts": report["status_counts"],
        "output": str(path),
        "canonical_ingestion": False,
        "prediction_use": False,
        "training_use": False,
        "snapshot_diff_counts": report["snapshot_diff"].get("counts") or {},
        "snapshot_baseline": report["snapshot_diff"].get("baseline", False),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--start-date", type=date.fromisoformat, default=date.today())
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--previous-file", type=Path)
    args = parser.parse_args()
    print(json.dumps(collect_window(
        args.output_dir,
        start_date=args.start_date,
        days=args.days,
        previous_file=args.previous_file,
    ), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
