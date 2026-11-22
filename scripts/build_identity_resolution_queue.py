"""Build the private identity register and unresolved identity queue offline."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from openfooty.identity_resolution import build_identity_resolution_outputs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--records", type=Path, required=True)
    parser.add_argument(
        "--probe-state",
        type=Path,
        help="Optional private SportsAPI Pro probe_state.json; consumed offline only.",
    )
    parser.add_argument(
        "--external-season-evidence",
        type=Path,
        help=(
            "Optional manually reviewed official competition-season evidence JSON; "
            "consumed offline only."
        ),
    )
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    records = json.loads(args.records.read_text(encoding="utf-8"))
    probe_state = (
        json.loads(args.probe_state.read_text(encoding="utf-8"))
        if args.probe_state
        else None
    )
    external_season_evidence = (
        json.loads(args.external_season_evidence.read_text(encoding="utf-8"))
        if args.external_season_evidence
        else None
    )
    register, queue, summary = build_identity_resolution_outputs(
        manifest,
        records,
        probe_state=probe_state,
        external_season_evidence=external_season_evidence,
    )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "identity_resolution_register.json").write_text(
        json.dumps(register, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (args.output_dir / "unresolved_identity_queue.json").write_text(
        json.dumps(queue, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (args.output_dir / "identity_resolution_summary.json").write_text(
        json.dumps(summary, sort_keys=True, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
