#!/usr/bin/env python3
"""Build the P12 review-only cross-source fixture candidate registry from retained artifacts."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from openfooty.cross_source_fixture_candidate_builder import (  # noqa: E402
    build_cross_source_candidate_registry,
    read_fixture_csv,
)


def _find_one(root: Path, filename: str) -> Path:
    matches = list(root.rglob(filename))
    if len(matches) != 1:
        raise SystemExit(f"Expected exactly one {filename} under {root}, found {len(matches)}")
    return matches[0]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--footy-dir", required=True)
    parser.add_argument("--openfootball-dir", required=True)
    parser.add_argument(
        "--team-candidates",
        default=str(ROOT / "data/identity/11footy_epl_2026-27_source_link_candidates.v1.json"),
    )
    parser.add_argument(
        "--identity-registry",
        default=str(ROOT / "data/identity/openfootball_seed_2026-11-29/identity_registry.v1.snapshot.json"),
    )
    parser.add_argument(
        "--registry-output",
        default=str(ROOT / "data/identity/cross_source_fixture_identity.v1.snapshot.json"),
    )
    parser.add_argument(
        "--report-output",
        default=str(ROOT / "reports/cross_source_fixture_identity_candidate_build/latest.json"),
    )
    args = parser.parse_args()

    footy_path = _find_one(Path(args.footy_dir), "matches.json")
    fixtures_path = _find_one(Path(args.openfootball_dir), "fixtures.csv")
    footy_payload = json.loads(footy_path.read_text(encoding="utf-8"))
    candidates = json.loads(Path(args.team_candidates).read_text(encoding="utf-8"))
    identity = json.loads(Path(args.identity_registry).read_text(encoding="utf-8"))

    registry, report = build_cross_source_candidate_registry(
        footy_payload=footy_payload,
        openfootball_rows=read_fixture_csv(fixtures_path),
        team_candidates=candidates["candidates"],
        openfootball_team_links=identity["source_links"],
    )
    registry_path = Path(args.registry_output)
    report_path = Path(args.report_output)
    registry_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    registry_path.write_text(
        json.dumps(registry, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
