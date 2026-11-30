#!/usr/bin/env python3
"""Apply the retained official 2026/27 roster membership review offline."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from openfooty.official_roster_membership_review import (  # noqa: E402
    review_official_competition_memberships,
)
SNAPSHOT = ROOT / "data/identity/openfootball_seed_2026-11-29/identity_registry.v1.snapshot.json"
CATALOG = ROOT / "data/identity/official_competition_source_catalog_2026-11-29.v1.json"
REPORT = ROOT / "data/identity/openfootball_seed_2026-11-29/official_membership_decisions.v1.json"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reviewed-at-utc", default="2026-11-30T05:02:59Z")
    parser.add_argument("--reviewer-id", default="assistant_technical_review_gpt6")
    parser.add_argument("--catalog-git-blob-sha1", required=True)
    parser.add_argument("--source-artifact-id", default="15293800014")
    parser.add_argument(
        "--source-artifact-sha256",
        default="06074761efd9c22bd2f5d5779460e55372bdc41d21966b2983daa51d3a9938f0",
    )
    args = parser.parse_args()

    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    updated, report = review_official_competition_memberships(
        snapshot,
        catalog,
        reviewed_at_utc=args.reviewed_at_utc,
        reviewer_id=args.reviewer_id,
        catalog_path=str(CATALOG.relative_to(ROOT)),
        catalog_git_blob_sha1=args.catalog_git_blob_sha1,
        source_artifact_id=args.source_artifact_id,
        source_artifact_sha256=args.source_artifact_sha256,
    )
    SNAPSHOT.write_text(json.dumps(updated, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
