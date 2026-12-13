# Offline fixture review-decision validation

**Status:** implemented as a non-applying validation stage. It does not approve identities, schedules, or selectable fixtures.

## Purpose

The human-review CSV is an editable worksheet. This validator checks a returned worksheet against the original retained candidate packet, verifies that source/evidence columns have not changed, and validates any completed reviewer decisions. It produces a JSON validation report only.

## Run

After downloading both files from the same Offline Fixture Candidate Review workflow artifact:

    python scripts/validate_fixture_review_decisions.py \
      --packet fixture_candidate_review_packet.json \
      --worksheet completed_fixture_human_review.csv \
      --output fixture_review_decision_validation.json

## Decision values

- `approve_for_next_stage`: requires reviewer, UTC review timestamp, all three proposed canonical IDs, lifecycle status, confirmation status, and a current schedule source reference. A confirmed schedule must have lifecycle status `scheduled`.
- `hold`: requires reviewer, UTC review timestamp, and review notes.
- `reject`: requires reviewer, UTC review timestamp, and review notes.
- Blank decision fields are permitted and remain pending human review.

“Approve for next stage” means only that the reviewer supplied a complete proposal for a later controlled approval process. It does not create canonical mappings or authorize production use.

## Fail-closed checks

- Exact CSV column names and order.
- Exact row count and unique review keys.
- Every immutable evidence field matches a fresh export from the supplied packet.
- Reviewer metadata and UTC timestamps are complete.
- Decision and lifecycle vocabularies are constrained.
- An approval proposal includes canonical IDs and a current schedule evidence reference.
- Hold/reject decisions include a reason.

## Explicit non-effects

The validator is offline-only. It does not apply decisions, write canonical registries, create team or fixture mappings, approve schedule lifecycle, change source data, make fixtures selectable, contact providers, collect data, predict, or write to the ledger/model.
