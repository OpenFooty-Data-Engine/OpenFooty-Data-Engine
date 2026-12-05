Model readiness is currently blocked due to missing evidence, specifically `approved_model_component_evidence_missing` and `approved_evidence_ref` being null, and `prediction_action_ready` being false. 

**V2 Scope Confirmation:** The current V2 implementation already incorporates checks for: `fixture_readiness.selection_ready`, `model_readiness.status`, `model_readiness.approved_evidence_ref`, `prediction_action_ready`, `identity_namespace`, `fixture.canonical_identity`, `source_identity`, `competition_id`, `season_id`, `lifecycle`, `schedule_evidence`, `kickoff`, `provenance`, `freshness`, `team_profiles`, and `diagnostics`. 

**Validation Contract:** `prediction_contract_v2.py` validates reviewed IDs, scheduled lifecycle, exact UTC kickoff, provenance, freshness, schedule evidence, and history completeness/order. 

**Gaps & Constraints:** 
1. Model readiness is blocked by `approved_model_component_evidence_missing` and `approved_evidence_ref` being null, and `prediction_action_ready` being false. 
2. Seven App component scores and approved lineage are absent from V2. 
3. Source competition/season IDs must be distinguished from canonical IDs; `source_identity.source_id` is not an explicit provider name. 
4. Unsupported P12 claims must be removed. 

**Policy Note:** Do not assert readiness for fields absent or propose duplicate readiness checks. Readiness status must reflect the current evidence state, not desired future state.