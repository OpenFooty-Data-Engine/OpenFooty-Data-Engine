# OpenFooty Backup & Export Runbook

**Phase 1 remediation — Backup/export capability (Part B of the remediation).**

- **Status:** Executable package; **no export has been run against production
  and none will run without explicit operator approval.**
- **Owner:** operator (credentials are never committed; the app and the engine
  never hold them).

## 1. Why this exists

Layerbase Free provides **no scheduled backups** — only a manual snapshot slot.
`openfooty` (operational) and `openfooty_historical` (historical) therefore have
**no recoverable copy outside the database instance**. This package closes that
gap with an operator-run, free-storage-compatible export pipeline.

## 2. What the package does

| Script | Purpose |
| --- | --- |
| `scripts/backup/backup_databases.py` | One `pg_dump` (custom format) per database — a **consistent on-disk snapshot** — plus a **sha256** sidecar, a **metadata JSON manifest**, a curated per-table row-count baseline, and retention pruning (default keep 7). Self-verifies each checksum after writing. |
| `scripts/backup/manifest_verify.py` | Recommutes every artifact checksum from the manifest (detects corruption/truncation). |
| `scripts/backup/restore_verify.py` | Restores a dump into an explicitly supplied **scratch** database, then compares curated counts and the relation count against the recorded baseline → **PASS/FAIL**. The scratch target is only dropped when `--drop-scratch` is passed. |

Requires the PostgreSQL client tools (`pg_dump`, `pg_restore`) and `psycopg`.
**Version compatibility:** use a client whose major version is **≤ the server's**
(Layerbase canonical is PostgreSQL 19). A newer `pg_dump`/`pg_restore` writes a
`SET transaction_timeout = 0` preamble that older servers reject; `restore_verify`
prints a friendly warning in that case.

## 3. Free-storage-compatible strategy

- `pg_dump --format=custom` compresses by default (several-fold smaller than the
  live DB — e.g. a ~430 MB DB exports to a small fraction of that), so a week of
  full dumps fits comfortably in a free object-store tier.
- Strategy: **full dumps on a schedule (e.g. daily), keep 7, verify with
  `manifest_verify`**, store in any free object storage / long-lived file store
  that is **outside the database instance** (the whole point is independence
  from Layerbase Free).
- The farm never touches the live database: `pg_dump` is a consistent read-only
  snapshot, so even running it daily does not wake or block anything.

## 4. Operator commands (example; NOT executed here)

```bash
# one-time
sudo apt-get install -y postgresql-client   # provides pg_dump / pg_restore

# export ALL databases (operator supplies the URLs from their secret store).
# --prediction-database-url is optional: omit it until the Prediction Lab
# store exists (the target is skipped entirely when absent).
python3 scripts/backup/backup_databases.py \
  --output-dir /secure/backups/openfooty \
  --operational-database-url "$OPENFOOTY_CANONICAL_DATABASE_URL" \
  --historical-database-url "...openfooty_historical..." \
  --prediction-database-url "...openfooty_prediction..."

# verify the manifest checksums anytime (e.g. in a monthly retention job)
python3 scripts/backup/manifest_verify.py --manifest .../manifest.json --backup-dir /secure/backups/openfooty

# restore + verify into a scratch database
createdb -h <scratch-host> ... restore_scratch   # operator-created scratch DB
python3 scripts/backup/restore_verify.py \
  --dump .../openfooty_operational.<stamp>.dump \
  --target-url postgresql://...@<scratch-host>/restore_scratch \
  --manifest .../manifest.json
```

`restore_verify.py` proves restorability (counts + relation count match). It
never targets `openfooty`/`openfooty_historical`; pass it a scratch database.

## 5. Export metadata schema (manifest.json)

```json
{
  "schema_version": 1,
  "generated_at_utc": "…",
  "databases": {
    "openfooty_operational": {
      "database": "openfooty_operational",
      "schema": "openfooty",
      "format": "custom",
      "exported_at_utc": "…",
      "pg_server_version": "19.0",
      "relation_count": 49,
      "curated_table_counts": {"fixtures": 11942, "fixture_results": …},
      "artifact": {"filename": "openfooty_operational.<stamp>.dump",
                   "size_bytes": …, "sha256": "…"}
    },
    "openfooty_historical": { "…": "…" }
  }
}
```

## 6. Restoration instructions (worst case)

1. Provision a fresh PostgreSQL/emptive Layerbase database (any name ≠ the live
   database, or the official preview/restore path the operator prefers).
2. `pg_restore --no-owner --no-privileges --schema openfooty --dbname <scratch> <dump>`
   (or `--create` to restore into a database of the dump's name).
3. Set `search_path`/role expectations identical to live (owner postgres).
4. Run `restore_verify.py` against the scratch database and require `VERIFY PASS`.
5. Cut over read-only consumers (`OPENFOOTY_APP_READONLY_DATABASE_URL`,
   `OPENFOOTY_PREDICTION_DATABASE_URL`) to the restored database **only after**
   role/ACL steps in `ROLE_AND_PERMISSIONS_SPEC.md` are reproduced on it.

## 7. Safety rules observed

- **Nothing in this package connects to or mutates production** by itself; the
  operator directs it. The scripts log host/database and refuse to run with no
  database selected.
- Credentials come from the environment/CLI only; **no secrets are committed**.
- `restore_verify` validates against the recorded baseline instead of trusting
  the dump's self-consistency.
- This package is an **operator-approved** step (approval list item E-17).