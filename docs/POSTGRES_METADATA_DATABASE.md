# OpenFooty PostgreSQL operational metadata store

## Decision and boundaries

OpenFooty uses a separate PostgreSQL-compatible database for operational metadata. It is not shared with the football prediction application or its CockroachDB instance.

The existing CSV repository remains the canonical, portable store for competitions, seasons, teams, fixtures, results, standings, statistics, and source observations. This database stores collection-run summaries, JSON diagnostic reports and backup archive metadata only. It does not store raw provider payloads, full CSV datasets, or backup archive bytes.

A metadata row is not proof that a backup can be restored; restore verification remains a separate acceptance test.

## Provider and credentials

The implementation targets standard PostgreSQL and uses psycopg 3. The dedicated Neon project is `openfooty-data-engine`; the database is `openfooty`. Configure its pooled connection string only as the GitHub Actions repository secret `OPENFOOTY_DATABASE_URL`. Never commit or paste the URL into issues, pull requests, or source files. Do not reuse the prediction app's CockroachDB URL.

## Schema

The versioned migration is `migrations/001_operational_metadata.sql` and creates:

- `collection_runs`: run status, timestamps, source controls and summary metrics;
- `diagnostic_reports`: JSON report payloads, deterministic payload hashes and optional source URIs;
- `backup_archives`: archive locations, sizes, manifests and integrity hashes.

## Local use

Install the optional database dependency:

    pip install -e ".[database]"

Set `OPENFOOTY_DATABASE_URL` in the environment, then initialize/check the schema:

    python -c "from openfooty.metadata_db import initialize_database; initialize_database()"
    python -c "from openfooty.metadata_db import check_database; print(check_database())"

## Automated collection-report synchronisation

The `Sync Operational Metadata` GitHub Actions workflow runs after `Collect Football Data` completes. It downloads the source run's `openfooty-csv-<run_id>` Actions artifact, extracts and validates the machine-readable JSON run report, then writes:

1. one collection-run summary to `collection_runs`;
2. the full JSON diagnostics manifest and SHA-256 to `diagnostic_reports`.

The run UUID is deterministic per GitHub run ID and attempt, so retrying the same workflow event upserts the same collection-run record. The report itself is append-only. The workflow can also be run manually with a completed collection run ID. It uses the source run's Actions artifact rather than relying on a separate diagnostics branch.

This is metadata-only. It does not call football providers, change source switches, modify canonical CSV datasets, or promote observations.

## Python API

- `record_collection_run(...)` upserts one run summary by UUID.
- `record_diagnostic_report(...)` appends a JSON report and returns its report UUID.
- `record_backup_archive(...)` appends archive metadata after validating the SHA-256 and byte size.
- `payload_sha256(...)` calculates a stable hash of JSON report content.

These functions require the optional database extra and a configured connection URL. They do not silently fall back to another database.

## Dropbox retirement

The Dropbox scheduled/manual workflows were removed in PR #484. Existing Dropbox folders and credentials are not modified by GitHub code. Remove obsolete Dropbox Actions secrets manually only if they still exist; do not remove unrelated secrets.

## Remaining acceptance work

- Confirm the first post-merge metadata-sync workflow succeeds against Neon.
- Verify collection-run and diagnostic-report rows exist for that run.
- Verify backup archive registration and an actual backup restore separately before relying on the database operationally.
