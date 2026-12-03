# Phase A Owner Decision Worksheet
**Date:** 2026-12-02
**Milestone A Integrity Baseline:** Milestone A (Current)
**Status:** Draft awaiting Owner Review

## 1. Project Scope and Season Boundaries

**Current State:** The project owner has established a binding season scope in PROJECT_GUIDELINES.md and config/project_scope.json. The scope is limited to the current season and the immediately preceding season. Older seasons are preserved for audit but are outside active collection and model scope.

**Technical Findings:**
- The current season scope includes future fixtures, completed fixtures, results, standings, available match statistics, and team performance.
- The previous season scope includes completed results, team performance, and match statistics where available.
- The project owner has explicitly confirmed redistribution and commercial use on 30 November 2026.

**Pending Owner Decisions:**
- None. The scope is already defined and binding.

## 2. Model Form and Data Imputation

**Current State:** The project owner has defined a 10-match form window with 60% weight for the latest five matches and 40% for the preceding five matches. The policy explicitly forbids imputation or silent extension beyond the two-season scope.

**Technical Findings:**
- The form window is implemented in config/project_scope.json.
- The policy against imputation is enforced in the model configuration.
- The current state of the engine and app does not support any form-based prediction or feature activation.

**Pending Owner Decisions:**
- None. The form policy is already defined and binding.

## 3. Identity and Source Linking

**Current State:** The engine has a provider-neutral canonical team identity registry. The identity-registry schema and validator now require two distinct reviewer IDs for any future approved `11footy` source link. Existing non-11footy source-link approvals retain their prior single-reviewer contract.

**Technical Findings:**
- The identity registry is a technical component, not a production-ready mapping.
- The current state of the engine and app does not support any identity-based prediction or feature activation.
- The contract boundary between the engine's offline review packet and the app's selection catalogue must be respected.

**Pending Owner Decisions:**
- None. The identity registry is a technical component, not a production-ready mapping.

## 4. Contract Boundary and Integration

**Current State:** The engine's offline review workflow emits `openfooty-fixture-candidate-review-packet-v1`. The app's picker accepts a different contract: `openfooty-fixture-selection-catalogue-v2`. These contracts are not wire-compatible.

**Technical Findings:**
- The contract boundary is a verified producer and consumer contract.
- The current state is a verified contract boundary, not a completed producer-to-consumer adapter.
- A future adapter requires an explicitly agreed mapping and policy for request correlation, freshness limits, current schedule reconfirmation, and the lifecycle evidence needed by the app.

**Pending Owner Decisions:**
- None. The contract boundary is a verified producer and consumer contract.

## 5. Non-Collection Engineering Priorities

**Current State:** The project owner has defined a set of non-collection engineering priorities in NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md. These priorities cover implementation, validation, and integration that can proceed from the current checkout, retained evidence, existing artifacts, and offline tests.

**Technical Findings:**
- The priorities include E0 (Provider-neutral canonical team identity registry), E1 (Layer 7 statistics semantics and validation), E2 (Layer 6 standings validation), E3 (Availability evidence timeline), E4 (Competition evidence matrix), and E5 (Offline reliability and provenance).
- The priorities are technical, not a legal review.
- The priorities do not require, dispatch, or wait for a new natural collection run.

**Pending Owner Decisions:**
- None. The priorities are technical, not a legal review.

## 6. Summary of Pending Owner Decisions

- None. All scope, form, identity, and contract boundary decisions are already defined and binding. The worksheet is a record of the current state and pending decisions, which are none.