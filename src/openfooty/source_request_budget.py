"""Small persisted budget for limiting source collection runs per ISO week."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def reserve_weekly_budget(
    state_file: str | Path,
    *,
    source_id: str,
    iso_week: str,
    max_runs_per_week: int = 2,
    now: datetime | None = None,
) -> dict:
    if max_runs_per_week < 1:
        raise ValueError("max_runs_per_week must be at least one")
    path = Path(state_file)
    state = {}
    if path.exists():
        state = json.loads(path.read_text(encoding="utf-8"))
    if state.get("source_id") not in {None, source_id}:
        raise ValueError("weekly budget state belongs to a different source")
    if state.get("iso_week") != iso_week:
        runs_reserved = 0
    else:
        runs_reserved = int(state.get("runs_reserved", 0))
    if runs_reserved >= max_runs_per_week:
        return {
            "source_id": source_id,
            "iso_week": iso_week,
            "allowed": False,
            "runs_reserved": runs_reserved,
            "max_runs_per_week": max_runs_per_week,
            "decision": "WEEKLY_SOURCE_BUDGET_EXHAUSTED",
        }
    runs_reserved += 1
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    result = {
        "source_id": source_id,
        "iso_week": iso_week,
        "allowed": True,
        "runs_reserved": runs_reserved,
        "max_runs_per_week": max_runs_per_week,
        "reserved_at_utc": now.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "decision": "WEEKLY_SOURCE_BUDGET_RESERVED",
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-id", required=True)
    parser.add_argument("--iso-week", required=True)
    parser.add_argument("--max-runs-per-week", type=int, default=2)
    parser.add_argument("--state-file", required=True)
    parser.add_argument("--github-output")
    args = parser.parse_args()
    result = reserve_weekly_budget(
        args.state_file,
        source_id=args.source_id,
        iso_week=args.iso_week,
        max_runs_per_week=args.max_runs_per_week,
    )
    if args.github_output:
        with Path(args.github_output).open("a", encoding="utf-8") as output:
            output.write(f"allowed={str(result['allowed']).lower()}\n")
            output.write(f"runs_reserved={result['runs_reserved']}\n")
            output.write(f"decision={result['decision']}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
