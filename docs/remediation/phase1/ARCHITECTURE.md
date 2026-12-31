# Phase‑1 Infrastructure Remediation — Architecture

- **Status:** Proposed (design + local tests; no live changes made)
- **Date:** 2026‑12‑31
- **Evidence baseline:** `POST_MERGE_VERIFICATION_AUDIT_2026-12-31.md` and the
  read‑only Layerbase live inspection performed for this remediation.

This document is the reference architecture for the remediation deliverables:
`ROLE_AND_PERMISSIONS_SPEC.md`, `MIGRATION_RECONCILIATION.md`, the app-repo
`PREDICTION_LAB_SEPARATION.md`, `RENDER_ENVIRONMENT_VERIFICATION.md` and
`HIBERNATION_RECONNECTION_TEST_REPORT.md`, and `OPERATOR_APPROVAL_LIST.md`.

## 1. Target system

```mermaid
flowchart TB
    subgraph render["Render (Free host)"]
        ST["Streamlit app
            (read-only pages)"]
        P["database_session
            bounded pools"]
        subgraph urls["Resolved env / secrets"]
            RURL["OPENFOOTY_APP_READONLY_DATABASE_URL
                -> canonical read-only role"]
            LURL["OPENFOOTY_PREDICTION_DATABASE_URL
                -> Prediction Lab store"]
        end
    end

    subgraph canon["Layerbase Free — canonical (sole football-data source)"]
        pooler["Pooler / serverless instance"]
        DB["openfooty (PG19, schema openfooty)"]
        VIEWS["v_prediction_* (13 read views)"]
        ROLE["openfooty_app_readonly / openfooty_app_runtime (to be created)"]
    end

    subgraph lab["Prediction Lab (dedicated store, to be provisioned)"]
        LDB["prediction_stages / prediction_ledger / schema_migrations"]
    end

    subgraph engine["Engine"]
        W["Collection worker (external sandbox)"]
        WR["Worker GH Actions"]
        MIG["migrations/ (apply = operator psql)"]
    end

    subgraph ops["Operational processes"]
        BACKUP["Backup/export job (openfooty + openfooty_historical)
            stored outside the database instance"]
        MON["prediction-ledger-integrity-monitor (GH Actions, read-only)"]
    end

    ST --> P
    P --> RURL
    P --> LURL
    RURL --> ROLE
    ROLE --> VIEWS
    VIEWS --> DB
    LURL -. separate store .-> LDB
    W -->|writes + evidence| DB
    MIG --> DB
    WR -->|read-only audit| DB
    DB -.->|no scheduled backups on Free| BACKUP
    MON -->|read-only ledger audit| DB
```

## 2. Component inventory (live-verified status)

| Component | Location / identity | Live status (2026-12-31 read-only) |
| --- | --- | --- |
| Canonical operational DB | Layerbase Free pooler → `openfooty` (PG 19) | ✅ live; sole official football-data source |
| Historical DB | `openfooty_historical` on Layerbase | ✅ exists; needs external backup coverage |
| Read model | `openfooty.v_prediction_*` (13 views) | ✅ exist; ACL postgres-only today |
| App roles | `openfooty_app_readonly` / `openfooty_app_runtime` | 🚫 absent (design only, this remediation) |
| Prediction Lab store | dedicated DB, `prediction_stages`/`prediction_ledger` | ⚠️ tables currently co-located on canonical `public` (empty) |
| Application | football-prediction-app on Render Free | external host; env not viewable from here |
| Collection process | engine collection loop in external sandbox | ✅ running, untouched |
| Scheduled jobs | GH Actions workflows | ✅ present; read-only |

## 3. Connection architecture (application)

All database use goes through one lazy, bounded connection manager
(`database_session`) with **independent pools per database target**:

- **Canonical read‑only pool** — `read_only=True`, pool max 4, connect timeout
  8 s, statement timeout 10 s.
- **Prediction Lab pool** — read-only for pages; scripts use a writer path that
  is kept out of the read pools.

Per-target behaviour (implemented + local-tested):

1. **Wake-on-connect.** First connection to a hibernated target retries with
   exponential backoff + jitter for a wake window (default 45 s) instead of
   failing after a couple of fast attempts.
2. **Single-flight wake.** While one caller retries a sleeping target, other
   callers wait at a per-target gate (no thundering herd).
3. **Timeouts.** Connect timeout bounds each attempt; statement timeout bounds
   every query. A sleeping server can never hang a page indefinitely.
4. **Stale-connection revalidation.** Idle connections are pinged (`SELECT 1`)
   before reuse and recreated if the server terminated them.
5. **Bounded concurrency.** The pool caps connections per target (default 4)
   so concurrent Streamlit sessions cannot exceed Layerbase's 20-connection
   budget. A process-wide budget is also applied at the pool layer.
6. **Prompt release.** Connections are returned to the pool through context
   managers; broken ones are closed, never pooled.
7. **No keep-alive.** There are no background pings, timers or threads that
   keep the database awake; it hibernates naturally and is woken on demand.

### Env/setting contract (names unchanged)

| Setting | Target / role | Source |
| --- | --- | --- |
| `OPENFOOTY_APP_READONLY_DATABASE_URL` | canonical read-only role | env (Render) or secrets |
| `OPENFOOTY_PREDICTION_DATABASE_URL` | Prediction Lab store | env (Render) or secrets |
| `DATABASE_URL` | **deliberately ignored** by the app as a read target | platform-injected, excluded |

The app never uses the `postgres` superuser at runtime (`ROLE_AND_PERMISSIONS_SPEC.md`).

## 4. Platform lifecycle (hibernation & recovery)

```mermaid
flowchart LR
    A["Application starting"] --> B{"Layerbase reachable?"}
    B -- "yes" --> C["Database connected"]
    B -- "no (hibernated)" --> D["Database waking: bounded retry <45s"]
    D --> C
    C -->|"idle"| E["Hibernates (no keep-alive)"]
    C -->|"connection lost"| D
    C -->|"unreachable after window"| F["Database temporarily unavailable"]
    F -->|"next request retries"| B
    C --> G["Query returns 0 rows"]
    G --> H["Genuinely empty dataset (distinct from unavailable)"]
```

States shown to users (from `database_session.state_labels`): `starting`,
`waking`, `connected`, `unavailable`, `stale`, `processing`,
`processing_completed`, `processing_failed`. Unavailability is never rendered as
an empty dataset and vice versa.

## 5. Backup/export (no scheduled backups on Layerbase Free)

Layerbase Free ships **no scheduled backups**, only a manual backup slot. The
remediation therefore adds a separate backup/export process (operator step) that:

1. Dumps **both `openfooty` and `openfooty_historical`** to a durable external
   store (object storage) outside the database instance, on a schedule.
2. Is independent of the app and the collection worker.
3. Records the export run (timestamp, checksum, target) so restorability is
   verifiable, not just claimed.
4. Does not modify any live database state.

This is a **operator-approved** deliverable; nothing is deployed in this PR.

## 6. What this remediation does NOT touch

- Migration 055 stays unapplied; frozen V1 weights stay frozen; V1-B stays
  unactivated; no schema changes; no live role/ grant changes; no Prediction
  Lab tables moved; the collection loop keeps running untouched.
- No paid infrastructure and no keep-alive service is introduced.