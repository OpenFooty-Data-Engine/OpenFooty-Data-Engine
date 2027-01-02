# OpenFooty infrastructure architecture (Phase 2 target)

This is the **planned/implemented-in-code** architecture. It is NOT the current
live state for every boundary: role creation and the separate Prediction Lab
database remain operator-approved (approval boundaries are called out inline).
Migration 055 has since been applied with operator approval (2027-01-01). No
live infrastructure change was made by the Phase 2 PRs themselves.

## 1. Diagram

```mermaid
flowchart LR
  subgraph Render["Render (Free) — football-prediction-app"]
    APP[Streamlit app<br/>(lazy, pooled connections,<br/>no keep-alive traffic)]
    SESSION[database_session.py<br/>bounded pool per target +<br/>revalidate-on-acquire +<br/>exponential backoff/jitter]
  end

  subgraph Layerbase["Layerbase (PostgreSQL 19) — canonical"]
    OP[(openfooty)]
    HIST[(openfooty_historical)]
    VIEWS["13 x v_prediction_* views<br/>(security invoker)"]
    BASE["19 canonical base tables"]
    FUNCS["SECURITY DEFINER ingest/promote fns<br/>(EXECUTE revoked from PUBLIC)"]
  end

  subgraph LabDB["Prediction Lab (separate DB, e.g. openfooty_prediction_lab)"]
    LAB[(prediction_stages, prediction_ledger,<br/>model experiments/backtests)]
  end

  subgraph Engine["OpenFooty Data Engine (workers + CLI, elevated roles)"]
    COLL[Collectors / loaders]
    PROMO[promote_ingestion_batch …]
  end

  APP -->|OPENFOOTY_APP_READONLY_DATABASE_URL| SESSION
  SESSION -->|openfooty_app_runtime / openfooty_app_readonly<br/>SELECT-only on views + invoker base tables| OP
  OP --> VIEWS --> BASE
  APP -->|OPENFOOTY_PREDICTION_DATABASE_URL| SESSION
  SESSION -->|lab role, writes only to Lab DB| LAB
  Engine -->|openfooty_owner / openfooty_ingest roles| OP
  COLL -.public web data.-> Engine
  OP -.backup (engine #1501 package).-> HIST
```

## 2. Boundaries and guarantees

| Concern | Design | Live status |
| --- | --- | --- |
| App identity | `openfooty_app_runtime` (LOGIN, member of `openfooty_app_readonly` NOLOGIN group); SELECT on 13 views + 19 invoker base tables; USAGE on `openfooty`; **no writes, no DDL, no function EXECUTE, no CREATEROLE** | Not yet created live — operator approval (WS1) |
| App read path | `OPENFOOTY_APP_READONLY_DATABASE_URL` environment → Streamlit secrets; `DATABASE_URL` never used | Implemented in code |
| Lab write path | `OPENFOOTY_PREDICTION_DATABASE_URL` only; migration runner refuses `DATABASE_URL` fallback | Implemented in code |
| Lab separation | Lab schema/database separate from `openfooty`; co-located `prediction_ledger`/`prediction_stages` are empty legacy tables to be removed by approved WS2 migration | Not migrated live — operator approval (WS2) |
| Hibernation | Layerbase and Render recover independently; lazy connections, bounded pools (default 4 -> within Layerbase's 20-connection budget), wake retry with exp backoff + jitter, stale-connection revalidation on acquire | Implemented in code + tests |
| Empty vs unavailable | A reachable DB with 0 rows reads as empty; an unreachable DB raises a distinct state (`unavailable`) — never conflated | Implemented + tested |
| Ingestion/promotion | unchanged elevated roles; app path cannot reach them (PUBLIC EXECUTE revoked) | Preserved by design |
| Backups | engine backup/export package (pg_dump custom + checksum + manifest + restore-verify); client major version <= server (canonical = PG19) | Implemented; exports are operator-scheduled (WS1-package/WS4) |
| Migration 055 | **applied 2027-01-01** (partial unique index `fixture_results_one_accepted_idx`); deployment+rollback package and post-deploy results in `MIGRATION_055_DEPLOYMENT_PLAN.md` §9 | Applied — operator approved the maintenance window |

## 3. Connection matrix (app)

| Setting | Purpose | Never points to |
| --- | --- | --- |
| `OPENFOOTY_APP_READONLY_DATABASE_URL` | canonical `openfooty` (view reads) | lab DB, writable owner |
| `OPENFOOTY_PREDICTION_DATABASE_URL` | Prediction Lab store | canonical `openfooty` |
| `DATABASE_URL` (legacy Streamlit secret) | accepted only as last-resort Lab source, never for canonical reads | not used |

## 4. Resilience behaviour (matches WS3 acceptance scenarios)

1. Render asleep, Layerbase awake → first request wakes app locally; DB already warm; pool acquires normally.
2. Render awake, Layerbase asleep → pool revalidates stale conns on acquire (SELECT 1), recreates; single-flight wake retry with backoff+jitter within `wake_window`.
3. Both asleep → app boots without connecting; pages render states; first DB call triggers wake with backoff.
4. Layerbase temporarily unavailable → distinct `unavailable` state; reads reported unavailable (not empty); no uncontrolled retries (bounded window).
5. Stale connection after DB restart → revalidated on acquire (`_valid`), never handed out dead.
6. Interrupted scheduled processing → ops are idempotent (ensure-schema, replay, bounded) and terminate cleanly; opt-in workflows write status.

No artificial keep-alives, no permanent background worker, no paid schedulers, no reliance on Render local filesystem for state.