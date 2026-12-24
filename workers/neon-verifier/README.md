# OpenFooty source evidence verifier Worker

This Worker is a scheduled, fail-closed verifier for staged team-statistic observations. It is not the ingestion API and has no public action endpoint.

## Runtime behavior

- Cron cadence: every 15 minutes.
- Maximum new observations examined per run: 20.
- Maximum candidate groups processed per run: 40 total, including new and retried groups.
- Maximum fetched response size: 1 MB.
- Only HTTPS URLs under the registered source host and base path are fetched. Credentials, IP literals, localhost/.local hosts and non-standard ports are rejected.
- The bounded queue includes only observations covered by an approved source/competition/season/metric scope and carrying a 12–4,000 character quote.
- Candidate numbers must match a complete numeric token in the quote. A candidate value of `1` cannot be supported by `10` or `1.5`.
- Numeric HTML entities and Unicode whitespace are normalized consistently by the Worker and database attestation.
- Redirects, unsupported content types, invalid quotes and candidate values not present as exact numeric tokens are rejected.
- A successful fetch is recorded by the database-owned immutable attestation function.
- Fetch failures use database-backed exponential backoff (15 minutes initially, up to 24 hours).
- Incomplete, eligible and quarantined groups are retried no more frequently than every six hours. Retry selection rotates by last verification time and does not silently expire groups after 14 days.
- The Worker never writes canonical rows directly. It calls the restricted database functions to attest, register, verify and promote.

## Development environment

- Neon project `red-pond-93820022`, branch `rebuild-schema-dev`, database `openfooty`.
- Migrations 036–042 are applied on the development branch.
- Migration 043 adds exact numeric-token matching and aligns the maximum retry backoff with the documented 24-hour ceiling.
- This Worker version checks for migration 043 and its helper function before processing any observations. Apply migration 043 to DEV before expecting this version to process the queue.
- Dedicated login role: `openfooty_evidence_verifier`.
- Cloudflare Hyperdrive `openfooty-neon-verifier-dev` (ID `f4921ea3366e4777930a10737d81d99e`) uses the verifier role, with caching disabled.
- `wrangler.toml` binds this Hyperdrive as `VERIFIER_DB`.

The verifier role has schema usage, read-only access to evidence/staging and authority-scope tables, and EXECUTE access to the verifier functions. It has no direct write privileges on canonical, staging or scope tables, no staging-function execution, and no owner membership. These permissions must be rechecked after any privilege migration.

## Source authority

Approval is separate from fetching and verification. The database currently contains explicitly approved scopes for Championship 2026–27 and selected metrics from approved source lineages. These approvals do not authorize other competitions, seasons, metrics or sources. The Worker cannot create, approve or widen a source scope. All other candidates remain subject to the database's fail-closed promotion checks.

## Deployment and operation

- The Worker is deployed only through `.github/workflows/deploy-neon-source-verifier-worker.yml`, using the `openfooty-dev` environment.
- Deployment runs Worker tests and Wrangler bundle validation before publishing.
- Verify the deployed script version and Cron schedule in Cloudflare, then inspect an actual scheduled invocation and its summary logs before treating the Worker as operational.
- The configured schedule is every 15 minutes.
- No production database, role, Hyperdrive, Worker or schedule is configured by this development deployment.
- Production must use a separate least-privilege role and Hyperdrive, with explicit owner approval.

## Operational evidence

A previous DEV run successfully attested and promoted two team-statistic candidate groups after two independent authorized source lineages agreed. This proves that one narrow team-statistic path works; it does not establish general readiness for all metrics, competitions or ingestion perimeters. Continue checking actual attestation, registration and canonical promotion counts separately.
