> **Historical ANDE CSV plan.** These documents describe the earlier CSV-first exchange. Its `csv_exchange` package and `openfooty csv-export` / `csv-import` commands have been removed. The current architecture is Neon-canonical; see `docs/architecture/CLEAN_SLATE_OPERATING_MODEL.md` and `docs/architecture/AI_DATA_PACKET_V1.md`.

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
| [ADR-002-ande-direction.md](ADR-002-ande-direction.md) | Decision record: additive extension, not a rewrite (approved) |
| [ANDE_ADR001_RELATIONSHIP.md](ANDE_ADR001_RELATIONSHIP.md) | ADR-001 vs ADR-002 conflict, authority and consequences |
| [ANDE_BATCH_CONTRACT.md](ANDE_BATCH_CONTRACT.md) | Versioned CSV batch contract (Phase 1) |
| [ANDE_MARKET_SCHEMAS.md](ANDE_MARKET_SCHEMAS.md) | Per-market readiness schemas (Phase 1) |
| [ANDE_G1_PIPELINE_TRACE.md](ANDE_G1_PIPELINE_TRACE.md) | How G1 connects to the existing pipeline |
| [ANDE_CSV_EXCHANGE_USAGE.md](ANDE_CSV_EXCHANGE_USAGE.md) | Operator workflow for export/import |
| [ANDE_EVIDENCE_INTEGRITY_REVIEW.md](ANDE_EVIDENCE_INTEGRITY_REVIEW.md) | Regression finding, reproduction, fix and tests |
| [contracts/](contracts/) | Machine-readable manifest and market-requirement schemas |
| [ANDE_SOURCE_REGISTRY.csv](ANDE_SOURCE_REGISTRY.csv) | Versioned research source directory |
| [ANDE_SOURCE_COVERAGE.csv](ANDE_SOURCE_COVERAGE.csv) | Competition × season × perimeter × metric coverage |
| [ANDE_SOURCE_QUALIFICATION.csv](ANDE_SOURCE_QUALIFICATION.csv) | Qualification decisions and limitations |
| [ANDE_SOURCE_INDEPENDENCE.csv](ANDE_SOURCE_INDEPENDENCE.csv) | Independence groups and shared lineage |
| [ANDE_SOURCE_GAPS.csv](ANDE_SOURCE_GAPS.csv) | Fields with insufficient source coverage |
| [ANDE_RESEARCH_POLICIES.md](ANDE_RESEARCH_POLICIES.md) | Research and evidence rules |

## Headline conclusion

The blueprint's core (AI-first, evidence-backed, no fabrication, provider-independent, zero-cost) is already implemented and, for evidence, stricter than proposed. A complete overhaul is not justified.

Four genuine gaps remain:

- **G1** manual CSV batch exchange (absent);
- **G2** per-market readiness registry (partial);
- **G3** field-level coverage split (partial);
- **G4** player/lineup/injury canonical datasets (partial: `players` and `availability`).

## Status

Owner approved ADR-002 on 2026-12-19. This PR delivers Phase 0 (audit), Phase 1 (contracts and the research source registry), the blocking evidence-integrity fix, and the Phase 2 G1 CSV exchange adapter (`openfooty csv-export` / `csv-import`). Scheduled G1 execution remains disabled.

No production data, canonical rows, collectors or prediction code were modified. The full suite is green at `2287 passed, 2 skipped, 93 subtests`.
