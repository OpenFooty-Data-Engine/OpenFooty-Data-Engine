"""Filter public fixture observations to those represented in a private sample.

Unmatched public observations are preserved in a separate audit report; they are
not treated as failures or silently joined to an unrelated private fixture.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def fixture_matches(row: dict[str, Any], fixture: dict[str, Any]) -> bool:
    return (
        row.get("home_team_name") == fixture.get("home_team_name")
        and row.get("away_team_name") == fixture.get("away_team_name")
        and row.get("tournament_name") == fixture.get("tournament_name")
        and isinstance(row.get("kickoff_utc"), str)
        and row["kickoff_utc"][:10] == fixture.get("date_utc")
    )


def filter_evidence_packet(
    manifest: dict[str, Any], packet: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    sample, cases = manifest.get("sample"), packet.get("cases")
    if not isinstance(sample, list) or not isinstance(cases, list):
        raise ValueError("Manifest sample and evidence packet cases must be lists")

    matched, unmatched = [], []
    for case in cases:
        fixture = case.get("fixture") if isinstance(case, dict) else None
        field_results = case.get("field_results") if isinstance(case, dict) else None
        if not isinstance(fixture, dict) or not isinstance(field_results, dict):
            raise ValueError("Each evidence case needs fixture and field_results objects")
        matches = [row for row in sample if fixture_matches(row, fixture)]
        if len(matches) > 1:
            raise ValueError(
                "Public evidence fixture ambiguously matches multiple sample rows: "
                f"{fixture!r}"
            )
        if len(matches) == 1:
            matched.append(case)
        else:
            unmatched.append({
                "fixture": fixture,
                "reason": "NOT_IN_REPLICATED_SAMPLE",
            })

    filtered = {key: value for key, value in packet.items() if key != "cases"}
    filtered["cases"] = matched
    report = {
        "schema_version": 1,
        "report_type": "public_evidence_sample_join_filter_report",
        "input_case_count": len(cases),
        "matched_case_count": len(matched),
        "unmatched_case_count": len(unmatched),
        "unmatched_cases": unmatched,
        "note": (
            "Unmatched observations remain valid public observations but are outside "
            "this random sample; they are excluded from this sample's verification "
            "records and are not counted as verified fixtures."
        ),
    }
    return filtered, report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--evidence-packet", type=Path, required=True)
    parser.add_argument("--output-packet", type=Path, required=True)
    parser.add_argument("--output-report", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    packet = json.loads(args.evidence_packet.read_text(encoding="utf-8"))
    filtered, report = filter_evidence_packet(manifest, packet)
    for path, value in (
        (args.output_packet, filtered),
        (args.output_report, report),
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\\n",
            encoding="utf-8",
        )
    print(json.dumps({
        "input_case_count": report["input_case_count"],
        "matched_case_count": report["matched_case_count"],
        "unmatched_case_count": report["unmatched_case_count"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
