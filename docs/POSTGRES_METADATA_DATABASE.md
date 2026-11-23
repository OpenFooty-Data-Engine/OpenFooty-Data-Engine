# OpenFooty PostgreSQL operational metadata store

## Decision and boundaries

OpenFooty uses a separate PostgreSQL-compatible database for operational metadata. It is not shared with the football prediction application or its CockroachDB instance.

The existing CSV repository remains the canonical, portable store for competitions, seasons, teams, fixtures, results, standings, statistics, and source observations. This first database milestone does not migrate, delete, rewrite, or promote any CSV data.

The database stores:
- collection-run summaries and source/metric counters;
- JSON diagnostic and coverage reports, with deterministic SHA-256 hashes;
- backup archive locations, sizes, manifests, and integrity hashes.

It does not store raw provider payloads, full CSV datasets, or backup archive bytes. Those remain in their existing file/artifact locations. A metadata row is not proof that a backup can be restored; restore verification remains a separate acceptance test.

## Provider choice

The implementation targets standard PostgreSQL and uses psycopg 3. It is provider-neutral, so a separate free-tier PostgreSQL project can be selected later. No database account, paid plan, database, or secret is created by this code change.

Do not reuse the prediction app's CockroachDB URL. Create a dedicated database/project for OpenFooty and store its connection string only as the GitHub Actions secret OPENFOOTY_DATABASE_URL (and as a local environment variable when running locally). Never commit or paste the URL into issues, pull requests, or source files.

## Install and initialize

Install the optional database dependency:

    pip install -e ".[database]"

Set OPENFOOTY_DATABASE_URL in the environment, then initialize the schema:

    python -c "from openfooty.metadata_db import initialize_database; initialize_database()"

Check connectivity:

    python -c "from openfooty.metadata_db import check_database; print(check_database())"

The migration is migrations/001_operational_metadata.sql. It is safe to run repeatedly because tables and indexes use IF NOT EXISTS.

## Python API

- record_collection_run(...) upserts one run summary by UUID.
- record_diagnostic_report(...) appends a JSON report and returns its report UUID.
- record_backup_archive(...) appends an archive metadata row after validating the SHA-256 and byte size.
- payload_sha256(...) calculates a stable hash of JSON report content.

These functions require the optional database extra and a configured connection URL. They do not silently fall back to a different database.

## Dropbox retirement

The Dropbox scheduled/manual workflows are removed in this change so they cannot keep attempting uploads. Existing Dropbox folders and credentials are not modified by GitHub code. After this pull request is merged, manually remove these repository Actions secrets if they still exist:

- DROPBOX_APP_KEY
- DROPBOX_APP_SECRET
- DROPBOX_AUTH_CODE
- DROPBOX_REFRESH_TOKEN

Do not remove any unrelated secrets.

## Rollout sequence

1. Merge the implementation after CI passes.
2. Choose and create a separate PostgreSQL provider/project with a free plan, checking its current limits before creating it.
3. Add OPENFOOTY_DATABASE_URL as a repository Actions secret.
4. Initialize the schema and run a database connectivity check.
5. Wire collection/report workflows to write operational metadata.
6. Verify report retrieval and backup restore before relying on the database operationally.

Current state: database adapter and schema are implemented in code; live database provisioning, connectivity, workflow integration, and restore testing are not yet complete.
