#!/usr/bin/env python3
"""Build a timestamped dynamic team-strength snapshot from a snapshot directory."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from openfooty.dynamic_team_strength import build_state_snapshot


def _kickoff_utc(fixture: dict) -> str | None:
    date = (fixture.get("kickoff_date") or "").strip()
    local = (fixture.get("kickoff_time_local") or "").strip()
    zone = (fixture.get("kickoff_timezone") or "").strip()
    if not date or not local or not zone:
        return None
    try:
        local_dt = datetime.fromisoformat(f"{date}T{local}")
        return local_dt.replace(tzinfo=ZoneInfo(zone)).astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    except (ValueError, KeyError):
        return None


def _observations(snapshot: Path, as_of_utc: str | None) -> list[dict]:
    fixtures = {
        row["fixture_id"]: row
        for row in csv.DictReader((snapshot / "processed" / "fixtures.csv").open(encoding="utf-8"))
    }
    observations = []
    for row in csv.DictReader((snapshot / "processed" / "results.csv").open(encoding="utf-8")):
        if (row.get("result_status") or "").lower() not in {"completed", "final", "ft"}:
            continue
        fixture = fixtures.get(row["fixture_id"])
        if not fixture:
            continue
        kickoff = _kickoff_utc(fixture)
        if not kickoff or (as_of_utc and kickoff > as_of_utc):
            continue
        try:
            home_goals = int(row["home_score"])
            away_goals = int(row["away_score"])
        except (KeyError, TypeError, ValueError):
            continue
        observations.append(
            {
                "match_id": row["fixture_id"],
                "home_team_id": fixture["home_team_id"],
                "away_team_id": fixture["away_team_id"],
                "home_goals": home_goals,
                "away_goals": away_goals,
                "kickoff_at_utc": kickoff,
                "weight": 1.0,
            }
        )
    return observations


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--as-of", default=None)
    parser.add_argument("--updated-at", default=None)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    observations = _observations(Path(args.snapshot), args.as_of)
    snapshot = build_state_snapshot(
        observations, as_of_utc=args.as_of, updated_at_utc=args.updated_at
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                "observations": len(observations),
                "teams": len(snapshot["teams"]),
                "updated_at_utc": snapshot["updated_at_utc"],
                "snapshot_sha256": snapshot["snapshot_sha256"],
                "output": str(output),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
