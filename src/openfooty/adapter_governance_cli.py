"""Offline CLI for ADP-04/05/06 governance and diagnostic report generation."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from openfooty.adapter_governance import (
    append_identity_proposal,
    append_identity_review,
    assess_fixture_scope,
    build_unmatched_candidate_report,
    validate_competition_season_crosswalk,
    validate_identity_decision_ledger,
)


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    validate_ledger = commands.add_parser("validate-ledger")
    validate_ledger.add_argument("--ledger", type=Path, required=True)

    propose = commands.add_parser("append-proposal")
    propose.add_argument("--ledger", type=Path, required=True)
    propose.add_argument("--proposal", type=Path, required=True)
    propose.add_argument("--output", type=Path, required=True)
    propose.add_argument("--event-id", required=True)
    propose.add_argument("--decision-id", required=True)
    propose.add_argument("--proposer-id", required=True)
    propose.add_argument("--occurred-at-utc", required=True)

    review = commands.add_parser("append-review")
    review.add_argument("--ledger", type=Path, required=True)
    review.add_argument("--output", type=Path, required=True)
    review.add_argument("--event-id", required=True)
    review.add_argument("--decision-id", required=True)
    review.add_argument("--reviewer-id", required=True)
    review.add_argument("--reviewed-at-utc", required=True)
    review.add_argument("--outcome", choices=("approve", "reject"), required=True)
    review.add_argument("--evidence-ref", action="append", required=True)
    review.add_argument("--rationale", required=True)

    validate_scope = commands.add_parser("validate-scope")
    validate_scope.add_argument("--crosswalk", type=Path, required=True)

    assess_scope = commands.add_parser("assess-scope")
    assess_scope.add_argument("--crosswalk", type=Path, required=True)
    assess_scope.add_argument("--candidate", type=Path, required=True)
    assess_scope.add_argument("--output", type=Path, required=True)

    unmatched = commands.add_parser("build-unmatched-report")
    unmatched.add_argument("--packet", type=Path, required=True)
    unmatched.add_argument("--request", type=Path, required=True)
    unmatched.add_argument("--output", type=Path, required=True)
    unmatched.add_argument("--generated-at-utc", required=True)
    unmatched.add_argument("--engine-report-ref", required=True)
    unmatched.add_argument("--page-size", type=int, default=100)
    unmatched.add_argument("--cursor")
    unmatched.add_argument("--retained-artifact-id")
    unmatched.add_argument("--retained-run-id")
    unmatched.add_argument("--retained-artifact-sha256")

    args = parser.parse_args()
    if args.command == "validate-ledger":
        result = validate_identity_decision_ledger(_read(args.ledger))
    elif args.command == "append-proposal":
        result = append_identity_proposal(
            _read(args.ledger), _read(args.proposal), event_id=args.event_id,
            decision_id=args.decision_id, proposer_id=args.proposer_id,
            occurred_at_utc=args.occurred_at_utc,
        )
        _write(args.output, result)
        result = {"written_to": str(args.output), **validate_identity_decision_ledger(result)}
    elif args.command == "append-review":
        result = append_identity_review(
            _read(args.ledger), event_id=args.event_id, decision_id=args.decision_id,
            reviewer_id=args.reviewer_id, reviewed_at_utc=args.reviewed_at_utc,
            outcome=args.outcome, evidence_refs=args.evidence_ref, rationale=args.rationale,
        )
        _write(args.output, result)
        result = {"written_to": str(args.output), **validate_identity_decision_ledger(result)}
    elif args.command == "validate-scope":
        result = validate_competition_season_crosswalk(_read(args.crosswalk))
    elif args.command == "assess-scope":
        result = assess_fixture_scope(_read(args.candidate), _read(args.crosswalk))
        _write(args.output, result)
        result = {"written_to": str(args.output), **result}
    else:
        retained_values = (
            args.retained_artifact_id, args.retained_run_id, args.retained_artifact_sha256
        )
        if any(value is not None for value in retained_values) and not all(retained_values):
            parser.error(
                "--retained-artifact-id, --retained-run-id and "
                "--retained-artifact-sha256 must be supplied together"
            )
        retained_metadata = None
        if all(retained_values):
            retained_metadata = {
                "artifact_id": args.retained_artifact_id,
                "run_id": args.retained_run_id,
                "sha256": args.retained_artifact_sha256,
            }
        result = build_unmatched_candidate_report(
            _read(args.packet), _read(args.request),
            generated_at_utc=args.generated_at_utc,
            engine_report_ref=args.engine_report_ref,
            page_size=args.page_size, cursor=args.cursor,
            retained_source_artifact=retained_metadata,
        )
        _write(args.output, result)
        result = {
            "written_to": str(args.output),
            "request_id": result["request_id"],
            "total_unmatched": result["summary"]["total_unmatched"],
            "returned_count": result["pagination"]["returned_count"],
            "next_cursor": result["pagination"]["next_cursor"],
            "payload_sha256": result["payload_sha256"],
        }
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
