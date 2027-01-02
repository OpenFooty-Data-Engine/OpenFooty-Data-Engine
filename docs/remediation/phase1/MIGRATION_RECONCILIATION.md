# Migration History Reconciliation

> **Status update (2027-01-02):** 055 has since been applied with operator
> approval — ledger row `055` recorded 2027-01-01 19:49:20Z, index
> `fixture_results_one_accepted_idx` live and valid, post-deployment checks
> passed. See `docs/phase2/MIGRATION_055_DEPLOYMENT_PLAN.md` §9. Everything
> below describes the 2026-12-31 read-only investigation and is unchanged as a
> historical record.

- **Status:** Read-only investigation. **No live migration was applied or
  reverted; migration 055 stays unapplied.**
- **Date:** 2026-12-31 (read-only Layerbase inspection + repo audit at
  `origin/main` b4c1e96).

## 1. Scope

Inspect migrations **053, 054, 055, 059** (plus the surrounding 021-056 family),
reconcile the live migration ledger (`openfooty.schema_migrations`) with the
actual schema, and determine whether missing numbers are intentional, skipped,
or an incomplete deployment.

## 2. Live ledger vs repository migrations directory

Live ledger (`OPENFOOTY` database, `openfooty.schema_migrations`): versions
**002–033, 047, 050, 051, 052, 056, 057, 058, 059** (all recorded on
2026-12-25 during the Layerbase clean-slate build; leading `001` bootstraps the
ledger table itself).

Repository `migrations/` on `origin/main`: files **001–020, 031–033, 035–055**
(with **two files sharing version 052**), i.e. no 021–030, no 034, no 056–059.

| Version | File in repo main | In live ledger | Objects in live schema | Classification |
| --- | --- | --- | --- | --- |
| 021–030 | ❌ | ✅ | ✅ (e.g. `canonical_change_log`, `team_identity_merges`) | Applied + recorded; **source files missing from repo main** (present in git history) |
| 031–033 | ✅ | ✅ | ✅ | Applied + recorded |
| 034 | ❌ | ❌ | — | Number intentionally unused |
| 035–046 | ✅ | ❌ | ✅ (e.g. `ingestion_batches`, `evidence_fetch_retry_state`, `verify_team_statistic_candidate_group`) | **Applied without ledger recording** (schema/ledger drift) |
| 047 | ✅ | ✅ | ✅ | Applied + recorded |
| 048, 049 | ✅ | ❌ | ✅ (objects present) | Applied without ledger recording |
| 050, 051, 052 | ✅ | ✅ | ✅ | Applied + recorded (052 counted once despite two files) |
| 053 | ✅ | ❌ | `valid_at` column exists; UPDATE not provable post-hoc | Unrecorded; structural effect present |
| 054 | ✅ | ❌ | ✅ (`get_worker_discovery_team_ids(uuid[])`, `promote_ingestion_batch(uuid)` exist) | Applied without ledger recording |
| 055 | ✅ | ❌ | ❌ **partial index absent** | **Genuinely NOT applied** *(as of 2026-12-31; applied 2027-01-01 — §9 of the phase 2 deployment plan)* |
| 056–059 | ❌ | ✅ | ✅ (`canonical_entity_keys`, `historical_payload_manifest`, `historical_copy_exclusion`, …) | Applied + recorded; **source files missing from repo main** (present in git history, e.g. commits `b27c0fb`, `79a3544`, `bec82c6`) |

## 3. The specific migrations

### 053 — `worker_result_valid_time.sql`
`UPDATE openfooty.fixture_results` to set `valid_at` to the fixture kickoff for
single-worker-population evidence. Not in the ledger; the `valid_at` column
exists (applied by the earliest schema). Because 053 is a one-time data
correction with its own recorder, we cannot confirm post-hoc whether the UPDATE
executed; the live distribution of worker-result `valid_at` should be checked
in an owner-approved window.

### 054 — `worker_team_statistics.sql`
Creates `openfooty.get_worker_discovery_team_ids(uuid[])` and (re)declares
`openfooty.promote_ingestion_batch(uuid)`. Both functions **exist live**, so the
SQL was effectively applied even though the ledger has no 054 entry — typical of
the build applying objects without recording the self-record step.

### 055 — `prevent_duplicate_accepted_results.sql` (kept unapplied per instruction)
Verified definition:

```sql
CREATE UNIQUE INDEX IF NOT EXISTS fixture_results_one_accepted_idx
  ON openfooty.fixture_results (fixture_id)
  WHERE status = 'accepted' AND superseded_at IS NULL;
```

Live: the index is **absent**; duplicate accepted non-superseded rows are **0**
today; supersession (6,443 superseded rows) is outside the partial predicate;
the table is small (~3.4 MB, ~17k rows, 9,029 predicate rows). Approved apply is
safe in a maintenance window (or `CONCURRENTLY` out of a transaction); rollback
= `DROP INDEX fixture_results_one_accepted_idx`.

### 059 — `copy_exclusions.sql`
Recorded and applied (the `openfooty.historical_copy_exclusion` table exists).
The SQL file is not in `origin/main/migrations/`; it is retrievable from git
history (commit `bec82c6`) — a repository completeness gap to close (upstream
the missing files), not a live-schema problem.

## 4. Conclusion

- **Missing numbers are a mix, not a single cause:**
  1. `021–030`, `056–059` — **recorded and applied**, but their SQL files are
     not present in `origin/main/migrations/`; restore them from git history.
  2. `034` — intentionally unused.
  3. `035–046`, `048, 049, 054` — **applied without ledger recording**
     (live schema has the objects; `openfooty.schema_migrations` under-records).
  4. `053` — likely applied (schema effect present) but the data-correction
     statement cannot be confirmed post-hoc.
  5. `055` — **genuinely not applied** (index absent) → stays pending per the
     owner instruction.
  6. `052` — two repo files share one version number (name collision); the
     ledger records a single 052 (last-write-wins description).
- **The ledger is not a reliable migration inventory for 035–054.** The schema
  is the authority and is coherent. In an owner-approved window, normalise the
  ledger (insert the missing applied versions with evidence timestamps, or
  rebuild it from a manifest) and add the missing SQL files back to the repo.
- **Deployment state:** not an incomplete deployment of 055; 055 was
  deliberately deferred.



## 6. Final review confirmation (2026-12-31, read-only, second pass)

Live ledger on Layerbase `openfooty` (window ≥ 020): **020–033, 047, 050–052,
056–059**; **055 absent** (index `fixture_results_one_accepted_idx` still absent,
8,964 predicate rows). Reconfirmed applied-without-ledger families remain
035–046, 048, 049, 053, 054 (objects exist in schema). No blind re-creation is
proposed anywhere.

### Duplicate version 052 — resolved

Two files share version **052** on `origin/main`:

| File | Creates (live object confirmed) |
| --- | --- |
| `052_idempotent_evidence_staging.sql` | `openfooty.stage_ai_ingestion_batch(uuid, jsonb)` — ledger describes this one |
| `052_worker_result_basis_verification.sql` | `openfooty.verify_worker_discovery_batch(uuid)` |

Both functions exist live, so **both 05× scripts were applied**, but the ledger's
single `052` row (description "Reuse existing evidence records for idempotent
repeated ingestion") only records the first. The second script's effect is an
**applied-but-unledgered** entry under a collided version.

Recommended owner-approved action (no re-run, no live change now):
1. Rename the second file to `052b_worker_result_basis_verification.sql` so the
   file→version mapping is unique (operational DB is untouched; the file is only
   a repository label).
2. In the existing ledger-normalisation window, insert a `052b` row recording
   that `verify_worker_discovery_batch` was applied (evidence: the function's
   existence and the build timestamp), **without re-running the SQL**.
3. Do **not** renumber or re-apply 021–030 or 053/054; their files/evidence are
   preserved as documented in §4.

At the time of this investigation migration 055 was verified-unapplied and
pending operator approval (apply in maintenance window or `CONCURRENTLY`;
rollback = `DROP INDEX`). It was applied 2027-01-01 with that approval.

## 5. Recommendation

1. Restore migration SQL 021–030 and 056–059 from git history into `migrations/`
   (docs completeness; does not touch live data).
2. Owner-approve a ledger normalisation window that records 035–049, 053, 054
   against the live schema (read-only evidence gathering first).
3. ~~Keep 055 unapplied until the operator approves the maintenance-window
   apply~~ — approved and applied 2027-01-01 (`MIGRATION_055_DEPLOYMENT_PLAN.md`
   §9). Rollback remains `DROP INDEX openfooty.fixture_results_one_accepted_idx;`.