#!/usr/bin/env python3
"""Collect confirmed ESPN starting XIs for one fixture before kickoff."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from openfooty.espn_team_sheets import (  # noqa: E402
    TeamSheetError,
    extract_starting_xis,
    write_availability_csv,
)

SUMMARY_URL = "https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/summary?event={fixture_id}"


def _utc(text: str) -> datetime:
    parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Timestamp must be timezone-aware.")
    return parsed.astimezone(UTC)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture-id", required=True, help="ESPN fixture ID")
    parser.add_argument("--fixture-registry", required=True)
    parser.add_argument("--team-registry", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--kickoff-at", required=True)
    parser.add_argument("--now", default=None, help="Evidence time; defaults to the current UTC time.")
    parser.add_argument("--max-hours-before-kickoff", type=float, default=3.0)
    parser.add_argument("--summary", default=None, help="Optional saved ESPN summary JSON.")
    args = parser.parse_args()

    now = _utc(args.now) if args.now else datetime.now(UTC)
    kickoff = _utc(args.kickoff_at)
    if now >= kickoff:
        raise SystemExit("Team sheets must be collected before kickoff.")
    if kickoff - now > timedelta(hours=args.max_hours_before_kickoff):
        raise SystemExit("Team sheets are not due yet; wait until closer to kickoff.")

    fixture_registry = json.loads(Path(args.fixture_registry).read_text(encoding="utf-8"))
    canonical_fixture_id = next(
        (
            str(row["canonical_fixture_id"])
            for row in fixture_registry.get("canonical_fixtures") or []
            if str(row.get("source_fixture_id")) == str(args.fixture_id)
        ),
        None,
    )
    if not canonical_fixture_id:
        raise SystemExit(f"ESPN fixture {args.fixture_id} has no canonical fixture ID.")

    source_url = SUMMARY_URL.format(fixture_id=args.fixture_id)
    if args.summary:
        summary = json.loads(Path(args.summary).read_text(encoding="utf-8"))
    else:
        response = requests.get(source_url, timeout=30)
        response.raise_for_status()
        summary = response.json()

    team_registry = json.loads(Path(args.team_registry).read_text(encoding="utf-8"))
    try:
        rows = extract_starting_xis(
            summary,
            team_registry,
            fixture_id=canonical_fixture_id,
            retrieved_at_utc=now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            source_url=source_url,
        )
    except TeamSheetError as error:
        raise SystemExit(str(error)) from error
    write_availability_csv(rows, args.output)
    print(json.dumps({
        "fixture_id": canonical_fixture_id,
        "source_fixture_id": args.fixture_id,
        "rows": len(rows),
        "teams": sorted({row["team_id"] for row in rows}),
        "goalkeepers": sum(row["goalkeeper"] == "true" for row in rows),
        "retrieved_at_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "output": str(Path(args.output).resolve()),
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
