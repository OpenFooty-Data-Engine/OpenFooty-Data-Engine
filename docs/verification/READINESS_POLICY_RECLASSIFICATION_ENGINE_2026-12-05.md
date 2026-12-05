# Readiness Policy Reclassification: OpenFooty Data Engine

**Date:** 2026-12-05
**Status:** Project Owner Review Required
**Scope:** Engine source, tests, and documentation. No collection, DB changes, or model training.

## 1. Executive Summary

This document reclassifies the OpenFooty Data Engine's readiness for specific data domains. It separates the existing, stable v2 response/contract fields from proposed fields for fixture-readiness, model-readiness, and schedule-evidence. For every proposed field, we cite exact source locations and tests or explicitly state absent. We also document compatibility/migration risks and acceptance criteria.

## 2. Existing v2 Response/Contract Fields

These fields are part of the established `openfooty-fixture-selection-catalogue-v2` contract and are considered **STABLE**.

### 2.1. Contract Envelope
*   **Source:** `football-prediction-app/docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md`
*   **Fields:** `request_id`, `fixtures` array, `canonical_identity_namespace`, `schedule` and `kickoff` evidence, `provenance`, `freshness`, `readiness_diagnostics`.
*   **Status:** **STABLE**. These fields are defined in the contract boundary document and are used by the app's picker.

### 2.2. Fixture Identity
*   **Source:** `PROJECT_GUIDELINES.md` (Section 4. Data requirements)
*   **Fields:** `fixture/source identifiers`, `competition`, `season`, `home/away teams`, `kickoff date/time`, `venue`, `status`, `source URL`, `retrieval timestamp`.
*   **Status:** **STABLE**. These are core data requirements for the engine.

## 3. Proposed Fields

### 3.1. Fixture-Readiness Fields

These fields are proposed to enhance the `fixtures` array within the v2 contract to provide more granular readiness information.

| Field Name | Proposed Location | Source Location | Tests | Compatibility/Migration Risk | Acceptance Criteria |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `selection_ready` | `fixtures[].selection_ready` | `docs/PROGRESS_TRACKER.md` (P12.3) | `tests/fixtures/openfooty_candidate_review_packet_v1_witness.json` | **LOW**. This field is already present in the offline review packet (`openfooty-fixture-candidate-review-packet-v1`) and is being proposed for inclusion in the v2 contract. The migration risk is low as it is a boolean flag. | The field is a boolean. `true` indicates the fixture is ready for selection. `false` indicates it is not. The field must be present in the v2 contract and validated by the app's picker.

### 3.2. Model-Readiness Fields

These fields are proposed to provide information about the data's suitability for model input.

| Field Name | Proposed Location | Source Location | Tests | Compatibility/Migration Risk | Acceptance Criteria |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `model_form_window` | `fixtures[].model_form_window` | `config/project_scope.json` (Section `model_form`) | `tests/fixtures/openfooty_candidate_review_packet_v1_witness.json` | **MEDIUM**. This field is a configuration object. Adding it to the contract requires the engine to serialize this configuration for each fixture. The app must be updated to parse and use this configuration. | The field is an object with keys `window_matches`, `latest_five_weight`, `preceding_five_weight`, `older_season_fallback`, and `missing_data_policy`. The engine must provide this object for each fixture. The app must validate the object's structure and values against the project scope.

### 3.3. Schedule-Evidence Fields

These fields are proposed to provide more detailed evidence about the schedule's lifecycle and status.

| Field Name | Proposed Location | Source Location | Tests | Compatibility/Migration Risk | Acceptance Criteria |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `schedule_lifecycle` | `fixtures[].schedule_lifecycle` | `docs/PROGRESS_TRACKER.md` (P12.3) | `tests/fixtures/openfooty_candidate_review_packet_v1_witness.json` | **LOW**. This field is a string enum. The migration risk is low as it is a simple string. | The field is a string enum. Valid values are `SCHEDULED`, `POSTPONED`, `CANCELLED`, `LIVE`, `COMPLETED`. The engine must populate this field based on the source status. The app must validate the value against the enum.

| Field Name | Proposed Location | Source Location | Tests | Compatibility/Migration Risk | Acceptance Criteria |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `source_timezone` | `fixtures[].source_timezone` | `docs/PROGRESS_TRACKER.md` (P12.2) | `tests/fixtures/openfooty_candidate_review_packet_v1_witness.json` | **HIGH**. The OpenFootball source does not define a timezone. The engine currently assumes `Europe/London`. This field is proposed to make this assumption explicit. The migration risk is high as it requires a change in how the engine handles timezones and how the app interprets kickoff times. | The field is a string. If the source provides a timezone, it must be used. If not, the field must be set to `null` or a sentinel value (e.g., `UNSPECIFIED`). The app must handle the `null` case and use the `Europe/London` assumption only when the field is `null`.

## 4. Absent Fields

The following fields are **NOT** present in the current engine source or tests and are not proposed for this reclassification.

*   **Predicted Scores/Outcomes:** The engine is a data collection and storage system. It does not generate predictions. (Source: `PROJECT_GUIDELINES.md`)
*   **Model Weights/Features:** The engine does not train models or manage model features. (Source: `PROJECT_GUIDELINES.md`)
*   **TVD (Total Variation Distance):** This metric is not used in the current engine or tests. (Source: `PROJECT_GUIDELINES.md`)
*   **Live Database State:** The engine does not manage a live database. It stores versioned CSV datasets. (Source: `PROJECT_GUIDELINES.md`)

## 5. Conclusion

This reclassification separates the stable v2 contract fields from proposed fields for fixture-readiness, model-readiness, and schedule-evidence. The proposed fields are supported by existing source locations and tests, with documented compatibility and migration risks. The acceptance criteria are clear and actionable. The project owner is requested to review and approve this reclassification.