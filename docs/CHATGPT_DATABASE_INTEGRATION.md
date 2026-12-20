# ChatGPT Database Integration

**Status:** Implemented against the existing canonical store
**Date:** 2026-12-19

## 1. What "database" means here

The repository's authoritative football data is the versioned CSV store under
`data/processed/`. The PostgreSQL instance configured by
`OPENFOOTY_DATABASE_URL` is operational metadata only. No canonical database
migration is introduced by this change.

The direct interface therefore provides database-like operations over the
official canonical store:

| Operation | Implementation |
|---|---|
| Read | `ChatGptDataInterface.read()` and `POST /v1/read` |
| Identify missing data | `ChatGptDataInterface.missing()` and `POST /v1/missing` |
| Insert | `POST /v1/submit` with `operation: insert` |
| Update | `POST /v1/submit` with `operation: update` and `expected_current` |
| Verify | `GET /v1/batches/{batch_id}` |
| Reconcile | `POST /v1/reconcile` (dry run) |

## 2. Storage layout

| File | Purpose |
|---|---|
| `data/processed/<dataset>.csv` | Existing canonical datasets |
| `data/processed/data_evidence.csv` | Append-only evidence registry |
| `data/processed/chatgpt_data_batches.csv` | Batch ledger and idempotency hashes |
| `data/processed/chatgpt_data_audit.csv` | Per-record write and rejection audit |

All four are managed by `CsvStore`. A batch that touches canonical data writes
the canonical datasets, evidence, audit and batch ledger in one recoverable
transaction through `CsvStore.write_many_atomic()`.

## 3. Write path

```text
POST /v1/submit
  -> validate batch header
  -> validate each record independently
  -> reject unsupported datasets and missing evidence
  -> classify evidence
  -> VERIFIED only: insert/update canonical row
  -> append evidence rows
  -> append audit rows
  -> append batch ledger row
  -> one atomic multi-file write
  -> return per-record outcomes
```

A malformed record does not roll back valid records in the same batch. The
response reports each failure separately. A storage failure aborts the whole
transaction and is returned as an internal error without partial visibility.

## 4. Read path

```text
POST /v1/read or GET /v1/read
  -> authenticate bearer token
  -> load one canonical or evidence dataset
  -> apply exact-match filters
  -> optional as_of_utc cutoff
  -> paginate
```

`as_of_utc` compares the row's retrieval timestamp. Rows retrieved after the
cutoff are excluded. This is the historical-leakage guard used by backtests.

## 5. Verification path

`GET /v1/batches/{batch_id}`:

1. Loads the batch ledger row.
2. Loads audit rows for the batch.
3. Re-reads each canonical record by its natural key.
4. Recomputes the record hash.
5. Confirms the evidence ID exists in `data_evidence`.
6. Returns `verified: true` only when every canonical audit row still matches.

A successful HTTP 200 from `POST /v1/submit` is therefore not the only proof of
a write. Verification is a separate read-back operation.

## 6. Evidence and classification

Only `VERIFIED` evidence reaches canonical data.

- `PROVISIONAL` is retained in `data_evidence` and audit only.
- `CONFLICTED`, `REJECTED` and `UNKNOWN` are retained in audit and evidence but
  never canonicalized.
- Missing evidence rejects the record.

A tactical assessment must be labelled as an analytical observation in
`quoted_evidence` and `source_name`; it is not converted into an objective
statistic.

## 7. Prediction compatibility

The prediction adapter reads the same canonical files as before. No prediction
weights, feature definitions or readiness thresholds change.

- A ChatGPT-submitted result or statistic is visible to
  `build_stored_prediction_response()` after the atomic write.
- A provisional value is invisible to the adapter.
- Existing readiness rules still decide whether a fixture is prediction-ready.
- Missing values remain missing; no zero is synthesized.

## 8. Security boundaries

- The API accepts only a bearer token. It never accepts database credentials.
- The token is read from `OPENFOOTY_CHATGPT_DATA_TOKEN`.
- The API does not accept SQL, file paths, Python or shell commands.
- The API validates dataset names against `SCHEMAS`.
- Body size is limited to 5 MB and batches to 1,000 records.
- Responses never include the token or `OPENFOOTY_DATABASE_URL`.
- The operational PostgreSQL database is not reachable through this API.

## 9. Failure handling

| Failure | Result |
|---|---|
| Missing token | HTTP 401 |
| Unknown dataset | `UNSUPPORTED_DATASET` |
| Missing evidence | Record `REJECTED`; batch `PARTIAL` or `REJECTED` |
| Evidence after cutoff | Record `REJECTED` with `EVIDENCE_AFTER_CUTOFF` |
| Update without `expected_current` | Record `REJECTED` |
| Existing value differs | Record `CONFLICT`; canonical value unchanged |
| Duplicate batch and payload | Stored result returned with `idempotent: true` |
| Reused batch ID with new payload | HTTP 409 `BATCH_CONFLICT` |
| Storage failure | HTTP 500; no partial write is left visible |

## 10. Rollback

Because writes are atomic CSV replacements, rollback is a restore of the prior
CSV files from the repository or backup. The batch ledger and audit rows identify
what changed. Evidence and audit rows are append-only; do not delete them to
"undo" a value. Correct the value with a new verified submission.

## 11. Operational database

The PostgreSQL metadata store remains unchanged. It is not used for canonical
writes, and this change adds no migration to it. If a future decision moves
canonical data into PostgreSQL, that requires a separate ADR, migration,
prediction-application change and rollback plan.
