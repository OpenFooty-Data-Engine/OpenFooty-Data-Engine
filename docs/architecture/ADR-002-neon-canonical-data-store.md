# ADR-002: Neon as the single official football data store

- **Status:** Accepted
- **Decision:** ChatGPT → Neon Official Storage → Prediction App
- **Scope:** OpenFooty data storage and its read-only prediction consumer

## Context

The project owner chose a deliberately simple operating model. ChatGPT performs the research and data population, Neon is the official store, and the Football Prediction App consumes the stored data. Separate provider approval, collection orchestration and operational metadata systems add complexity without helping this flow.

## Decision

1. ChatGPT researches and prepares football records, preserving evidence and observation context where available.
2. Neon stores canonical football data, evidence, corrections and prediction-facing views.
3. The Prediction App reads Neon through a read-only connection.
4. Existing Neon tables, ingestion functions and prediction views are the implementation. No additional storage or approval layer is introduced.

## Consequences

- Neon is the sole source of truth; CSV is not a parallel canonical store.
- There is no source-model eligibility table, provider approval workflow, provider qualification matrix or model-use allowlist.
- There is no separate operational metadata database, collection-run registry, diagnostic-report store or backup-archive registry.
- Unresolved data remains provisional or conflicted and is excluded from prediction inputs.
- Evidence URLs and observation context are retained as provenance, not as a separate approval gate.
- The app remains read-only and does not collect or reconcile data.
