#!/usr/bin/env python3
"""Write a read-only consistency report for source permission and canonical rows."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from openfooty.data_pipeline_consistency import build_report, render_markdown

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-controls", default=str(ROOT / "config" / "source_controls.json"))
    parser.add_argument("--capability-matrix", default=str(ROOT / "docs" / "source_capability_matrix.v2.json"))
    parser.add_argument("--data-dir", default=str(ROOT / "data" / "processed"))
    parser.add_argument("--output-dir", default=str(ROOT / "diagnostics"))
    parser.add_argument("--generated-at-utc", default="")
    args = parser.parse_args()

    generated_at = args.generated_at_utc or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    report = build_report(
        source_controls_path=Path(args.source_controls),
        capability_matrix_path=Path(args.capability_matrix),
        data_dir=Path(args.data_dir),
        generated_at_utc=generated_at,
    )
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = f"data_pipeline_consistency_{generated_at[:10]}"
    json_path = output_dir / f"{stem}.json"
    md_path = output_dir / f"{stem}.md"
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown(report), encoding="utf-8")
    print(json.dumps(report["summary"], sort_keys=True))
    print(f"Wrote {json_path}")
    print(f"Wrote {md_path}")


if __name__ == "__main__":
    main()
