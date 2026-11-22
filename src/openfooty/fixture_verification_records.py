"""Join public fixture observations to a private sample without exposing provider IDs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from openfooty.fixture_verification import FIELD_NAMES, validate_records
from openfooty.fixture_verification_template import build_verification_template


def build_verification_records(
    manifest: dict[str, Any], evidence_packet: dict[str, Any]
) -> list[dict[str, Any]]:
    sample = manifest.get("sample")
    cases = evidence_packet.get("cases")
    if not isinstance(sample, list) or not isinstance(cases, list):
        raise ValueError("Manifest sample and evidence packet cases must be lists")

    records = build_verification_template(manifest)
    records_by_id = {record["event_id"]: record for record in records}
    matched_event_ids: set[str] = set()

    for case in cases:
        fixture = case.get("fixture")
        field_results = case.get("field_results")
        if not isinstance(fixture, dict) or not isinstance(field_results, dict):
            raise ValueError("Each evidence case needs fixture and field_results objects")
        required_fixture_keys = (
            "home_team_name",
            "away_team_name",
            "tournament_name",
            "date_utc",
        )
        if any(not isinstance(fixture.get(key), str) or not fixture[key] for key in required_fixture_keys):
            raise ValueError("Evidence case fixture identity is incomplete")

        matches = [
            row for row in sample
            if row.get("home_team_name") == fixture["home_team_name"]
            and row.get("away_team_name") == fixture["away_team_name"]
            and row.get("tournament_name") == fixture["tournament_name"]
            and isinstance(row.get("kickoff_utc"), str)
            and row["kickoff_utc"][:10] == fixture["date_utc"]
        ]
        if len(matches) != 1:
            raise ValueError(
                "Evidence fixture must match exactly one private manifest row; "
                f"found {len(matches)} for {fixture!r}"
            )

        event_id = str(matches[0]["event_id"])
        if event_id in matched_event_ids:
            raise ValueError(f"Duplicate evidence case for private event {event_id}")
        matched_event_ids.add(event_id)
        target = records_by_id[event_id]["field_results"]

        for field_name, supplied in field_results.items():
            if field_name not in FIELD_NAMES:
                raise ValueError(f"Evidence case contains unknown field {field_name!r}")
            if not isinstance(supplied, dict):
                raise ValueError(f"Evidence result for {field_name} must be an object")
            target[field_name]["outcome"] = supplied.get("outcome", "not_checked")
            target[field_name]["evidence"] = supplied.get("evidence", [])
            if "adjudication" in supplied:
                target[field_name]["adjudication"] = supplied["adjudication"]

    # Return the normalized validation output so derived event-context states and
    # manifest-bound provider values are persisted in the inspectable audit artifact.
    validated = validate_records(manifest, records)
    return [validated[record["event_id"]] for record in records]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--evidence-packet", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    evidence_packet = json.loads(args.evidence_packet.read_text(encoding="utf-8"))
    records = build_verification_records(manifest, evidence_packet)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(records, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    populated = sum(
        field["outcome"] != "not_checked"
        for record in records
        for field in record["field_results"].values()
    )
    print(json.dumps({
        "fixture_records": len(records),
        "populated_field_outcomes": populated,
        "pending_field_outcomes": len(records) * len(FIELD_NAMES) - populated,
        "provider_requests_attempted": 0,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
