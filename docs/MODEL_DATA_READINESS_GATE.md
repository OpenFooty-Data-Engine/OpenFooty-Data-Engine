# Model data-readiness gate

Model readiness is a technical eligibility gate, not a rights licence. It is enforced by source status and the per-source model_readiness flags.

## Eligibility requirements

A source can contribute to training or evaluation only when all are true:

1. Source status is DOWNSTREAM_USE_APPROVED.
2. model_readiness.training is true.
3. The specific record/feature passes provenance, completeness, freshness, timezone, lifecycle and quality checks.
4. No unresolved source-level or competition-level hold applies.

Prediction additionally requires model_readiness.prediction=true and a stored future fixture selected by the user. The prediction integration remains disabled until an eligible source and the full fixture acceptance gates are evidenced.

## Explicit exclusions

- DISCOVERED, ASSESSMENT_REQUIRED, TECHNICAL_TEST_ONLY, QUARANTINE_ONLY and COLLECTION_APPROVED sources are not eligible for training, evaluation or prediction.
- A source being publicly accessible or having a successful parser/test does not make it model-ready.
- Missing values are not imputed. Unknown lifecycle states remain unknown. Conflicting kickoff values are preserved and flagged.
- Canonical ingestion requires a separate canonical_ingestion_authorized=true decision.
- Redistribution requires a separate redistribution_authorized=true decision.

## Current state

All Layer 4 fixture sources have model_readiness.training=false and model_readiness.prediction=false. The prediction integration is disabled with an empty eligible_sources list. StatsBomb remains separately scoped to non-commercial research and is not a Layer 4 future-fixture source.

The previous blanket-private-use rule does not bypass these quality and lifecycle gates.
