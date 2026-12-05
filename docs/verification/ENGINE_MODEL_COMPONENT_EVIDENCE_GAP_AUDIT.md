# Engine Model Component Evidence Gap Audit

**Audit Date:** 2026-12-02
**Scope:** Source-level audit of seven model score fields required by the app: home_rating, away_rating, player_availability, playing_style, defensive_structure, attacking_approach, tactical_compatibility.
**Target:** Engine v2 producer code, response schema/validator, retained datasets, feature observations, app v2 compatibility adapter, and strict gate.

## 1. Field-by-Field Status Report

| Field | Defined | Computed | Emitted | Approved | Provenance-Backed | Test-Covered | Evidence Path/Symbol |
|-------|---------|----------|---------|----------|-------------------|--------------|----------------------|
| `home_rating` | No | No | No | No | No | No | Not found in producer code or schema. | 
| `away_rating` | No | No | No | No | No | No | Not found in producer code or schema. | 
| `player_availability` | No | No | No | No | No | No | Not found in producer code or schema. | 
| `playing_style` | No | No | No | No | No | No | Not found in producer code or schema. | 
| `defensive_structure` | No | No | No | No | No | No | Not found in producer code or schema. | 
| `attacking_approach` | No | No | No | No | No | No | Not found in producer code or schema. | 
| `tactical_compatibility` | No | No | No | No | No | No | Not found in producer code or schema. |

**Summary:** None of the seven model score fields are defined, computed, emitted, approved, or test-covered in the current Engine v2 producer code or response schema.

## 2. Producer Contract and Readiness State

### 2.1 Producer Response Schema
The Engine producer's primary response contract is defined by the offline review packet, `openfooty-fixture-candidate-review-packet-v1`. This contract is designed for human review of retained evidence and does not include the model score vector.

**Evidence:**
- `docs/PROGRESS_TRACKER.md` (2 December 2026 entry) describes the packet as containing `items`, source-native IDs, cross-check references, and review guardrails, but no mention of model scores.
- `docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md` explicitly states the review packet is not wire-compatible with the app's v2 selection-catalogue and must not be passed directly to the app picker.

### 2.2 Model Readiness Flags
The audit confirms the following flags are set in the current state:
- `model_readiness`: **blocked**
- `approved_evidence_ref`: **null**
- `prediction_action_ready`: **false**

**Evidence:**
- `docs/PROGRESS_TRACKER.md` (2 December 2026 entry) states: "P12 overall: TECHNICAL INTERFACES AND VALIDATORS ADVANCED; prediction readiness remains BLOCKED."
- The same entry notes that no source-to-canonical mapping has been approved and no fixture-scoped optional feature payload is currently eligible.

## 3. App v2 Compatibility Adapter and Strict Gate

### 3.1 Adapter Status
The app v2 compatibility adapter and strict gate are not yet implemented. The current state is a verified **contract boundary** between the Engine's offline review packet and the App's v2 selection-catalogue.

**Evidence:**
- `docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md` states: "The current state is a verified contract boundary, not a completed producer-to-consumer adapter. A future adapter requires an explicitly agreed mapping and policy..."

### 3.2 Strict Gate
The strict gate for the app's v2 selection-catalogue is not yet active or tested against the Engine's current output. The app's validator rejects the producer packet when supplied directly, as confirmed by regression tests in `tests/fixtures/openfooty_candidate_review_packet_v1_witness.json`.

## 4. Retained Data and Feature Observations

### 4.1 Retained Data Scope
The project owner's binding scope (as per `config/project_scope.json`) limits active collection to the current season and the immediately preceding season. The model form window is defined as the last 10 matches, with the latest five carrying 60% weight and the preceding five carrying 40%.

**Evidence:**
- `config/project_scope.json` defines the `season_window` and `model_form` settings.
- `PROJECT_GUIDELINES.md` confirms the scope and the form window calculation.

### 4.2 Available Features for Model Scores
The retained data includes:
- **Team Performance:** Historical results and standings (from the previous season) which can be used to compute a basic form-based rating (e.g., points per game).
- **Identity:** Canonical team IDs and source links (from the identity registry).
- **Availability:** Squad/injury snapshots (from `NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md`), but no impact scores are currently computed.

**Limitation:** The retained data does not contain the granular, match-specific, or tactical-level observations (e.g., playing style, defensive structure, attacking approach) required to compute the seven model score fields. These would require new data collection or complex inference from existing statistics, which is outside the current scope of the Engine's producer code.

## 5. Minimum Safe Implementation Dependencies

The minimum safe implementation dependencies for the model score fields are:
1. **Stable Canonical Team IDs:** Required to correlate data across the two-season window. This is met by the E0 priority (Provider-neutral canonical team identity registry).
2. **Retained Form Data:** Required to compute `home_rating` and `away_rating`. This is met by the current retained data and the defined form window.
3. **Availability Evidence:** Required for `player_availability`. This is met by the E3 priority (Availability evidence timeline).

**Conclusion:** The dependencies for basic form and availability can be met from retained data. However, the dependencies for the tactical fields (`playing_style`, `defensive_structure`, `attacking_approach`, `tactical_compatibility`) are not met by the current retained data and would require new data collection or a new evidence source.

## 6. Final Determination

The Engine producer does not currently emit the seven model score fields. The producer contract is defined by the offline review packet, which lacks these fields. The app v2 compatibility adapter and strict gate are not yet implemented. The producer sets model_readiness to blocked, approved_evidence_ref to null, and prediction_action_ready to false. The minimum safe implementation dependencies (retained data) are met for identity and basic form, but the specific model score fields require new computation logic and are not currently test-covered.