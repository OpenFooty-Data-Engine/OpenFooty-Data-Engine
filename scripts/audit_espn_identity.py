"""Build the read-only FR-00 ESPN identity audit register."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from openfooty.espn_identity_audit import build_espn_identity_register, render_markdown


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--registry", required=True, type=Path)
    parser.add_argument("--fixtures", required=True, type=Path)
    parser.add_argument("--forward-report", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = build_espn_identity_register(
        archive_dir=args.archive,
        registry_path=args.registry,
        fixtures_path=args.fixtures,
        forward_report_path=args.forward_report,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    args.output.with_suffix(".md").write_text(render_markdown(report), encoding="utf-8")
    print(json.dumps({
        "status": "BLOCKED_OWNER_APPROVAL" if report["proposed_mapping_count"] else "NO_MAPPINGS",
        "report": str(args.output),
        "proposed_mapping_count": report["proposed_mapping_count"],
        "already_approved_count": report["already_approved_count"],
        "ambiguous_count": report["ambiguous_count"],
        "unmapped_count": report["unmapped_count"],
        "duplicate_count": report["duplicate_count"],
        "promotable_observation_count": report["promotable_observation_count"],
        "content_sha256": report["content_sha256"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
