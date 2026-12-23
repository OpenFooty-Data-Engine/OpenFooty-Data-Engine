# OpenFooty source evidence verifier Worker

This Worker is a scheduled, fail-closed verifier for staged team-statistic observations. It is not the ingestion API and has no public action endpoint.

## Runtime behavior

- Cron cadence: every 15 minutes.
- Maximum new observations examined per run: 20.
- Maximum candidate groups retried per run: 40.
- Maximum fetched response size: 1 MB.
- Only HTTPS URLs under the registered source host and base path are fetched.
- Redirects, unsupported content types, invalid quotes and candidate values not present in the quoted text are rejected.
- A successful fetch is recorded by the database-owned immutable attestation function.
- Fetch failures are recorded with database-backed exponential backoff (15 minutes initially, up to 24 hours).
- Quarantined groups are retried no more frequently than every six hours.
- The Worker never writes canonical rows directly. It calls the restricted database functions to attest, register, verify and promote.

## Required database role

Provision a dedicated login role named `openfooty_evidence_verifier` for the development branch. Do not reuse `openfooty_owner`, `openfooty_ingestion_worker`, or the ingestion Worker's Hyperdrive credentials.

Grant only:

- `USAGE` on schema `openfooty`.
- `SELECT` on `ingestion_item_observations`, `ingestion_batch_items`, `evidence_records`, `sources`, `evidence_fetch_attestations`, `evidence_fetch_retry_state`, `ingestion_candidate_group_evidence`, and `ingestion_candidate_groups`.
- `EXECUTE` on:
  - `attest_team_statistic_source_fetch(uuid,text,smallint,text,text,text)`
  - `record_source_fetch_failure(uuid,text)`
  - `register_team_statistic_candidate(uuid)`
  - `promote_verified_team_statistic_candidate_group(uuid)`

Do not grant direct INSERT/UPDATE/DELETE/TRUNCATE privileges, stage-function execution, owner membership, or access to unrelated schemas. Revoke broad schema-wide/default SELECT grants after creating the login role.

## Cloudflare setup

1. Create a separate Hyperdrive configuration connected as `openfooty_evidence_verifier` to the development Neon branch.
2. Add its ID as the `VERIFIER_DB` binding in `wrangler.toml`.
3. Verify the role cannot stage batches or directly mutate canonical tables.
4. Deploy `openfooty-source-verifier` to development only.
5. Confirm scheduled runs fetch/attest sources, register candidate groups and promote only eligible rows.
6. Confirm fetch failures back off and no source scope is implicitly approved.
7. Only after sustained clean development runs should production be considered, with a separate role/Hyperdrive and explicit owner approval.

## Current status

The Worker and Cron configuration are code-only. The Hyperdrive binding is intentionally unconfigured. No verifier DB role, secret, Hyperdrive resource, Cron trigger or deployment has been created. Source authority scopes must be approved separately; this Worker cannot approve sources or widen their scope.
