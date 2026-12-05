# Readiness Policy Reclassification — Engine 2026-12-05

## Overview
This document defines the reclassification of readiness signals to separate source-data integrity (intrinsic to engine records) from downstream model usage requirements (extrinsic to source fidelity). The Engine v2 contract now exposes granular blockers and missing-field reasons without fabrication of missing canonical IDs, scores, or results.

## Reclassification Criteria

### 1. Intrinsic (Source/Fixture Integrity & Identity)
These requirements reside within the Data Engine as pre-conditions for data availability. Failure here blocks the record regardless of downstream needs.
- **Temporal Integrity:** Valid source-retrieval timestamps and timezone-aware kickoff evidence.
- **Canonical Identity:** Verified links between source records and canonical teams/fixtures.
- **Lifecycle Evidence:** Confirmed match status (scheduled, postponed, completed) through independent schedule registry.
- **Data Provenance:** Documented retrieval source, parser version, and immutable snapshot reference.

### 2. Extrinsic (Model Scoring/Learning)
These remain external to the Engine-only integrity scope; Engine v2 exposes these as `blocked` for internal model/app consumers.
- **Tactical/Statistical Aggregation:** Validated compatibility formulas and impact scoring.
- **Prediction/Training Readiness:** Authorized features, weighted scoring, and model-versioned calibration.
- **Result Matching:** Full result-completeness across required historical matches.

## Versioned Contract Shape (v2)
The engine emits a `fixture_readiness` assessment envelope distinct from `model_readiness`.
- `selection_ready`: Boolean; indicates record meets intrinsic integrity criteria.
- `blockers`: List[str]; granular list of diagnostic blockers for both categories (e.g., `team_identity_registry_missing`).
- `missing_fields`: Sorted list of missing diagnostic/evidence paths.

## Safeguards
- **No Imputation:** Missing histories or identity conflicts result in null profiles, never silent extensions or data filling.
- **Fail-Closed:** Any ambiguity in identity link or schedule corroboration triggers `DATA_AVAILABLE` status but `selection_ready=false`.
- **Read-Only:** No prediction-side write-back is permitted; records serve as evidence of unavailability, not instructions for state correction.