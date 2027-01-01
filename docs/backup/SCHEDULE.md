# PostgreSQL database backup — schedule

This schedule drives `scripts/backup/backup_databases.py` (see
`docs/backup/BACKUP_RUNBOOK.md`).

## Cadence

| Cadence | Scope | Retention |
| --- | --- | --- |
| Daily 02:00 UTC | `openfooty` (operational) + `openfooty_historical` | 90-day GitHub Actions artifacts, `keep 7` in the pipeline |
| Daily 02:00 UTC (when provisioned) | `openfooty_prediction` (Prediction Lab store) — target activates once the `OPENFOOTY_PREDICTION_DATABASE_URL` secret is set | 90-day GitHub Actions artifacts, `keep 7` |

The prediction target is a no-op until the separate Prediction Lab store exists
and `OPENFOOTY_PREDICTION_DATABASE_URL` is configured; the backup step then
dumps all three databases into one manifest.

The trigger is `.github/workflows/database-backup.yml` (cron + manual
`workflow_dispatch`). Each completed run downloads a `database-backup`
artifact containing the custom-format dumps, per-dump SHA-256 sidecars, a
`manifest.json`, and `run.log`. `manifest_verify.py` runs inside the same job,
so a corrupted or truncated artifact already fails the workflow.

## Secrets

The job reads both database URLs from Actions secrets — never from files:

- `OPENFOOTY_OPERATIONAL_DATABASE_URL`
- `OPENFOOTY_HISTORICAL_DATABASE_URL`

## Verification / recovery

1. Download the latest `database-backup` artifact for the run.
2. `sha256sum -c` per sidecar, or
   `python3 scripts/backup/manifest_verify.py --manifest manifest.json --backup-dir .`
3. Restore into a scratch database and verify the baseline
   (`python3 scripts/backup/restore_verify.py`), per the runbook section 6.

## Data-rights boundary

The dumps are stored as GitHub Actions artifacts on this **private**
repository (repo-member access only). They are **not** published to public or
third-party storage; the Dropbox backup allowlist (reports/diagnostics only)
does not include database dumps.