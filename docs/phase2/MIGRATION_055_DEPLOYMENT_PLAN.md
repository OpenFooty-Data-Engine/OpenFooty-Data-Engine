# Migration 055 deployment plan — enforce one accepted result per fixture

Phase 2 / WS4-A. This is the deployment package; nothing here runs against
live data by itself.

> **Status: APPLIED (2027-01-01 19:49:20Z).** The operator approved the window and
> the index is live; see §9 for the ledger row and the post-deployment results.
> This document is kept as the deployment/rollback record. §3's readiness gate
> now refuses by design (index present, 055 recorded).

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

## 9. Deployment record

Applied to the canonical Layerbase database (`openfooty`, direct endpoint)
without a maintenance incident: the build takes a `SHARE UPDATE EXCLUSIVE` lock
on `openfooty.fixture_results` for well under a second (partial index over
9,029 predicate rows, 296 kB).

| Item | Value |
| --- | --- |
| Ledger row (`openfooty.schema_migrations`) | `version='055'`, description `Prevent duplicate accepted results per fixture (partial unique index)`, `applied_at = 2027-01-01 19:49:20.788410+00` |
| Index | `openfooty.fixture_results_one_accepted_idx`, `indisvalid = indisready = indislive = true` |
| Definition | `CREATE UNIQUE INDEX fixture_results_one_accepted_idx ON openfooty.fixture_results USING btree (fixture_id) WHERE ((status = 'accepted'::text) AND (superseded_at IS NULL))` |
| Predicate rows / duplicate rows | 9,029 / 0 |
| Ledger size | 42 rows (055 no longer the recorded gap) |

Post-deployment checks (§6), re-run 2027-01-02 against the live database; every
write happened inside a transaction that was rolled back, so no row changed:

1. **Index present** — one row in `pg_indexes` for
   `openfooty.fixture_results_one_accepted_idx`, valid, ready and live.
2. **Index used** — `EXPLAIN (COSTS OFF) SELECT * FROM openfooty.fixture_results
   WHERE fixture_id = $1 AND status='accepted' AND superseded_at IS NULL`
   → `Index Scan using fixture_results_one_accepted_idx`.
3. **Invariant enforced** — inserting a second `accepted`, non-superseded row for
   a fixture that already has one raises `unique_violation` naming
   `fixture_results_one_accepted_idx` (the exact constraint, not a neighbouring
   key).
4. **No duplicates** — grouped `count(*) > 1` over accepted, non-superseded rows
   returns 0; accepted non-superseded total unchanged at 9,029 after the
   rolled-back tests.
5. **Supersession unaffected** — both an inserted *superseded* copy and a
   `supersede-then-insert` cycle (set `superseded_at = now()` on the live
   accepted row, then insert a fresh accepted row) succeed inside the rolled-back
   transaction, leaving one accepted, non-superseded row for the fixture.

Readiness gate after deployment: `scripts/deploy/check_migration_055_readiness.py`
reports `3 passed, 2 failed` — `index absent: the partial unique index already
exists` and `ledger ready: 055 is already recorded in the ledger`. That is the
gate correctly refusing a second application; the remaining checks
(`no duplicate accepted`, `columns present`, `DDL matches`) still pass, so the
committed DDL and the live index continue to agree.

Rollback remains §7: `DROP INDEX openfooty.fixture_results_one_accepted_idx;`
(catalogue-only, no data change).
