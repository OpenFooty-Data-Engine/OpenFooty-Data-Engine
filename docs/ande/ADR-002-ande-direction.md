# ADR-002: Adopt the ANDE direction as an additive extension, not a rewrite

- **Status:** Proposed (awaiting project-owner approval)
- **Date:** 2026-12-19
- **Scope:** `OpenFooty-Data-Engine`, `OpenFooty-Autonomous-Agents`, `football-prediction-app`
- **Supersedes:** none
- **Related:** ADR-001 (PostgreSQL operational store)

## Context

A proposal ("OpenFooty AI-Native Data Engine", ANDE) recommended a complete overhaul of data acquisition, completion, evidence and prediction-readiness, with AI as the primary provider and CSV as the exchange interface.

A repository-grounded audit (`ANDE_ARCHITECTURE_AUDIT.md`) found that the core of ANDE already exists and, in the evidence dimension, is stricter than the proposal:

- a provider-neutral observation contract (`observation_contract.py`);
- immutable quarantine and fail-closed promotion (`quarantine.py`, `promotion.py`);
- a field-level completion queue (`completion_queue.py`);
- evidence discovery that constrains the model to engine-supplied `evidence_id`s (`docs/EVIDENCE_FIRST_COMPLETION.md`);
- deterministic ACCEPT/REJECT/ABSTAIN validation (`completion_evidence.py`);
- an append-only candidate overlay and promotion gate (`completion_candidates.py`, `completion_promotion.py`);
- capability-tiered readiness (`prediction_readiness.py`);
- a free-model router with quota control (`gemini_model_router.py`);
- canonical data in versioned CSV (ADR-001).

The genuine gaps are: a manual CSV batch exchange (G1), a per-market readiness registry (G2), a field-level coverage split (G3), and missing player/lineup/injury canonical datasets (G4).

## Decision

1. **Adopt option C (hybrid AI provider).** Autonomous and manual AI both operate, but every factual value must trace to engine-supplied evidence.
2. **Do not perform a complete overhaul.** Implement ANDE as an additive layer over the existing evidence pipeline.
3. **Keep canonical data in CSV** (ADR-001). Do not create `ande_*` canonical tables.
4. **Keep existing providers** as optional, gated sources.
5. **Preserve the evidence rule:** AI may select an `evidence_id`; it may not author its own URL or quote.
6. **Build only G1–G4**, in that order, behind acceptance tests.

## Consequences

Positive:

- Keeps 2,189 passing tests and the existing evidence guarantees.
- Adds the manual ChatGPT workflow the owner wants without weakening integrity.
- Avoids a data migration and a new canonical store.

Negative / costs:

- The engine keeps more than one exchange format (JSON queue + new CSV package) until the CSV path is proven.
- Per-market readiness requires the prediction app to declare its actual feature requirements.
- Player/lineup/injury datasets are deferred until a market requires them.

## Alternatives considered

- **Full rewrite (blueprint as written).** Rejected: deletes tested safeguards, conflicts with ADR-001, and lets AI author URLs/quotes.
- **Status quo (no change).** Rejected: leaves the manual ChatGPT workflow and per-market readiness unaddressed.

## Follow-up

Owner approval of this ADR and `ANDE_IMPLEMENTATION_PLAN.md` is required before Phase 1 starts.
