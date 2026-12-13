"""Export an offline fixture candidate packet to a human-review CSV."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from openfooty.fixture_review_export import build_fixture_review_csv

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    packet = json.loads(args.packet.read_text(encoding="utf-8"))
    csv_text, summary = build_fixture_review_csv(packet)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(csv_text, encoding="utf-8", newline="")
    print(json.dumps(summary, sort_keys=True))

if __name__ == "__main__":
    main()
