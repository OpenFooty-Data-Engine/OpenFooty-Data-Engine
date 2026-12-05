# Engine Model Component Evidence Gap Audit

**Audit Date:** 2026-12-02
**Scope:** Source-level audit of seven model score fields required by the app: `home_rating`, `away_rating`, `player_availability`, `playing_style`, `defensive_structure`, `attacking_approach`, `tactical_compatibility`.
**Producer Version:** Engine v2
**Consumer Version:** App v2

## 1. Field Status Report

| Field | Defined | Computed | Emitted | Approved | Provenance-Backed | Test-Covered | Evidence Source | Notes |
|---|---|---|---|---|---|---|---|---|
| `home_rating` | No | No | No | No | No | No | None | Not found in producer response schema or retained datasets. | 
| `away_rating` | No | No | No | No | No | No | None | Not found in producer response schema or retained datasets. | 
| `player_availability` | No | No | No | No | No | No | None | Not found in producer response schema or retained datasets. | 
| `playing_style` | No | No | No | No | No | No | None | Not found in producer response schema or retained datasets. | 
| `defensive_structure` | No | No | No | No | No | No | None | Not found in producer response schema or retained datasets. | 
| `attacking_approach` | No | No | No | No | No | No | None | Not found in producer response schema or retained datasets. | 
| `tactical_compatibility` | No | No | No | No | No | No | None | Not found in producer response schema or retained datasets. | 

## 2. Producer Response Schema and Validator

- **Schema File:** Not found in the provided evidence. The `PROJECT_GUIDELINES.md` and `config/project_scope.json` do not reference a producer response schema.
- **Validator:** No evidence of a producer-side validator for the model score fields was found.

## 3. Retained Datasets and Feature Observations

- **Retained Artifacts:** Evidence from `docs/PROGRESS_TRACKER.md` and `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` indicates the Engine is in a state of identity review and offline validation. The `openfooty-fixture-candidate-review-packet-v1` contains `selection_ready=false`, null canonical IDs, and pending identity review.
- **Feature Observations:** The retained evidence (e.g., `fixture_human_review.csv`) contains basic fixture data (IDs, teams, status) but lacks the granular features required for the model score fields. The `PROGRESS_TRACKER.md` notes 0 emitted features in the latest canonical SoS offline build.

## 4. App v2 Compatibility Adapter and Strict Gate

- **Adapter:** No evidence of an app-side adapter for the model score fields was found. The `docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md` describes a contract boundary between the engine's review packet and the app's selection catalogue, but does not mention the model score fields.
- **Strict Gate:** No evidence of a strict gate for the model score fields was found.

## 5. Producer Readiness State

- **model_readiness:** The `PROGRESS_TRACKER.md` states: "P12 overall: TECHNICAL INTERFACES AND VALIDATORS ADVANCED; prediction readiness remains BLOCKED."
- **approved_evidence_ref:** The `PROGRESS_TRACKER.md` states: "No provider calls, new collection, identity approvals, canonical fixture IDs, predictions or training occurred."
- **prediction_action_ready:** The `PROGRESS_TRACKER.md` states: "prediction readiness remains BLOCKED."

## 6. Minimum Safe Implementation Dependencies

- **Retained Data:** The retained datasets do not contain the necessary features (e.g., player availability, playing style, tactical structure) to compute the model score fields.
- **Dependencies:** The implementation of these fields would require new data collection, feature engineering, and model computation, which are outside the current scope of the Engine's offline review and validation tasks.

## 7. Conclusion

The Engine producer does not currently define, compute, emit, approve, or test the seven model score fields. The producer is in a blocked state for prediction readiness. The minimum safe implementation dependencies from retained data are not met for these fields. A successful implementation would require a significant expansion of the Engine's data collection and feature engineering capabilities.