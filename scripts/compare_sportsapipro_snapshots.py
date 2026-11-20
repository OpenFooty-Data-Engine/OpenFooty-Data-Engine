"""Compare current and previous SportsAPI Pro freshness artifacts offline."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from openfooty.schedule_freshness import compare_qualification_directories


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--current-dir", required=True)
    parser.add_argument("--previous-dir")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    report = compare_qualification_directories(
        args.current_dir,
        previous_dir=args.previous_dir,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "decision": report["decision"],
        "report": str(output),
        "provider_requests_attempted": 0,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
