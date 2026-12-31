# Migration 055 deployment plan — enforce one accepted result per fixture

Phase 2 / WS4-A. **055 must remain unapplied until the operator approves a
maintenance window.** This is the deployment package; nothing here runs against
live data by itself.

## 1. What it does

```sql
CREATE UNIQUE INDEX IF NOT EXISTS fixture_results_one_accepted_idx
  ON openfooty.fixture_results (fixture_id)
  WHERE status = 'accepted' AND superseded_at IS NULL;
```

Enforces "at most one accepted, non-superseded result per fixture" atomically.
Superseded rows fall outside the partial predicate, so result lifecycle
(supersede_fixture_result) is unaffected.

## 2. Verification against the actual table (live, read-only, 2026-12-31)

- Columns `fixture_id uuid`, `status text`, `superseded_at timestamptz` all
  exist on `openfooty.fixture_results` → predicate is valid.
- **Duplicate accepted, non-superseded rows: 0.**
- Predicate rows today: 9,029.
- Table size: ~3.4 MB / ~17k rows → partial index build expected **sub-second**
  on the predicate subset.

## 3. Pre-deployment duplicate checks (operator runs on the canonical DB)

`scripts/deploy/check_migration_055_readiness.py` performs all of the below
read-only and prints PASS/FAIL:

1. index `fixture_results_one_accepted_idx` is **absent** (must be absent to
   deploy);
2. the latest ledger version < `055` (deployment recorded after apply);
3. no duplicated accepted, non-superseded rows (the invariant precondition);
4. the required columns exist;
5. the committed DDL matches the file (drift guard).

## 4. Locking analysis

- `CREATE INDEX` (non-concurrent) takes a `SHARE UPDATE EXCLUSIVE` lock on the
  table for the duration of the build — it blocks concurrent
  `INSERT`/`UPDATE`/`DELETE` on `fixture_results` but allows reads. With ~9k
  predicate rows the window is sub-second, so this is the simple choice inside a
  single synchronous migration statement.
- If a zero-lock window is ever required, use `CREATE INDEX CONCURRENTLY` —
  but that **cannot run inside a transaction** (migration files are
  transactional) and must be executed as a standalone statement by the
  operator. Given the measured size, ordinary `CREATE UNIQUE INDEX` is
  recommended.
- The migration file already wraps in `BEGIN; … COMMIT;`.

## 5. Deployment steps (operator)

1. Run the readiness checker from §3; require all PASS.
2. Schedule the window (quiet ingestion/worker period; no active batch
   promotion).
3. Apply **only** `migrations/055_prevent_duplicate_accepted_results.sql`
   (psql, `ON_ERROR_STOP=1`).
4. Record the ledger row (the file does not self-record).
5. Run post-deployment checks (§6).

## 6. Post-deployment tests

1. `SELECT indexname FROM pg_indexes WHERE schemaname='openfooty' AND
   tablename='fixture_results' AND indexname='fixture_results_one_accepted_idx';`
   → 1 row.
2. `EXPLAIN SELECT ... FROM openfooty.fixture_results WHERE fixture_id=$1 AND
   status='accepted'` → index scan (proves the partial index is used).
3. Invariant enforcement: as the owner, insert a second `accepted` row for a
   fixture using a test transaction and **roll back**; expect
   `unique_violation`. (Never commit.)
4. `SELECT count(*) FROM openfooty.fixture_results WHERE status='accepted' AND
   superseded_at IS NULL GROUP BY fixture_id HAVING count(*)>1;` → 0.
5. Supersession still allowed: `UPDATE ... SET superseded_at=now()` on an
   accepted row (inside a rolled-back test transaction) does not violate the
   partial index.

## 7. Rollback

```sql
DROP INDEX openfooty.fixture_results_one_accepted_idx;
```

Instant (catalogue-only metadata operation), no data change. The invariant then
depends on the reconciliation guarantee + `pipeline_stage` DML discipline again,
which is the pre-055 state. Record the rollback in the ledger (e.g. a
`rollback` note) if the operator deems it useful.

## 8. Co-located note

The app must never insert into `openfooty.fixture_results` (WS1/WS2 guarantee);
only the ingestion/promotion roles write it. 055 protects against a promotion
race, not against the app — the WS1 REVOKE already keeps the app out.