"""Build a private Layer 9 cross-source review queue without network access."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from openfooty.identity_crosscheck import build_crosscheck_report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--records", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    records = json.loads(args.records.read_text(encoding="utf-8"))
    report = build_crosscheck_report(manifest, records)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "source_family_pair_count": report["source_family_pair_count"],
        "verified_independent_pair_count": report["verified_independent_pair_count"],
        "candidate_pairs_requiring_lineage_review": report[
            "candidate_pairs_requiring_lineage_review"
        ],
        "automatic_identity_promotions": 0,
        "provider_requests_attempted": 0,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
