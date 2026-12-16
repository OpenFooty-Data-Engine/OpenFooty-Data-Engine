"""Deterministic ingestion of quarantine observations into the shared ledger.

The ingestion step is deliberately separate from canonical promotion. It writes
only ``source_observations`` and a content-addressed ingestion report. Provider
rows stay attributable, hash-addressed and immutable.
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from .csv_store import CsvStore
from .observation_contract import (
    CONTRACT_VERSION,
    canonical_sha256,
    load_observation_records,
    observation_rows,
    validate_observation,
)

REPORT_VERSION = "observation-ingestion-v1"


def _clean(value: object) -> str:
    return str(value or "").strip()


def build_ingestion_report(
    observations: Iterable[dict[str, Any]],
    failures: Iterable[dict[str, str]],
    *,
    written_rows: int,
    generated_at_utc: str | None = None,
) -> dict[str, Any]:
    rows = list(observations)
    failure_rows = list(failures)
    by_source = Counter(_clean(row.get("source_id")) or "unknown" for row in rows)
    by_dataset = Counter()
    by_field = Counter()
    for row in rows:
        for observation_row in observation_rows(row):
            by_dataset[observation_row["dataset"]] += 1
            by_field[f"{observation_row['dataset']}.{observation_row['field_name']}"] += 1
    missing_source_url = sum(not _clean(row.get("source_url")) for row in rows)
    missing_retrieved = sum(not _clean(row.get("retrieved_at_utc")) for row in rows)
    generated = (generated_at_utc or datetime.now(timezone.utc).isoformat()).replace(
        "+00:00", "Z"
    )
    payload = {
        "report_version": REPORT_VERSION,
        "contract_version": CONTRACT_VERSION,
        "generated_at_utc": generated,
        "summary": {
            "records_seen": len(rows) + len(failure_rows),
            "observations_accepted": len(rows),
            "observation_rows_written": written_rows,
            "skipped_records": len(failure_rows),
            "missing_source_url": missing_source_url,
            "missing_retrieved_at_utc": missing_retrieved,
            "canonical_writes": False,
            "promotion_performed": False,
        },
        "by_source": dict(sorted(by_source.items())),
        "by_dataset": dict(sorted(by_dataset.items())),
        "by_field": dict(sorted(by_field.items())),
        "failures": failure_rows[:200],
    }
    payload["report_sha256"] = canonical_sha256({
        "report_version": REPORT_VERSION,
        "contract_version": CONTRACT_VERSION,
        "summary": payload["summary"],
        "by_source": payload["by_source"],
        "by_dataset": payload["by_dataset"],
        "by_field": payload["by_field"],
    })
    return payload


def write_ingestion_report(report: dict[str, Any], output_dir: str | Path) -> Path:
    digest = str(report.get("report_sha256") or "")
    if len(digest) != 64:
        raise ValueError("Observation ingestion report is missing its SHA-256 digest")
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"observation_ingestion_{digest[:16]}.json"
    payload = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists():
        if path.read_text(encoding="utf-8") != payload:
            raise FileExistsError(f"Refusing to overwrite a different ingestion report: {path}")
        return path
    path.write_text(payload, encoding="utf-8")
    return path


def render_ingestion_markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Quarantine observation ingestion",
        "",
        f"- Contract: `{report['contract_version']}`",
        f"- Records seen: {summary['records_seen']}",
        f"- Observations accepted: {summary['observations_accepted']}",
        f"- Observation rows written: {summary['observation_rows_written']}",
        f"- Skipped records: {summary['skipped_records']}",
        f"- Missing source URL: {summary['missing_source_url']}",
        f"- Canonical writes: {summary['canonical_writes']}",
        "",
        "| Source | Observations |",
        "|---|---:|",
    ]
    for source, count in report["by_source"].items():
        lines.append(f"| {source} | {count} |")
    lines.extend(["", "No canonical fixture or result was written by this step.", ""])
    return "\n".join(lines)


def ingest_observation_paths(
    store: CsvStore,
    paths: Iterable[str | Path],
    *,
    source_hint: str = "",
    retrieved_at_utc: str = "",
    dry_run: bool = False,
    generated_at_utc: str | None = None,
) -> dict[str, Any]:
    """Normalize quarantine files and append the shared observation ledger."""
    observations, failures = load_observation_records(
        paths, source_hint=source_hint, retrieved_at_utc=retrieved_at_utc
    )
    valid: list[dict[str, Any]] = []
    for observation in observations:
        reasons = validate_observation(observation)
        if reasons:
            failures.append({
                "path": "",
                "reason": ";".join(reasons),
                "source_record_id": _clean(observation.get("source_record_id")),
            })
            continue
        valid.append(observation)

    rows: dict[str, dict[str, str]] = {}
    for observation in valid:
        for row in observation_rows(observation):
            rows.setdefault(row["observation_id"], row)

    written = 0
    if rows and not dry_run:
        written = store.append("source_observations", rows.values())
    elif rows:
        written = len(rows)

    report = build_ingestion_report(
        valid,
        failures,
        written_rows=written,
        generated_at_utc=generated_at_utc,
    )
    report["dry_run"] = dry_run
    return report


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", action="append", required=True)
    parser.add_argument("--data-dir", default="data/processed")
    parser.add_argument("--output", default="data/processed")
    parser.add_argument("--source-id", default="")
    parser.add_argument("--retrieved-at-utc", default="")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    store = CsvStore(args.data_dir)
    report = ingest_observation_paths(
        store,
        args.input,
        source_hint=args.source_id,
        retrieved_at_utc=args.retrieved_at_utc,
        dry_run=args.dry_run,
    )
    output = Path(args.output)
    report_path = write_ingestion_report(report, output)
    markdown_path = report_path.with_suffix(".md")
    markdown_path.write_text(render_ingestion_markdown(report), encoding="utf-8")
    print(json.dumps({
        "status": "DRY_RUN" if args.dry_run else "INGESTED",
        "report": str(report_path),
        "summary": report["summary"],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
