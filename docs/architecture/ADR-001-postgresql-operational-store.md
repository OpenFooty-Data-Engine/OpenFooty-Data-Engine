# ADR-001: Separate PostgreSQL operational store

- **Status:** Accepted architectural direction; provider and live database provisioning pending
- **Date:** 2026-11-23
- **Scope:** OpenFooty-Data-Engine only

## Context

The Dropbox report-backup workflow was difficult to configure and its first token exchange failed with an expired authorization code. The attempted backup did not upload any files. Dropbox is therefore not the storage dependency for this project.

OpenFooty must remain independent of the football prediction application and its CockroachDB. The project guidelines also establish versioned CSV datasets as the portable canonical data layer and prohibit frequent generated-data commits to source control.

## Decision

Use a **dedicated PostgreSQL database** as an operational and reporting store for OpenFooty. Keep canonical football datasets in their existing CSV format and preserve their current validation, quarantine, promotion and provenance rules.

The implementation must be provider-neutral. Any PostgreSQL-compatible managed host may be used after its free-tier limits, region, backup policy, retention, and terms have been checked. No provider, paid plan, account, or database instance is selected or provisioned by this decision.

The database is not the prediction application's database. No cross-project credentials, schemas, or tables may be shared.

## Data boundary

The first database release may persist:

- collection-run identity, timestamps, status and commit/workflow references;
- per-step/source execution status, counts, warnings and sanitized error summaries;
- generated JSON and Markdown diagnostic/report documents;
- dataset/report manifests, schema versions, SHA-256 hashes and artifact references;
- backup/export events, timestamps, object/file references, byte counts and verification status;
- database schema migration history.

The first release must **not**:

- move canonical fixtures, results, teams, standings or statistics out of CSV;
- promote quarantined observations or change source qualification states;
- store credentials, API keys, access tokens, or unredacted connection strings;
- copy raw provider payloads into the database merely for convenience;
- bypass provider-specific retention, licensing, attribution or redistribution restrictions;
- authorize prediction, model training, public API access or downstream integration.

If a report includes provider-derived details, existing source-specific rights and access controls continue to apply. Store only the minimum report content permitted by those rules.

## Initial logical schema

Use a dedicated schema named `openfooty_ops` and migrations tracked in the repository.

| Table | Purpose |
|---|---|
| `schema_migrations` | Applied migration identifiers and checksums |
| `collection_runs` | One row per workflow/CLI run, with status and immutable run identity |
| `collection_run_steps` | Attempted, skipped, succeeded, failed, cancelled and not-run step outcomes |
| `report_documents` | Versioned JSON/Markdown report bodies, schema version and content hash |
| `dataset_manifests` | CSV dataset names, schema versions, row counts, hashes and artifact references; not the CSV rows themselves |
| `backup_events` | Export/backup attempts, destination reference, size, hash and verification outcome |

Use UTC timestamps, stable identifiers, foreign keys, uniqueness constraints and indexes for run date/status and report type/date. Run/report records must be idempotent on their stable workflow/run keys. Preserve historical reports; do not overwrite an existing report identity with different content.

## Security and operations

- Connect only through a GitHub Actions secret named `OPENFOOTY_DATABASE_URL`; never print it or include it in artifacts.
- Require TLS for remote connections and use a dedicated database role with only the schema/table privileges required by the workflow.
- Use parameterized SQL, bounded connection timeouts and bounded retries for transient connection failures.
- Do not make database availability a reason to skip or corrupt CSV collection. A failed database write must be reported distinctly; existing CSV artifacts and workflow diagnostics must still be retained.
- Add schema migrations and tests before enabling any scheduled writes.
- Do not run destructive migrations automatically. Migrations are additive by default and must preserve existing records.
- Define retention and backup policy only after the chosen host's actual capabilities and limits are verified.

## Rollout gates

1. Select a PostgreSQL host only after checking its current no-cost tier, storage/compute limits, region availability, sleeping/connection limits, backups and terms.
2. Create a dedicated database and least-privilege role outside the prediction app.
3. Add the connection string as the repository Actions secret `OPENFOOTY_DATABASE_URL`; never paste it into chat or commit it.
4. Implement migrations, repository interfaces, sanitized run/report persistence and offline tests.
5. Verify connectivity with a non-sensitive schema-version query and a synthetic test run.
6. Verify idempotent retry, partial/cancelled run handling, report hash round-trip, and database outage behavior.
7. Enable scheduled persistence only after CI and the synthetic integration test pass.

Until all rollout gates pass, CSV and GitHub Actions artifacts remain the operational fallback. The database integration must be reported as pending, not complete.
