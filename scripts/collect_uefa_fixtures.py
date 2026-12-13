#!/usr/bin/env python3
"""Run bounded UEFA first-party fixture collection and write diagnostics."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from openfooty.uefa_fixture_collector import collect_uefa_fixtures  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="reports/uefa")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--max-pages", type=int, default=16)
    args = parser.parse_args()
    reference = json.loads(
        (ROOT / "data/reference/uefa_secondary_matchdays_2026-27.json").read_text(encoding="utf-8")
    )
    report = collect_uefa_fixtures(limit=args.limit, max_pages=args.max_pages, reference=reference)
    output_dir = ROOT / args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "uefa_fixture_collection.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    summary = report["summary"]
    lines = [
        "# UEFA first-party fixture collection",
        "",
        f"- Retrieved: {report['retrieved_at_utc']}",
        f"- Fixtures: {summary['fixture_count']}",
        f"- Requests/pages: {summary['request_count']}",
        f"- Pagination complete: {summary['pagination_complete']}",
        f"- Reference pairings: {summary['reference_pairings_matched']}/{summary['reference_fixtures_expected']}",
        f"- Reference kickoffs: {summary['reference_kickoff_matches']}/{summary['reference_fixtures_expected']}",
        f"- Overall technical pass: {summary['overall_pass']}",
        "",
        "| Competition | Fixtures | Pages | Pagination complete |",
        "|---|---:|---:|---|",
    ]
    for slug, coverage in summary["coverage_by_competition"].items():
        lines.append(
            f"| {slug} | {coverage['events']} | {coverage['pages']} | {coverage['pagination_complete']} |"
        )
    (output_dir / "uefa_fixture_collection.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
