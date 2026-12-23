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

## Development environment (2026-12-23)

The following development-only prerequisites have already been provisioned:

- Neon project `red-pond-93820022`, branch `rebuild-schema-dev`, database `openfooty`.
- Migrations 036, 037 and 038 are applied on that development branch.
- Dedicated login role `openfooty_evidence_verifier`.
- Cloudflare Hyperdrive `openfooty-neon-verifier-dev` (ID `f4921ea3366e4777930a10737d81d99e`), using the verifier role, TLS required, caching disabled, and a five-connection limit.
- `wrangler.toml` binds this Hyperdrive as `VERIFIER_DB`.

The verifier role has only the required schema usage, SELECT access to its eight evidence/staging tables, and EXECUTE access to the four verifier functions. It has no direct write privileges on canonical or staging tables, no staging-function execution, and no owner membership. These permissions must be rechecked after any privilege migration.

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

The development database role, Hyperdrive and Cron configuration are prepared. The Worker has not yet been deployed; the deployment workflow must pass before the schedule becomes active.
