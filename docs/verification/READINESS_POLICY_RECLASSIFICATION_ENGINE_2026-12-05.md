# Readiness Policy Reclassification Engine (2026-12-05)

This document outlines the current state of readiness checks for the V2 prediction response contract, based on existing evidence and constraints.

## V2 Contract Inclusions

The V2 contract *already* includes the following fields and evidence types:
- `fixture_readiness.selection_ready`
- `model_readiness.status` and `model_readiness.approved_evidence_ref`
- `prediction_action_ready`
- `identity_namespace`, `fixture.canonical_identity`, `source_identity`
- `competition_id`, `season_id`, `lifecycle`, `schedule_evidence`, `kickoff`
- `provenance`, `freshness`, `team_profiles`, and `diagnostics`

## Current Blockers and Gaps

1. **Model Readiness:** Model readiness is currently blocked due to `approved_model_component_evidence_missing` and `approved_evidence_ref` being null, resulting in `prediction_action_ready` being false.
2. **Data Scope:** The V2 contract distinguishes between source competition/season IDs and canonical IDs. `source_identity.source_id` is not an explicit provider name.
3. **Claims:** Unsupported P12 claims have been removed from the contract scope.
4. **Missing Data:** Seven App component scores and approved lineage are absent from V2.

## Policy Adherence

- **No Duplicates:** No readiness or schedule fields absent from the current V2 scope are proposed as additions.
- **Source Integrity:** Source identity must be distinguished from canonical identity.
- **Scope:** All changes are report-only; no code, tests, data, prediction, or training modifications are proposed.

This policy reflects the current state where model readiness is explicitly blocked, and no further readiness fields are being introduced or duplicated.