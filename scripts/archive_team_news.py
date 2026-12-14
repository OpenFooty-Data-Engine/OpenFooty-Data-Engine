#!/usr/bin/env python3
"""Archive immutable daily team-news snapshots (fixtures + injuries/suspensions).

Starts before any other model work because what was known before a kickoff
cannot be reconstructed later. The run aborts on any provider error rather than
writing a partial file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from openfooty.adapters.api_football import APIFootballClient, APIFootballError

SCHEMA_VERSION = "team-news-archive-v1"
DEFAULT_WINDOW_DAYS = 7
DEFAULT_MAX_REQUESTS = 6


def load_leagues(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    leagues = payload.get("leagues")
    if not isinstance(leagues, list) or not leagues:
        raise ValueError("leagues config must contain a non-empty 'leagues' list")
    rows = []
    for index, row in enumerate(leagues):
        if not isinstance(row, dict):
            raise ValueError(f"league {index} is not an object")
        league_id = row.get("provider_league_id")
        season = row.get("season")
        if isinstance(league_id, bool) or not isinstance(league_id, int) or league_id <= 0:
            raise ValueError(f"league {index} provider_league_id must be a positive integer")
        if isinstance(season, bool) or not isinstance(season, int) or season < 2000:
            raise ValueError(f"league {index} season must be a four-digit year")
        rows.append({
            "provider_league_id": league_id,
            "season": season,
            "name": str(row.get("name") or league_id),
        })
    return rows


def _sha256(payload: Any) -> str:
    body = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def build_archive(
    client: Any,
    leagues: list[dict[str, Any]],
    *,
    retrieved_at_utc: str,
    window_from: str,
    window_to: str,
) -> dict[str, Any]:
    fixtures: list[dict[str, Any]] = []
    injuries: list[dict[str, Any]] = []
    summaries = []
    for league in leagues:
        league_fixtures = client.fixtures_for_league(
            league["provider_league_id"], league["season"], window_from, window_to
        )
        league_injuries = client.injuries_for_league(
            league["provider_league_id"], league["season"]
        )
        fixtures.extend(league_fixtures)
        injuries.extend(league_injuries)
        summaries.append({
            **league,
            "fixture_count": len(league_fixtures),
            "injury_count": len(league_injuries),
        })
    archive = {
        "schema_version": SCHEMA_VERSION,
        "source_id": "api-football",
        "retrieved_at_utc": retrieved_at_utc,
        "window": {"from": window_from, "to": window_to},
        "leagues": summaries,
        "fixtures": fixtures,
        "injuries": injuries,
    }
    archive["sha256"] = _sha256(archive)
    return archive


def write_archive(archive: dict[str, Any], output_dir: Path, archive_date: str) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / f"{archive_date}.json"
    if target.exists():
        raise FileExistsError(f"{target} already exists; archive snapshots are immutable")
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.write_text(
        json.dumps(archive, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    temporary.replace(target)
    return target


def run_archive(
    *,
    client: Any,
    leagues: list[dict[str, Any]],
    output_dir: str | Path,
    archive_date: str,
    window_days: int = DEFAULT_WINDOW_DAYS,
    max_requests: int = DEFAULT_MAX_REQUESTS,
    retrieved_at_utc: str | None = None,
) -> Path:
    requests_needed = len(leagues) * 2
    if requests_needed > max_requests:
        raise ValueError(
            f"{len(leagues)} leagues need {requests_needed} requests; cap is {max_requests}"
        )
    client.status()
    client.ensure_free_tier_budget(requests_needed)
    window_from = date.fromisoformat(archive_date)
    window_to = window_from + timedelta(days=window_days)
    archive = build_archive(
        client,
        leagues,
        retrieved_at_utc=(
            retrieved_at_utc
            or datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        ),
        window_from=window_from.isoformat(),
        window_to=window_to.isoformat(),
    )
    return write_archive(archive, Path(output_dir), archive_date)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="artifacts/team-news")
    parser.add_argument("--leagues-config", default="config/team_news_leagues.json")
    parser.add_argument("--archive-date", default=None)
    parser.add_argument("--window-days", type=int, default=DEFAULT_WINDOW_DAYS)
    parser.add_argument("--max-requests", type=int, default=DEFAULT_MAX_REQUESTS)
    args = parser.parse_args()

    archive_date = args.archive_date or datetime.now(timezone.utc).date().isoformat()
    try:
        leagues = load_leagues(Path(args.leagues_config))
        with APIFootballClient(max_requests_per_run=args.max_requests) as client:
            target = run_archive(
                client=client,
                leagues=leagues,
                output_dir=args.output_dir,
                archive_date=archive_date,
                window_days=args.window_days,
                max_requests=args.max_requests,
            )
    except (APIFootballError, ValueError, OSError) as error:
        print(
            f"team-news archive aborted without writing: {type(error).__name__}: {error}",
            file=sys.stderr,
        )
        return 1
    print(json.dumps({
        "archive": str(target),
        "leagues": len(leagues),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
