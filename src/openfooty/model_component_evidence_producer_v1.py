"""Build the per-fixture model component evidence v1 artifact."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

from .prediction_contract_v2 import validate_prediction_response_v2

from .model_component_evidence_v1 import (
    build_model_component_evidence_v1,
    build_not_supplied_model_component_evidence_v1,
)


def canonical_target_from_response(response: dict[str, Any]) -> dict[str, Any]:
    fixture = response.get("fixture")
    if not isinstance(fixture, dict):
        raise ValueError("v2 response does not contain a fixture object")
    canonical = fixture.get("canonical_identity")
    source = fixture.get("source_identity")
    kickoff = fixture.get("kickoff")
    if not isinstance(canonical, dict) or not isinstance(source, dict) or not isinstance(kickoff, dict):
        raise ValueError("v2 response is missing canonical, source or kickoff identity")
    target = {
        "canonical_fixture_id": canonical.get("fixture_id"),
        "canonical_home_team_id": canonical.get("home_team_id"),
        "canonical_away_team_id": canonical.get("away_team_id"),
        "competition_id": fixture.get("competition_id"),
        "season_id": fixture.get("season_id"),
        "kickoff_at_utc": kickoff.get("kickoff_at_utc"),
        "source_fixture_id": source.get("source_fixture_id"),
        "source_id": source.get("source_id"),
    }
    missing = [key for key, value in target.items() if not isinstance(value, str) or not value.strip()]
    if missing:
        raise ValueError("v2 response identity is incomplete: " + ", ".join(missing))
    return target


def build_from_files(
    response_path: str | Path,
    output_path: str | Path,
    feature_record_path: str | Path | None = None,
) -> dict[str, Any]:
    response = json.loads(Path(response_path).read_text(encoding="utf-8"))
    validate_prediction_response_v2(response)
    if response.get("response_status") != "DATA_AVAILABLE":
        raise ValueError("model component evidence requires a DATA_AVAILABLE v2 response")
    target = canonical_target_from_response(response)
    if feature_record_path:
        feature_record = json.loads(Path(feature_record_path).read_text(encoding="utf-8"))
        envelope = build_model_component_evidence_v1(feature_record, target)
    else:
        envelope = build_not_supplied_model_component_evidence_v1(target)

    root = Path(__file__).resolve().parents[2]
    schema = json.loads(
        (root / "contracts" / "model-component-evidence.v1.schema.json").read_text(encoding="utf-8")
    )
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(envelope)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(envelope, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return envelope


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--response-json", required=True)
    parser.add_argument("--feature-record")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    envelope = build_from_files(args.response_json, args.output, args.feature_record)
    print(json.dumps({
        "contract_version": envelope["contract_version"],
        "producer_status": "FEATURE_RECORD_BOUND" if args.feature_record else "FEATURE_RECORD_NOT_SUPPLIED",
        "scoring_enabled": envelope["scoring_enabled"],
        "component_statuses": {
            name: component["status"]
            for name, component in envelope["components"].items()
        },
        "output": args.output,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
