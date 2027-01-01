# Role and Permission Specification — least-privilege DB access

- **Status:** Proposed design + verification procedure. **Nothing has been
  created or changed on the live database.**
- **Evidence:** read-only Layerbase inspection 2026-12-31. The canonical DB
  currently has **no `openfooty*` role** (`pg_roles` contains only `postgres`,
  a superuser), and every `v_prediction_*` view ACL is postgres-only.

## 1. Design

Two roles, hierarchy-first:

```sql
-- Group role: describes the read-only contract; never logs in.
CREATE ROLE openfooty_app_readonly NOLOGIN;

-- Login role the application uses. Password is supplied by the operator.
CREATE ROLE openfooty_app_runtime LOGIN
    PASSWORD '<operator-supplied>'   -- never committed to source
    CONNECTION LIMIT 20;             -- hard cap within Layerbase's 20-connection budget

GRANT openfooty_app_readonly TO openfooty_app_runtime;
```

Non-functional guarantees of `openfooty_app_readonly`:

- **No data mutation**: no `INSERT`/`UPDATE`/`DELETE`/`MERGE` granted.
- **No privileged execution**: it cannot `EXECUTE` the writer/verifier
  functions (`promote_ingestion_batch`, `get_worker_discovery_team_ids`,
  team-statistic promotion functions, etc.).
- **No DDL**: no `CREATE`/`ALTER`/`DROP`/`TRUNCATE`; no `USAGE` on objects it
  does not need.
- **No administration**: not superuser, not createrole, not createdb; cannot
  `GRANT`.
- The application additionally forces `read_only` transactions and a bounded
  statement timeout at the connection layer.

## 2. Minimum SELECT grant set (derived from live dependency analysis)

The views execute with invoker privileges, so the role needs `SELECT` on every
relation they transitively reference. Live `pg_depend` enumeration produced the
following set (19 base tables + the 13 nested `v_prediction_*` views):

**Base tables** (all in schema `openfooty`):
`availability_events`, `competition_seasons`, `competitions`,
`evidence_records`, `fixture_player_statistics`, `fixture_results`,
`fixture_schedule_observations`, `fixture_team_statistics`, `fixtures`,
`players`, `sources`, `standing_rows`, `standings_snapshots`,
`statistic_definitions`, `tactical_assessments`, `tactical_dimensions`,
`team_identity_merges`, `team_tactical_profiles`, `teams`.

**Read views**: the 13 `v_prediction_*` views including the nested ones
(`v_prediction_data_readiness[_diagnostics/_evidence]`, etc.).

> No custom function is referenced from the prediction views (live check
> returned none), so no `EXECUTE` grants are needed for the read path.

### Exact DDL to be run by an operator (postgres superuser)

```sql
GRANT USAGE ON SCHEMA openfooty TO openfooty_app_readonly;

GRANT SELECT ON openfooty.availability_events,
     openfooty.competition_seasons, openfooty.competitions,
     openfooty.evidence_records, openfooty.fixture_player_statistics,
     openfooty.fixture_results, openfooty.fixture_schedule_observations,
     openfooty.fixture_team_statistics, openfooty.fixtures, openfooty.players,
     openfooty.sources, openfooty.standing_rows, openfooty.standings_snapshots,
     openfooty.statistic_definitions, openfooty.tactical_assessments,
     openfooty.tactical_dimensions, openfooty.team_identity_merges,
     openfooty.team_tactical_profiles, openfooty.teams
  TO openfooty_app_readonly;

-- All prediction read views (current 13 + newly added ones).
GRANT SELECT ON ALL TABLES IN SCHEMA openfooty
    TO openfooty_app_readonly
  WHERE table_schema = 'openfooty' AND table_name LIKE 'v_prediction\_%'
    -- NOTE: GRANT ... WHERE is valid on a plain GRANT statement in PG 16+.
    -- For PG 14/15 use an explicit GRANT for each v_prediction_* view.
    ;
```

For compatibility with every PostgreSQL version the explicit form is preferred:

```sql
DO $do$
DECLARE r record;
BEGIN
  FOR r IN
    SELECT c.relname
      FROM pg_class c
      JOIN pg_namespace n ON n.oid = c.relnamespace
     WHERE n.nspname = 'openfooty' AND c.relname LIKE 'v\_prediction\_%' ESCAPE '\'
  LOOP
    EXECUTE format('GRANT SELECT ON openfooty.%I TO openfooty_app_readonly', r.relname);
  END LOOP;
END $do$;
```

**Optional but recommended:** set default privileges so future views stay
readable without a manual step:

```sql
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA openfooty
  GRANT SELECT ON TABLES TO openfooty_app_readonly;
```

## 3. Positive / negative verification procedure (run by the operator)

Run after the roles are created. Positive and negative tests both go through the
**actual** login role, never the superuser.

```sql
-- Positive: the read path works end to end.
SET ROLE openfooty_app_readonly;
SELECT count(*) FROM openfooty.v_prediction_fixtures;      -- > 0
SELECT count(*) FROM openfooty.v_prediction_results;       -- > 0
SELECT count(*) FROM openfooty.fixtures;                    -- base-table SELECT allowed
RESET ROLE;

-- Positive (session test as the runtime login):
-- psql "postgresql://openfooty_app_runtime:<pw>@<pooler>/openfooty?sslmode=require"
SELECT count(*) FROM openfooty.v_prediction_team_statistics;

-- Negative: data mutation is impossible.
SET ROLE openfooty_app_readonly;
CREATE TEMP TABLE _t(id int);                                -- allowed (temp), then:
INSERT INTO openfooty.fixtures (fixture_id) VALUES (uuid_generate_v4());  -- ERROR: permission denied
UPDATE openfooty.fixtures SET status='x';                     -- ERROR: permission denied
DELETE FROM openfooty.fixtures;                               -- ERROR: permission denied

-- Negative: privileged functions cannot be executed.
SELECT * FROM openfooty.promote_ingestion_batch(gen_random_uuid());  -- ERROR: permission denied

-- Negative: DDL and administration are impossible.
CREATE TABLE openfooty._probe(id int);       -- ERROR: permission denied for schema openfooty
CREATE ROLE attacker;                         -- ERROR: must be superuser
GRANT SELECT ON openfooty.fixtures TO public; -- ERROR: no privileges

-- Negative: the group role cannot log in.
-- psql ... "user=openfooty_app_readonly"  -> ERROR: role does not exist / cannot connect
```

Test the application (after the role is live) by running
`python scripts/check_neon_readonly.py` and the deployment smoke check **as the
runtime login**, and confirm the pages render rows from `v_prediction_*`.



## 5. Final security review (live, 2026-12-31 — read-only)

**Live facts verified against the Layerbase canonical `openfooty` database
(PostgreSQL 19.0):**

- Only roles present: platform roles + `postgres` superuser. **No `openfooty*`
  role exists on Layerbase** (the engine migration 007's role block lives only on
  the source Neon model); the role grant below remains an operator step.
- The **13 prediction views are owned by `postgres` and carry no
  `security_invoker` reloption**, so PostgreSQL 18+ **security-invoker is the
  effective default** (migration 007 uses plain `CREATE OR REPLACE VIEW`, no
  `WITH (security_invoker = …)`). **Consequence: the runtime role needs SELECT on
  the underlying base tables — granting the views alone is NOT sufficient.** The
  19-table grant set in §2 is required, not optional. Migration 007's header
  comment ("The app receives SELECT on views only") is misleading and should be
  corrected in an owner-approved docs change.
- **Function-execution exposure (new finding):** functions in schema `openfooty`
  default to `EXECUTE` granted to `PUBLIC`. Because the runtime role must have
  `USAGE` on `openfooty` to read the views, it would otherwise be able to
  `EXECUTE` man‑SECURITY-DEFINER writers such as `stage_ai_ingestion_batch`,
  `promote_ingestion_batch`, `promote_verified_ingestion_batch`,
  `save_worker_discovery_batch`, `verify_worker_discovery_batch`,
  `record_source_fetch_failure`, `register_existing_fixture_key`,
  `resolve_fixture_result_conflict`, `set_fixture_lifecycle_from_evidence`,
  `supersede_fixture_result`, `register_team_statistic_candidate` — **a real
  write path masked as "read-only".** The role creation MUST therefore also do:

```sql
-- After creating the roles and before verification:
REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA openfooty FROM PUBLIC;
GRANT USAGE ON SCHEMA openfooty TO openfooty_app_readonly; -- already listed above
-- Runtime role then cannot EXECUTE any openfooty function:
-- SELECT has_function_privilege(current_user,'openfooty.promote_ingestion_batch(uuid)','EXECUTE') -> false
```

  Verify in the negative test plan (run as `openfooty_app_readonly`):
  `SELECT has_function_privilege(current_user,'openfooty.promote_ingestion_batch(uuid)','EXECUTE');`
  must return **false** before the role is considered read-only.
- **Unrelated-object isolation:** with SELECT only on the 19 table set + the 13
  views and no other grants, the role cannot read the other canonical tables
  (`ingestion_batches`, staging/evidence tables, worker artifacts, …), cannot
  write (no DML/sequence/DDL grants), cannot `EXECUTE` functions (after the
  REVOKE above), and is not superuser/createrole/createdb.
- The predicate-row check for migration 055 stands: index absent (still
  unapplied); `fixture_results` accepted-and-not-superseded rows = **8,964**.

## 4. Rules observed in this remediation

1. The app's normal runtime identity is `openfooty_app_runtime`; the `postgres`
   superuser is never an application identity.
2. Roles and grants were **not** created or modified during this investigation
   (owner approval required).
3. No credential is committed; passwords are operator-supplied through secret
   stores.