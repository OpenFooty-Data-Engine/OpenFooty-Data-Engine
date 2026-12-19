# ADR-001 and ADR-002: Conflict, Authority and Consequences

**Status:** Resolved for planning. No architectural decision is silently overridden.
**Date:** 2026-12-19
**Related:** `docs/architecture/ADR-001-postgresql-operational-store.md`, `docs/ande/ADR-002-ande-direction.md`

Approval condition 4 requires the conflicting decisions to be documented, the authoritative decision established, and ADR-001 not to be silently overridden while implementing ADR-002.

---

## 1. The two decisions

### ADR-001 (2026-11-23) — PostgreSQL operational store

- Canonical football datasets **remain in versioned CSV**.
- PostgreSQL is an **operational and reporting** store only.
- The first database release **must not** move canonical fixtures, results, teams, standings or statistics out of CSV.
- Provider-neutral; no host provisioned; status pending.

### ADR-002 (2026-12-19) — ANDE additive direction

- Adopt hybrid AI provider (option C).
- Implement ANDE as an additive layer over the existing queue → evidence → verification → promotion pipeline.
- Build G1–G4 incrementally.
- Do not perform a complete rewrite.

---

## 2. The conflict

The ANDE blueprint proposes canonical `ande_*` tables:

`ande_observations`, `ande_evidence`, `ande_conflicts`, `ande_derived_values`, `ande_canonical_versions`, `ande_readiness_runs`, `ande_model_requirements`, `ande_audit_log`.

If those tables were treated as the **canonical** store, that would directly contradict ADR-001's prohibition on moving canonical data out of CSV.

---

## 3. Authority

**ADR-001 remains authoritative for storage.** ADR-002 does not supersede, amend or override it.

Consequences:

1. No `ande_*` canonical tables are created.
2. Canonical fixtures, results, teams, standings, statistics and provenance stay in versioned CSV (`schemas.py`, `csv_store.py`).
3. Evidence, candidates and derived values remain CSV overlays and JSON artifacts.
4. The PostgreSQL operational store remains separate, additive and pending its own rollout gates.
5. ADR-002's batch metadata is additive and references existing IDs; it does not relocate canonical data.

---

## 4. If a relational evidence store is later required

It must be proposed as a **new ADR that explicitly supersedes ADR-001**, and must include:

- the exact tables and ownership boundary;
- a reversible migration from CSV;
- proof that canonical CSV remains the source of truth or an approved replacement;
- rollback and historical-preservation tests;
- project-owner approval.

Until then, no such store is built.

---

## 5. Practical effect on this PR

- The audit and ADR-002 documents describe `ande_*` tables as **DIVERGENT / not built**.
- The Phase 1 contracts define CSV batches, not SQL tables.
- The evidence-integrity fix touches only promotion logic, not storage.
- ADR-001 is cited as authoritative wherever canonical storage is discussed.
