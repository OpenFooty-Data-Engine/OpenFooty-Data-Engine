#!/usr/bin/env python3
"""Rewrite the capability matrix from source controls and observed canonical rows."""
from __future__ import annotations

import argparse
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from openfooty.source_capability_reconciliation import reconcile_files, write_matrix

ROOT = Path(__file__).resolve().parents[1]


def _head_commit() -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-controls", default=str(ROOT / "config" / "source_controls.json"))
    parser.add_argument("--capability-matrix", default=str(ROOT / "docs" / "source_capability_matrix.v2.json"))
    parser.add_argument("--data-dir", default=str(ROOT / "data" / "processed"))
    parser.add_argument("--generated-at-utc", default="")
    parser.add_argument("--baseline-commit", default="")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    generated_at = args.generated_at_utc or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    matrix_path = Path(args.capability_matrix)
    matrix = reconcile_files(
        source_controls_path=Path(args.source_controls),
        capability_matrix_path=matrix_path,
        data_dir=Path(args.data_dir),
        generated_at_utc=generated_at,
        baseline_commit=args.baseline_commit or _head_commit(),
    )
    if args.dry_run:
        print("Dry run; matrix not written.")
        return
    write_matrix(matrix, matrix_path)
    print(f"Wrote {matrix_path}")
    print(matrix["reconciliation"]["canonical_rows_by_dataset"])


if __name__ == "__main__":
    main()
