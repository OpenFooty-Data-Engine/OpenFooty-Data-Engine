# Readiness Policy Reclassification - Engine v2 (2026-12-05)

## 1. Core Distinctions

This policy establishes a strict separation of concerns to prevent the propagation of incomplete or unverifiable data from the Engine into the Prediction Application.

- **Selection Readiness (Engine-side):** 
  - Defines the integrity of the canonical identity, schedule confirmation, kickoff time veracity, and provenance.
  - Enforced by `prediction_response_v2.py` and `prediction_contract_v2.py`.
  - Represents the Engine's assertion that a match is 'ready for selection' by the app.

- **Model Readiness (App-side):**
  - Defines whether a match is ready for full-model scoring, including complete historical feature coverage and approved compatibility formulae.
  - Represents the App's assertion that the match can be passed into the prediction model.

## 2. Readiness Contract Shape (v2)

The versioned response object provides:

1. `fixture_readiness` (Engine-controlled): `selection_ready` (boolean) and `blockers` (list[str]).
2. `model_readiness` (App-controlled/Diagnostic): `status` (blocked/approved) and `blockers`.
3. `diagnostics`: Explicitly lists `missing_fields` and `conflicts` (e.g., identity resolution mismatches, missing datasets).

## 3. Compatibility Safeguards

- **No Imputation:** The Engine must never impute missing IDs, scores, or timezones.
- **Fail-Closed Identity:** If canonical identity cannot be resolved through the `identity_registry` with a high-confidence link, the match is marked as `selection_ready: false` with the explicit blocker `team_profiles_side_canonical_identity_unresolved`.
- **Provenanced Readiness:** `selection_ready` requires an audited `schedule_evidence` registry entry. If no audit exists, the match is blocked, and the reason `reviewed_schedule_evidence_registry_missing` is appended to the diagnostic output.

## 4. Operational Guardrails

- The Engine emits diagnostics for missing/conflicting records. The Prediction App must not ignore these; it must treat an Engine diagnostic report as a non-starter for any downstream model training or score calculation.