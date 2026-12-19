# ANDE-001A — Architecture discovery deliverables

Read-only, repository-grounded audit of the proposed "OpenFooty AI-Native Data Engine (ANDE)" against the as-built system.

**Date:** 2026-12-19
**Baseline commit:** `867e9e2`
**Test baseline:** `2189 passed, 2 skipped, 93 subtests` (local full suite)

## Deliverables

| File | Contents |
| --- | --- |
| [ANDE_ARCHITECTURE_AUDIT.md](ANDE_ARCHITECTURE_AUDIT.md) | Findings, as-built architecture, capability mapping, genuine gaps, risks |
| [ANDE_MIGRATION_MAP.md](ANDE_MIGRATION_MAP.md) | Component-by-component reuse/extend/add decisions |
| [ANDE_DATA_PERIMETER_MATRIX.csv](ANDE_DATA_PERIMETER_MATRIX.csv) | Per-perimeter status across the blueprint catalogue |
| [ANDE_DEPENDENCY_GRAPH.md](ANDE_DEPENDENCY_GRAPH.md) | As-built and proposed dependency graphs |
| [ANDE_IMPLEMENTATION_PLAN.md](ANDE_IMPLEMENTATION_PLAN.md) | Corrected phased plan and acceptance tests |
| [ADR-002-ande-direction.md](ADR-002-ande-direction.md) | Decision record: additive extension, not a rewrite |

## Headline conclusion

The blueprint's core (AI-first, evidence-backed, no fabrication, provider-independent, zero-cost) is already implemented and, for evidence, stricter than proposed. A complete overhaul is not justified.

Four genuine gaps remain:

- **G1** manual CSV batch exchange (absent);
- **G2** per-market readiness registry (partial);
- **G3** field-level coverage split (partial);
- **G4** player/lineup/injury canonical datasets (absent).

## Status

Awaiting project-owner approval of `ADR-002` and `ANDE_IMPLEMENTATION_PLAN.md` before any code change. No production data, canonical rows, collectors or prediction code were modified.
