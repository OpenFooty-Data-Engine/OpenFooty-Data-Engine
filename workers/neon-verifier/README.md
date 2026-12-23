# OpenFooty source evidence verifier Worker

This Worker is a scheduled, fail-closed verifier for staged team-statistic observations. It is not the ingestion API and has no public action endpoint.

## Runtime behavior

- Cron cadence: every 15 minutes.
- Maximum new observations examined per run: 20.
- Maximum candidate groups retried per run: 40.
- Maximum fetched response size: 1 MB.
- Only HTTPS URLs under the registered source host and base path are fetched.
- The bounded queue includes only observations covered by an approved source/competition/season/metric scope and carrying a 20–4,000 character quote that contains the candidate value. Other provisional records are left untouched and cannot starve eligible observations.
- Redirects, unsupported content types, invalid quotes and candidate values not present in the quoted text are rejected.
- A successful fetch is recorded by the database-owned immutable attestation function.
- Fetch failures are recorded with database-backed exponential backoff (15 minutes initially, up to 24 hours).
- Quarantined groups are retried no more frequently than every six hours.
- The Worker never writes canonical rows directly. It calls the restricted database functions to attest, register, verify and promote.

## Development environment (2026-12-23)

The following development-only prerequisites have already been provisioned:

- Neon project `red-pond-93820022`, branch `rebuild-schema-dev`, database `openfooty`.
- Migrations 036, 037 and 038 are applied on that development branch.
- Dedicated login role `openfooty_evidence_verifier`.
- Cloudflare Hyperdrive `openfooty-neon-verifier-dev` (ID `f4921ea3366e4777930a10737d81d99e`), using the verifier role, TLS required, caching disabled, and a five-connection limit.
- `wrangler.toml` binds this Hyperdrive as `VERIFIER_DB`.

The verifier role has only the required schema usage, SELECT access to its evidence/staging tables and (after migration 039) read-only SELECT access to `source_authority_scopes`, plus EXECUTE access to the verifier functions. It has no direct write privileges on canonical, staging or scope tables, no staging-function execution, and no owner membership. These permissions must be rechecked after any privilege migration. Migration 039 was applied successfully on the isolated development branch after confirming version 038 was present and version 039 absent; the historical migration reconciliation in issue #1408 remains a separate open task.

## Source authority

Approval is separate from fetching and verification. The database currently contains only six explicitly approved scopes: Championship 2026-27, metrics `interceptions` and `yellow_cards`, from Football Web Pages, CardStats and SportMetrics as independent secondary sources. These approvals do not authorize other competitions, seasons, metrics or sources. The Worker cannot create, approve or widen a source scope. All other candidates remain subject to the database's fail-closed promotion checks.

## Deployment and operation

- The Worker is deployed only through the guarded GitHub Actions workflow `.github/workflows/deploy-neon-source-verifier-worker.yml`, using the `openfooty-dev` environment.
- Deployment runs the Worker tests and Wrangler dry-run check before publishing.
- The configured Cron cadence is every 15 minutes.
- Verify the deployed script and Cron schedule in Cloudflare, then inspect an actual scheduled invocation and its summary logs before treating the Worker as operational.
- No production database, role, Hyperdrive, Worker or schedule is configured by this development deployment.
- Production must use a separate least-privilege role and Hyperdrive, with explicit owner approval.

## Current status

The development Worker is deployed and its 15-minute Cron schedule is active. A manual execution confirmed database connectivity and retry-state writes, but the test produced zero source-fetch attestations and zero canonical promotions: the queue selected out-of-scope UEFA Conference League records, including records without verifiable quotes. This change prefilters the queue to approved scopes and valid quote shapes. Migration 039 is now applied on development only: the ledger contains one 039 row, the verifier has SELECT but no INSERT/UPDATE/DELETE/TRUNCATE access to scopes, and the six approved scope rows and 69 provisional observations are unchanged. The Worker code is not deployed yet; deploy after review and verify at least one real attestation. Production remains untouched.
