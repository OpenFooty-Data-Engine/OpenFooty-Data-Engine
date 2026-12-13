"""Validate a completed fixture human-review CSV without applying decisions."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from openfooty.fixture_review_decisions import validate_fixture_review_decisions


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--worksheet", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    packet = json.loads(args.packet.read_text(encoding="utf-8"))
    worksheet = args.worksheet.read_text(encoding="utf-8")
    report, summary = validate_fixture_review_decisions(packet, worksheet)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
