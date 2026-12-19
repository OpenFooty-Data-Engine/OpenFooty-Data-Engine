"""Compare two forward-corpus reports fixture by fixture."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any, Mapping

COMPARE_VERSION = "forward-corpus-compare-v1"


def _records(report: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    return {
        str(record.get("fixture_id")): record
        for record in report.get("records", [])
        if record.get("fixture_id")
    }


def _ready(record: Mapping[str, Any]) -> bool:
    return not record.get("block_reasons")


def compare_reports(old: Mapping[str, Any], new: Mapping[str, Any]) -> dict[str, Any]:
    old_records = _records(old)
    new_records = _records(new)
    fixture_ids = sorted(set(old_records) | set(new_records))
    changes = []
    for fixture_id in fixture_ids:
        before = old_records.get(fixture_id)
        after = new_records.get(fixture_id)
        if before is None:
            changes.append({"fixture_id": fixture_id, "change": "ADDED"})
            continue
        if after is None:
            changes.append({"fixture_id": fixture_id, "change": "REMOVED"})
            continue
        old_ready, new_ready = _ready(before), _ready(after)
        if old_ready == new_ready and before.get("block_reasons") == after.get("block_reasons"):
            change = "UNCHANGED"
        elif not old_ready and new_ready:
            change = "CLEARED"
        elif old_ready and not new_ready:
            change = "REGRESSED"
        else:
            change = "CHANGED"
        changes.append({
            "fixture_id": fixture_id,
            "competition_id": after.get("competition_id"),
            "kickoff_utc": after.get("kickoff_utc"),
            "change": change,
            "old_ready": old_ready,
            "new_ready": new_ready,
            "old_block_reasons": before.get("block_reasons", []),
            "new_block_reasons": after.get("block_reasons", []),
            "old_history_prior_completed_matches": before.get("history_prior_completed_matches"),
            "new_history_prior_completed_matches": after.get("history_prior_completed_matches"),
            "old_record_sha256": before.get("record_sha256"),
            "new_record_sha256": after.get("record_sha256"),
            "old_package_sha256": before.get("package_sha256"),
            "new_package_sha256": after.get("package_sha256"),
        })
    counts = Counter(change["change"] for change in changes)
    return {
        "compare_version": COMPARE_VERSION,
        "old_report": old.get("source_report") or old.get("report_path") or "",
        "new_report": new.get("source_report") or new.get("report_path") or "",
        "summary": {
            "old_fixtures": len(old_records),
            "new_fixtures": len(new_records),
            "changes": dict(sorted(counts.items())),
            "old_ready": sum(_ready(record) for record in old_records.values()),
            "new_ready": sum(_ready(record) for record in new_records.values()),
            "old_blocked": sum(not _ready(record) for record in old_records.values()),
            "new_blocked": sum(not _ready(record) for record in new_records.values()),
        },
        "fixtures": changes,
    }


def render_markdown(report: Mapping[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Forward corpus fixture-by-fixture comparison",
        "",
        f"- Old ready: {summary['old_ready']}/{summary['old_fixtures']}",
        f"- New ready: {summary['new_ready']}/{summary['new_fixtures']}",
        f"- Changes: {summary['changes']}",
        "",
        "| Fixture | Competition | Change | Old history | New history | Old block | New block |",
        "|---|---|---|---:|---:|---|---|",
    ]
    for row in report["fixtures"]:
        if row["change"] == "UNCHANGED":
            continue
        lines.append(
            f"| `{row['fixture_id']}` | {row.get('competition_id', '')} | "
            f"{row['change']} | {row.get('old_history_prior_completed_matches', '')} | "
            f"{row.get('new_history_prior_completed_matches', '')} | "
            f"{', '.join(row.get('old_block_reasons', []))} | "
            f"{', '.join(row.get('new_block_reasons', []))} |"
        )
    if not any(row["change"] != "UNCHANGED" for row in report["fixtures"]):
        lines.append("| - | - | No fixture-level change | - | - | - | - |")
    return "\n".join(lines) + "\n"


def compare_files(old_path: Path, new_path: Path) -> dict[str, Any]:
    old = json.loads(old_path.read_text(encoding="utf-8"))
    new = json.loads(new_path.read_text(encoding="utf-8"))
    report = compare_reports(old, new)
    report["old_report"] = str(old_path)
    report["new_report"] = str(new_path)
    return report
