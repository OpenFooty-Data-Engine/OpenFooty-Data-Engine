Model readiness is currently blocked due to missing evidence, specifically `approved_model_component_evidence_missing` and `approved_evidence_ref` being null, resulting in `model_readiness.status` not being 'approved'.

**Current V2 Capabilities Include:**
- `fixture_readiness.selection_ready`
- `model_readiness.status` (but currently blocked)
- `prediction_action_ready` (currently false)
- `identity_namespace`, `fixture.canonical_identity`, `source_identity`, `competition_id`, `season_id`, `lifecycle`, `schedule_evidence`, `kickoff`, `provenance`, `freshness`, `team_profiles`, and `diagnostics`.

**Key Constraints:**
- Source competition/season IDs must be distinguished from canonical IDs.
- `source_identity.source_id` is not an explicit provider name.
- Unsupported P12 claims must be removed from reporting.
- Model feature records (`model_feature_record.py`) are deliberately non-scoring/non-predicting.
- Seven App component scores and approved lineage are absent from V2.

**Readiness Status Summary:**
- Fixture readiness checks are operational based on available evidence.
- Model readiness requires resolution of missing component evidence and null approval references.
- Prediction action readiness is currently false.

This document serves as a report on the current state; it does not mandate code changes but clarifies the evidence gaps preventing full readiness.