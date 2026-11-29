"""Build canonical strength-of-schedule features from retained JSON artifacts only."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from openfooty.canonical_strength_of_schedule import build_canonical_strength_of_schedule_report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matches-json", type=Path, required=True)
    parser.add_argument("--parse-report-json", type=Path, required=True)
    parser.add_argument("--identity-registry-json", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-md", type=Path, required=True)
    parser.add_argument("--source-id", default=None)
    args = parser.parse_args()

    payload = json.loads(args.matches_json.read_text(encoding="utf-8"))
    records = payload.get("records") if isinstance(payload, dict) else payload
    if not isinstance(records, list):
        raise ValueError("matches input must be an array or an object with a records array")
    parse_report = json.loads(args.parse_report_json.read_text(encoding="utf-8"))
    registry = json.loads(args.identity_registry_json.read_text(encoding="utf-8"))
    scope = parse_report["active_season_scope"]
    current = str(scope["current_season_id"])
    previous = str(scope["previous_season_id"])
    if not previous:
        raise ValueError("retained archive does not identify a previous season")

    targets = [
        row for row in records
        if str(row.get("season_id")) == current
        and str(row.get("status", "")).casefold() in {"scheduled", "not_started", "notstarted"}
        and str(row.get("kickoff_utc") or "") > str(row.get("retrieved_at_utc") or "")
    ]
    history = [
        row for row in records
        if str(row.get("season_id")) in {current, previous}
    ]
    report = build_canonical_strength_of_schedule_report(
        history,
        targets,
        registry,
        current_season_id=current,
        previous_season_id=previous,
        source_id=args.source_id,
    )
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_md.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    summary = report["summary"]
    lines = [
        "# Canonical strength-of-schedule build",
        "",
        f"- Status: **{report['status']}**",
        f"- Source namespace: {report['source_id']}",
        f"- Registry: {report['identity_namespace']}",
        f"- Active seasons: {current} and {previous}",
        f"- Retained history rows: **{summary['history_input_count']}**",
        f"- History rows eligible after canonical identity gate: **{summary['history_projected_count']}**",
        f"- History rows excluded for unresolved identity: **{summary['history_excluded_unapproved_or_unmapped_count']}**",
        f"- Future target fixtures: **{summary['target_fixture_count']}**",
        f"- Targets blocked by identity: **{summary['target_blocked_count']}**",
        f"- Feature records built: **{summary['feature_count']}**",
        f"- Both-side complete schedule-strength values: **{summary['complete_both_sides_sos_count']}**",
        "",
        "## Guardrails",
        "",
        "- Offline retained-artifact build; zero provider requests",
        "- No identity decisions, registry writes, schema-v6 changes or production writes",
        "- No feature activation, training, predictions, or ledger writes",
        "- Missing or incomplete ten-match histories remain null; no imputation",
        "",
        "## Blockers",
        "",
    ]
    lines.extend(
        f"- {item['fixture_id']}: {', '.join(item['blockers'])}"
        for item in report["blocked_targets"][:30]
    )
    if not report["blocked_targets"]:
        lines.append("- No target fixture identity blockers recorded.")
    lines.extend(["", "Full per-fixture evidence and provenance are in the JSON artifact."])
    args.output_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], **summary}, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
