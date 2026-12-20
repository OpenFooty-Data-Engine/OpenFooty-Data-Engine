# ChatGPT Direct Data Acceptance Report

**Date:** 2026-12-19
**Scope:** `chatgpt-direct-data-v1`

## Automated acceptance coverage

| Test | Requirement | Evidence |
|---|---|---|
| A | Missing or invalid bearer token is rejected | `test_http_api_requires_auth_and_round_trips_a_submission`, `test_http_error_does_not_echo_the_token` |
| B | Authenticated reads and writes work | `test_insert_writes_canonical_evidence_and_audit`, `test_http_api_requires_auth_and_round_trips_a_submission` |
| C | Every canonical write has evidence | `test_insert_writes_canonical_evidence_and_audit` |
| D | Duplicate batch is idempotent | `test_replaying_the_same_batch_is_idempotent` |
| E | Unsupported claims do not become facts | `test_evidence_classifications_are_not_canonicalized` |
| F | Partial batch writes valid records and reports failures | `test_partial_batch_writes_valid_records_and_reports_failures` |
| G | Historical cutoff is enforced | `test_as_of_read_excludes_later_retrieval`, `test_cutoff_rejects_later_evidence` |
| H | Prediction app consumes new canonical data | `test_prediction_adapter_sees_a_chatgpt_result` |
| I | Secrets are not returned | `test_http_error_does_not_echo_the_token` |
| J | Unsupported perimeters are rejected | `test_unsupported_dataset_and_missing_expected_current_are_record_errors` |
| K | Conflicts do not silently overwrite | `test_insert_conflict_does_not_overwrite`, `test_update_requires_matching_expected_current` |
| L | Dry-run does not write | `test_reconcile_does_not_write` |
| M | Availability hashes verify correctly | `test_availability_hash_matches_store_and_verification` |

## Local test result

```text
2343 passed, 1 skipped, 93 subtests passed, 1 failed
```

The single failure is the pre-existing
`tests/test_pitchapi_statistics_ingestion.py::test_actual_pitchapi_competition_map_is_not_empty_or_stale`.
It reads the partial LaLiga-only `data/processed/competitions.csv` and is
unrelated to this change.

## Not covered by automated tests

| Item | Reason | Required operator action |
|---|---|---|
| Remote ChatGPT connection | No public HTTPS host is provisioned by the repository | Deploy the service and import the OpenAPI Action |
| Production data migration | No data migration is performed | None; the canonical CSV store is reused |
| Paid AI or search providers | Zero-cost constraint | None |
| Live football research accuracy | Depends on the operator's sources | Review evidence and audit rows |

## Acceptance statement

The local interface, evidence gate, idempotency, conflict handling, temporal
cutoff, prediction compatibility and secret non-disclosure are covered by tests.
The remote ChatGPT connection is not claimed as tested until the operator hosts
the service over HTTPS and completes one end-to-end batch.
