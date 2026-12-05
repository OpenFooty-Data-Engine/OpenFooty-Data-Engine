# Engine Model Component Evidence Gap Audit

**Audit Date:** 2026-12-02
**Engine Version:** v2
**Producer Scope:** Retained evidence, offline validation, fixture response contract
**App Scope:** v2 compatibility adapter, strict gate

## 1. Executive Summary

This audit traces the current state of the seven model score fields required by the app: `home_rating`, `away_rating`, `player_availability`, `playing_style`, `defensive_structure`, `attacking_approach`, and `tactical_compatibility`. The audit confirms that the Engine producer does not currently emit these fields. The fields are not defined in the response schema, not computed from retained data, and not test-covered. The producer contract is a fixture response contract, not a model score vector. The Engine producer sets `model_readiness` to `blocked`, `approved_evidence_ref` to `null`, and `prediction_action_ready` to `false`.

## 2. Field-by-Field Audit

### 2.1 home_rating
*   **Status:** Not defined, not computed, not emitted, not approved, not provenance-backed, not test-covered.
*   **Evidence:** The `docs/PROGRESS_TRACKER.md` and `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` documents confirm that the Engine is in a state of identity review and offline validation, with no approved source-to-canonical mappings. The `config/project_scope.json` defines a model form window but does not define a `home_rating` field. The `football-prediction-app` contract boundary document (`docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md`) describes the producer's output as a fixture response packet, not a model score vector.

### 2.2 away_rating
*   **Status:** Not defined, not computed, not emitted, not approved, not provenance-backed, not test-covered.
*   **Evidence:** Same as `home_rating`. The absence of a `home_rating` field implies the absence of an `away_rating` field in the producer's output.

### 2.3 player_availability
*   **Status:** Not defined, not computed, not emitted, not approved, not provenance-backed, not test-covered.
*   **Evidence:** The `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` document (E3) outlines a plan for an "Availability evidence timeline" using existing retained squad/injury snapshots. This indicates that the data is *retained* but not yet processed into a model score field. The current producer does not emit a `player_availability` field.

### 2.4 playing_style
*   **Status:** Not defined, not computed, not emitted, not approved, not provenance-backed, not test-covered.
*   **Evidence:** The `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` document (E1) outlines a plan for "Layer 7 statistics semantics and validation" using retained provider payloads. This indicates that the data is *retained* but not yet processed into a model score field. The current producer does not emit a `playing_style` field.

### 2.5 defensive_structure
*   **Status:** Not defined, not computed, not emitted, not approved, not provenance-backed, not test-covered.
*   **Evidence:** Same as `playing_style`. The current producer does not emit a `defensive_structure` field.

### 2.6 attacking_approach
*   **Status:** Not defined, not computed, not emitted, not approved, not provenance-backed, not test-covered.
*   **Evidence:** Same as `playing_style`. The current producer does not emit an `attacking_approach` field.

### 2.7 tactical_compatibility
*   **Status:** Not defined, not computed, not emitted, not approved, not provenance-backed, not test-covered.
*   **Evidence:** The `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` document (E4) outlines a plan for a "Competition evidence matrix" using retained artifacts. This indicates that the data is *retained* but not yet processed into a model score field. The current producer does not emit a `tactical_compatibility` field.

## 3. Producer Contract vs. Model Score Vector

The Engine producer's current contract is a **fixture response contract**. It is designed to provide a human-reviewable packet of retained evidence, including source-native IDs, status, and provenance. The `football-prediction-app` contract boundary document explicitly states that the producer's output is not wire-compatible with the app's v2 selection-catalogue envelope.

The app's requirements for `home_rating`, `away_rating`, and the other model score fields constitute a **model score vector**. This vector is not part of the current producer contract. The producer does not emit a model score vector.

## 4. Model Readiness and Gate Status

The audit confirms the following status for the Engine producer:

*   **model_readiness:** `blocked`
*   **approved_evidence_ref:** `null`
*   **prediction_action_ready:** `false`

This status is consistent with the `docs/PROGRESS_TRACKER.md` and `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` documents, which describe the Engine's current state as one of identity review, offline validation, and the absence of approved source-to-canonical mappings.

## 5. Minimum Safe Implementation Dependencies

The minimum safe implementation dependencies for the seven model score fields are:

1.  **Stable Canonical Team Identity Registry:** To map source-native team IDs to stable IDs, as required by the `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` (E0).
2.  **Retained Data:** The data for these fields must be derived from the already-retained evidence (squad/injury snapshots, match statistics, standings) as per the `config/project_scope.json` and `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md`.
3.  **Offline Validation:** The implementation must be validated offline, without natural collection dispatch or new scheduled-run acceptance claims, as per the `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` (E5).

**Can these dependencies be met from retained data?**

*   **Yes, for the *existence* of the data:** The retained data (squad/injury snapshots, match statistics, standings) contains the raw observations required to compute these fields.
*   **No, for the *current* state of the Engine producer:** The Engine producer does not currently have the code, schema, or validation to process this retained data into the required model score fields. The `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` documents outline the necessary engineering work (E0-E5) to enable this, but this work has not been completed.

## 6. Conclusion

The Engine producer does not currently emit the seven model score fields required by the app. The producer's contract is a fixture response contract, not a model score vector. The producer's model readiness is blocked. The minimum safe implementation dependencies (retained data) can provide the raw observations, but the Engine producer does not currently have the code, schema, or validation to process this data into the required fields. The implementation of these fields requires the engineering work outlined in the `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` document, which is not yet complete.