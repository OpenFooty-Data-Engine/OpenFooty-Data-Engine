"""ESPN public scoreboard adapter for bounded Layer 4 fixture collection.

Only the independently checked Premier League, Ligue 1 and Primeira Liga feeds
are configured. Provider-native event IDs and raw status fields are preserved.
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

from ..source_control import require_source_operation

SOURCE_ID = "espn"
API_ROOT = "https://site.api.espn.com/apis/site/v2/sports/soccer"
PARSER_VERSION = "1"
TIMEOUT_SECONDS = 25
USER_AGENT = "OpenFooty-Data-Engine/0.1 (+https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine)"
# These three competitions passed bounded, independent official-schedule checks.
QUALIFIED_LEAGUES = {
    "eng.1": "Premier League",
    "fra.1": "Ligue 1",
    "por.1": "Primeira Liga",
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
    return {
        "status": mapping.get(raw_name, "unknown"),
        "status_type": raw_name,
        "status_state": state,
        "status_completed": status_type.get("completed"),
        "status_detail": status_type.get("detail"),
        "status_description": status_type.get("description"),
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
        "away_team_id": str(away_team["id"]),
        "away_team": away_team["displayName"],
        "kickoff_utc": _utc_timestamp(str(kickoff)),
        "venue": (competition.get("venue") or {}).get("fullName"),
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


def collect_window(
    output_dir: str | Path,
    *,
    start_date: date,
    days: int = 7,
    fetcher=fetch_scoreboard,
    retrieved_at: datetime | None = None,
) -> dict:
    require_source_operation(SOURCE_ID, "quarantine_collection")
    if days < 1 or days > 14:
        raise ValueError("days must be between 1 and 14")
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
        "canonical_ingestion": False,
        "prediction_use": False,
        "training_use": False,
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
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--start-date", type=date.fromisoformat, default=date.today())
    parser.add_argument("--days", type=int, default=7)
    args = parser.parse_args()
    print(json.dumps(collect_window(args.output_dir, start_date=args.start_date, days=args.days), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
