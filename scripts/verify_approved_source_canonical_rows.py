#!/usr/bin/env python3
"""Fail when an approved source has no canonical rows after a successful run."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from openfooty.canonical_source_gate import evaluate_gate, find_ingestion_reports
from openfooty.data_pipeline_consistency import canonical_counts

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-controls", default=str(ROOT / "config" / "source_controls.json"))
    parser.add_argument("--data-dir", default=str(ROOT / "data" / "processed"))
    parser.add_argument("--required-sources", default="")
    parser.add_argument("--output", default="")
    args = parser.parse_args()

    controls = json.loads(Path(args.source_controls).read_text(encoding="utf-8")).get("sources", {})
    data_dir = Path(args.data_dir)
    required = tuple(
        source.strip() for source in args.required_sources.split(",") if source.strip()
    )
    report = evaluate_gate(
        controls=controls,
        counts=canonical_counts(data_dir),
        reports=find_ingestion_reports(data_dir),
        required_sources=required,
    )
    payload = json.dumps(report, indent=2, sort_keys=True)
    print(payload)
    if args.output:
        Path(args.output).write_text(payload + "\n", encoding="utf-8")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
