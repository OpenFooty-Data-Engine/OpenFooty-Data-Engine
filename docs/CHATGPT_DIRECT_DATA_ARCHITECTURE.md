# ChatGPT Direct Data Architecture

**Status:** Implemented baseline
**Date:** 2026-12-19

## 1. Target relationship

```text
ChatGPT research and verification
              |
              | HTTPS + bearer token
              v
OpenFooty ChatGPT Data Interface
              |
              | read / submit / verify / reconcile
              v
Existing canonical OpenFooty store
  data/processed/*.csv
  data_evidence.csv
  chatgpt_data_batches.csv
  chatgpt_data_audit.csv
              |
              | read-only adapter and readiness
              v
Football prediction application
```

There is one data-producing intelligence: the ChatGPT session operated by the
user. The repository provides infrastructure, validation and storage. It does
not contain specialist research agents, an agent hierarchy or a second data
provider.

## 2. Storage decision

The existing official canonical store is the versioned CSV repository defined by
`docs/architecture/ADR-001-postgresql-operational-store.md`. The PostgreSQL
database configured by `OPENFOOTY_DATABASE_URL` stores operational metadata only.

This implementation therefore writes canonical records to the existing CSV
store. It does not create a parallel database. A relational canonical store
would require a separate ADR, migration, rollback plan and prediction-application
changes.

## 3. Components

| Component | Responsibility |
|---|---|
| `chatgpt_data_contract.py` | Dataset allowlist, natural keys, evidence rules and request validation |
| `chatgpt_data_interface.py` | Read, missing-data, submit, verify and reconcile operations |
| `chatgpt_data_api.py` | Authenticated HTTP/JSON transport |
| `chatgpt_data_*` CSV datasets | Batch ledger, evidence registry and per-record audit |
| `CsvStore` | Atomic canonical writes and transaction recovery |
| `prediction_data_adapter.py` | Read-only prediction data envelope |
| `prediction_readiness.py` | Read-only readiness gate |

## 4. Trust boundaries

- ChatGPT is untrusted input.
- The bearer token authenticates the operator's ChatGPT client. It is not a
  database credential.
- The interface validates every record against the canonical schema.
- A record without evidence is rejected.
- A `PROVISIONAL` record is stored as evidence and audit only; it never enters
  canonical data.
- A `CONFLICTED`, `REJECTED` or `UNKNOWN` record is rejected.
- Only `VERIFIED` records are promoted to canonical data.
- The interface never executes submitted code, SQL or shell commands.
- The interface never returns `OPENFOOTY_DATABASE_URL` or any secret.

## 5. Write lifecycle

1. ChatGPT calls `GET /v1/missing` for a competition and season.
2. ChatGPT researches the missing facts.
3. ChatGPT calls `POST /v1/submit` with a batch of records and evidence.
4. The interface validates schema, keys, provenance, evidence and temporal rules.
5. Valid `VERIFIED` records are merged into canonical datasets.
6. `PROVISIONAL` records are retained in `data_evidence` only.
7. Conflicts and rejections are recorded in `chatgpt_data_audit`.
8. The batch ledger records counts and a deterministic payload hash.
9. ChatGPT calls `GET /v1/batches/{batch_id}` to verify the writes.
10. The prediction adapter reads the updated canonical store.

## 6. Idempotency and conflicts

- A batch ID is unique. Replaying the same batch with the same payload returns
  the stored result and does not write again.
- Reusing a batch ID with a different payload is a conflict.
- Records are keyed by each dataset's natural key.
- An insert whose key already exists with the same core values is `UNCHANGED`.
- An insert whose key exists with different values is `CONFLICT`.
- An update requires `expected_current`; a mismatch is `CONFLICT`.
- Duplicate evidence is deduplicated by a deterministic evidence ID.

## 7. Temporal controls

- Every canonical row carries `retrieved_at_utc`.
- Every evidence row carries `retrieved_at_utc`, optional `observed_at_utc` and
  optional `prediction_cutoff_utc`.
- `GET /v1/read?as_of_utc=...` excludes rows retrieved after the cutoff.
- A submission with a `prediction_cutoff_utc` rejects evidence retrieved after
  that cutoff.
- Historical values are corrected by adding a new evidence row and an audit
  row; existing evidence is not deleted.

## 8. Prediction compatibility

The interface does not change prediction mathematics, feature weights or
readiness thresholds. It only adds a new, validated way for canonical rows to
arrive. The existing adapter and readiness gate remain the consumers.

`VERIFIED` writes are visible to the adapter through the same CSV files the
adapter already reads. `PROVISIONAL` writes are deliberately invisible to the
adapter.

## 9. Non-goals

- No multi-agent research system.
- No second canonical database.
- No scheduled autonomous collection.
- No paid orchestration service.
- No replacement prediction application.
- No invented values.
- No silent overwrite of conflicting canonical data.
