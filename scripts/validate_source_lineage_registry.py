"""Validate the Layer 9 public-source lineage registry offline."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from openfooty.source_lineage import validate_source_lineage_registry


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-packet", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--provider-artifact-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    packet = json.loads(args.evidence_packet.read_text(encoding="utf-8"))
    registry = json.loads(args.registry.read_text(encoding="utf-8"))
    summary = validate_source_lineage_registry(
        packet, registry, provider_artifact_dir=args.provider_artifact_dir
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
