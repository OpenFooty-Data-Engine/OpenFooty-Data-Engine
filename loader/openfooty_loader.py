#!/usr/bin/env python3
"""Universal, evidence-bound bulk loader for OpenFooty Neon.

Input is a normalized JSON batch. Any HTTPS source can be represented; source
attribution is derived from its hostname. Canonical writes are performed only
by openfooty.promote_ingestion_batch(), never by this script.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

from openfooty.neon_ingestion import IngestionError, NeonIngestionService

EXPECTED_BRANCH = "br-polished-block-biwg82yd"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Path to a normalized JSON ingestion batch")
    parser.add_argument("--promote", action="store_true", help="Invoke the database promotion function")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", dest="dry_run", action="store_true", help="Run all SQL and promotion, then roll back (default)")
    mode.add_argument("--commit", dest="dry_run", action="store_false", help="Commit the batch")
    parser.set_defaults(dry_run=True)
    parser.add_argument("--out", default="loader/out", help="Directory for reports")
    return parser.parse_args()


def write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    args = parse_args()
    if os.getenv("CONFIRM_BRANCH") != EXPECTED_BRANCH:
        raise SystemExit(
            "Refusing to run: set CONFIRM_BRANCH=br-polished-block-biwg82yd "
            "only when NEON_DATABASE_URL targets the rebuild-schema-dev branch."
        )
    database_url = os.getenv("NEON_DATABASE_URL") or os.getenv("OPENFOOTY_CANONICAL_DATABASE_URL")
    if not database_url:
        raise SystemExit("NEON_DATABASE_URL is required; credentials are never stored in code.")
    parsed = urlparse(database_url)
    print(f"Target database host: {parsed.hostname or 'unknown'}")
    print(f"Required Neon branch confirmation: {EXPECTED_BRANCH}")
    # --dry-run and --commit share the dry_run destination, so committing means
    # dry_run is False. Canonical writes stay explicit: commit requires promotion.
    if not args.dry_run and not args.promote:
        raise SystemExit("--commit requires --promote; canonical writes must be explicit.")

    input_path = Path(args.input)
    raw = json.loads(input_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise SystemExit("Input must be one JSON batch object.")
    os.environ["OPENFOOTY_CANONICAL_DATABASE_URL"] = database_url

    result = NeonIngestionService().submit(raw, promote=args.promote, dry_run=args.dry_run)
    output = Path(args.out)
    output.mkdir(parents=True, exist_ok=True)
    (output / "run_report.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8",
    )
    skipped = result.get("skipped", [])
    write_csv(output / "skipped.csv", skipped, [
        "item_key", "reason", "existing_score", "incoming_score", "different"
    ])
    differences = [row for row in skipped if row.get("different")]
    write_csv(output / "differences.csv", differences, [
        "item_key", "reason", "existing_score", "incoming_score", "different"
    ])
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except IngestionError as exc:
        print(f"Loader rejected the batch: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
