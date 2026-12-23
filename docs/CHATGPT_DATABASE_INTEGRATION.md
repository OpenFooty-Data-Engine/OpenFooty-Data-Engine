# ChatGPT to Neon ingestion integration

**Status:** development implementation. No public HTTP endpoint, runtime login,
production migration or production data load is enabled.

## One path

```text
ChatGPT research
  -> evidence-bound JSON packet
  -> openfooty neon-submit
  -> Neon staging (openfooty.ingestion_*)
  -> independent verification (not yet enabled)
  -> future reviewed canonical promotion
  -> openfooty.v_prediction_* read views
  -> Football Prediction App (read-only)
```

There is no CSV write path in the clean-slate system. CSV is an optional
export/import/backup format only.

## Submit a packet

```bash
export OPENFOOTY_CANONICAL_DATABASE_URL='postgresql://...'
openfooty neon-submit --file packet.json
openfooty neon-verify --batch-id 0b6e4d5c-6f1a-4a3e-9f6b-2f6d0f1c9a11
```

`NeonIngestionService` validates the packet and stages each item as provisional
evidence. It does **not** invoke either canonical-promotion function. Caller-
supplied `verified` classifications are rejected. A repeated batch ID with the
same payload is an idempotent replay. A repeated ID with a different payload
is rejected.

## Evidence and promotion

- The AI supplies an absolute HTTPS URL, retrieval/observation timestamps, a
  structured claim, a short excerpt and a method version.
- The service records the URL host as attribution metadata. It does not
  approve, certify or restrict the publisher.
- The service hashes the captured evidence packet. It does not claim to hash
  the entire remote page.
- Every new Python submission remains provisional; this path does not promote
  canonical rows.
- The deployed Cloudflare Worker also stages provisional observations only.
- Automatic promotion is disabled until an independent database-owned verifier,
  representative-selection logic and isolated test coverage are implemented.

## Security boundary

- Database credentials are read server-side from
  `OPENFOOTY_CANONICAL_DATABASE_URL`.
- The AI caller never receives the database URL, a password, arbitrary SQL
  access or a database role.
- `openfooty_ingest` cannot write canonical domain tables directly and must not
  execute either promotion function. Proposed migration 035 removes the
  remaining wrapper grants from non-owner ingestion roles; it has not been
  applied to Neon.
- `openfooty_app_readonly` can select the prediction views and nothing else.
- No public endpoint is enabled. Authentication, rate limits, request
  redaction, a runtime login and deployment review are still required.

## Prediction app

The app reads only `openfooty.v_prediction_*` through
`OPENFOOTY_APP_READONLY_DATABASE_URL`. It never reads staging, canonical base
tables or writes. The model formula and weights are unchanged.

See `docs/architecture/` for the canonical model, packet contract, permission
model and validation record.
