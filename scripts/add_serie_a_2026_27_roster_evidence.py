#!/usr/bin/env python3
"""Attach season-specific official Serie A roster evidence offline."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from openfooty.serie_a_season_roster_verification import (  # noqa: E402
    add_serie_a_season_roster_evidence,
)

DATA = ROOT / "data/identity/openfootball_seed_2026-11-29"
SNAPSHOT = DATA / "identity_registry.v1.snapshot.json"
MEMBERSHIP_REPORT = DATA / "official_membership_decisions.v1.json"
CATALOG = ROOT / "data/identity/official_competition_source_catalog_2026-11-29.v1.json"
REPORT = DATA / "serie_a_2026_27_roster_verification.v1.json"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reviewed-at-utc", default="2026-11-30T05:16:25Z")
    parser.add_argument("--reviewer-id", default="assistant_technical_review_gpt6")
    parser.add_argument("--catalog-git-blob-sha1", required=True)
    args = parser.parse_args()
    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    membership_report = json.loads(MEMBERSHIP_REPORT.read_text(encoding="utf-8"))
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    updated, report = add_serie_a_season_roster_evidence(
        snapshot,
        membership_report,
        catalog,
        reviewed_at_utc=args.reviewed_at_utc,
        reviewer_id=args.reviewer_id,
        catalog_git_blob_sha1=args.catalog_git_blob_sha1,
    )
    SNAPSHOT.write_text(json.dumps(updated, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
