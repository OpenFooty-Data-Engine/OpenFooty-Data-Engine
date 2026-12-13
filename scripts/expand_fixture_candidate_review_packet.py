"""Expand an offline candidate packet with all retained source fixture rows."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from openfooty.fixture_review_expansion import expand_fixture_candidate_packet


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--fixtures-csv", type=Path, required=True)
    parser.add_argument("--teams-csv", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    packet = json.loads(args.packet.read_text(encoding="utf-8"))
    expanded, summary = expand_fixture_candidate_packet(
        packet, read_csv(args.fixtures_csv), read_csv(args.teams_csv)
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(expanded, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
