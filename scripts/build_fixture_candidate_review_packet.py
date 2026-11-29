"""Build the offline fixture candidate review packet from retained evidence."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from openfooty.fixture_candidate_review import build_fixture_candidate_review_packet


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures-csv", type=Path, required=True)
    parser.add_argument("--teams-csv", type=Path, required=True)
    parser.add_argument("--official-crosscheck-json", type=Path, required=True)
    parser.add_argument("--artifact-sha256", required=True)
    parser.add_argument("--generated-at-utc", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    report = json.loads(args.official_crosscheck_json.read_text(encoding="utf-8"))
    packet, summary = build_fixture_candidate_review_packet(
        read_csv(args.fixtures_csv),
        read_csv(args.teams_csv),
        report,
        openfootball_artifact_sha256=args.artifact_sha256,
        generated_at_utc=args.generated_at_utc,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(packet, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
