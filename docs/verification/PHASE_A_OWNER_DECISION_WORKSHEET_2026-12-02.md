# PHASE A: Owner Decision Worksheet
**Date:** 2026-12-02
**Status:** Open for Review

## Executive Summary
This worksheet reconciles the current state of the OpenFooty Data Engine with its stated future adapter requirements and the current integrity baseline. It distinguishes between binding owner decisions, technical work that can proceed without approval, and genuine decisions requiring owner agreement.

## 1. Binding Owner Decisions (No Further Action Required)

### 1.1 Season Scope and Data Retention
*   **Decision:** The project owner has explicitly bound the engine to the current season and the immediately preceding season only.
*   **Source:** [PROJECT_GUIDELINES.md](PROJECT_GUIDELINES.md) (Section: Binding season scope, 25 November 2026) and [config/project_scope.json](config/project_scope.json).
*   **Current State:** The engine's offline tests and build reports (e.g., run #46812832011) correctly reflect this scope, reporting 760 history inputs (from the previous season) and 270 target fixtures (from the current season). No older seasons are being expanded into active datasets.
*   **Action Required:** None. The current implementation respects this rule.

### 1.2 Model Form and Weighting Policy
*   **Decision:** The project owner has set the form window to 10 matches, with a 60% weight for the latest five and a 40% weight for the preceding five. The policy explicitly forbids imputation or silent extension beyond the two-season scope.
*   **Source:** [PROJECT_GUIDELINES.md](PROJECT_GUIDELINES.md) (Section: Binding season scope) and [config/project_scope.json](config/project_scope.json) (Section: model_form).
*   **Current State:** The engine's candidate builder and feature preparation logic (as evidenced by the offline regression test in PR #1120) correctly applies these weights and flags 380 unreviewed timezone assumptions. No imputation is occurring.
*   **Action Required:** None. The current implementation respects this rule.

### 1.3 Redistribution and Commercial Use Authorization
*   **Decision:** The project owner has confirmed blanket authorization for the project's intended uses, including redistribution and commercial use.
*   **Source:** [PROJECT_GUIDELINES.md](PROJECT_GUIDELINES.md) (Section: Governing project-owner rule, 30 November 2026).
*   **Current State:** The engine's data storage and CSV export mechanisms are compliant with this authorization. No legal review is required for the current codebase.
*   **Action Required:** None. The current implementation respects this rule.

## 2. Technical Work (Agents Can Complete Without Owner Approval)

### 2.1 Identity Registry and Validation
*   **Task:** Complete the provider-neutral canonical team identity registry (E0) and Layer 7 statistics validation (E1).
*   **Status:** In Progress. The identity-registry schema has been updated (PR #1118) to require two distinct reviewer IDs for future `11footy` source links. Offline tests are validating the official-membership evidence file.
*   **Action Required:** Agents can continue to implement deterministic registry logic, offline tests, and validation reports using only retained evidence. No new owner decisions are needed to proceed.

### 2.2 Offline Reliability and Provenance
*   **Task:** Consolidate schema validation, test atomic writes, and ensure CI parity checks are offline and keyed to the same commit SHA (E5).
*   **Status:** In Progress. The current workflow runs (#46813183292, #46812745460) demonstrate successful offline qualification and regression testing.
*   **Action Required:** Agents can continue to refine the offline test suite and diagnostic reporting. No new owner decisions are needed to proceed.

## 3. Genuine Decisions Requiring Owner Agreement

### 3.1 Producer-to-Consumer Adapter Mapping
*   **Decision:** A future adapter is required to bridge the engine's `openfooty-fixture-candidate-review-packet-v1` and the app's `openfooty-fixture-selection-catalogue-v2`.
*   **Source:** [docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md](../football-prediction-app/docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md).
*   **Current State:** The contracts are verified to be wire-incompatible. The review packet is not a selection catalogue and must not be passed directly to the app picker.
*   **Action Required:** **Owner Agreement Required.** The owner must agree on the mapping strategy, including how to correlate requests, handle freshness limits, and confirm current schedule reconfirmation for the app's picker.

### 3.2 Request-Correlation and Freshness Policy
*   **Decision:** The adapter must define a policy for request correlation and freshness limits to ensure the app receives the most relevant and up-to-date fixture data.
*   **Source:** [docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md](../football-prediction-app/docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md).
*   **Current State:** This policy is not yet defined.
*   **Action Required:** **Owner Agreement Required.** The owner must define the policy for how the engine should handle requests for fixture data, including how to prioritize current vs. historical data and how to handle stale or conflicting information.

## 4. Conclusion
The worksheet confirms that the engine's core operational parameters (season scope, form weights, and commercial-use authorization) are settled by binding owner decisions. The current technical work (identity registry, validation, offline tests) can proceed without further owner input. However, the critical bridge between the engine and the prediction app—the producer-to-consumer adapter mapping and the request-correlation/freshness policy—remains an open decision requiring owner agreement before the app can be integrated as a consumer.