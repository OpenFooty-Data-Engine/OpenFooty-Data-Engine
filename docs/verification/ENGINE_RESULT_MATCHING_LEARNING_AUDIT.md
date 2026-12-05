# Engine Result Matching and Learning Audit

**Date:** 2026-12-02
**Status:** Audit of Retained Evidence and Current Implementation State

## 1. Executive Summary

This audit traces the sources of retained results, evaluates the current state of canonical fixture result matching, and assesses the readiness of evaluation and learning/training paths. The analysis is based on the project's binding scope, current data retention, and the status of identity and schedule review gates.

**Key Findings:**
- **Result Retention:** Results are retained from the current and previous seasons, sourced from public providers (e.g., OpenFootball). The retention is governed by the project scope and does not include older seasons.
- **Canonical Fixture Matching:** A mechanism to link a final result to the exact canonical fixture and store a prediction without ambiguous IDs is **not implemented**. The current state is characterized by a large number of unreviewed candidates (2,916) with null canonical fixture IDs and pending identity review.
- **Evaluation and Learning:** Evaluation and learning/training paths are **blocked**. The absence of approved canonical fixture links and the unresolved identity review gate prevent the activation of prediction features, training, and model-weight changes.

## 2. Retained Result Sources

### 2.1 Scope and Retention Policy
The project's binding scope, defined in `config/project_scope.json`, dictates that the engine collects and retains data for the **current season** and the **immediately preceding season** only. Older seasons are preserved for audit but are excluded from active collection and model scope.

- **Current Season:** Future and completed fixtures, results, standings, and available match statistics.
- **Previous Season:** Completed results and team performance data needed to establish pre-match features.

### 2.2 Evidence of Retained Results
The `docs/PROGRESS_TRACKER.md` provides evidence of the current state of retained results:

- **Offline Fixture Review Packet:** A human-review worksheet was expanded to 2,916 unique fixture rows across eight competitions (Bundesliga, Championship, Premier League, La Liga, Ligue 1, Serie A, Eredivisie, Primeira Liga). All rows remain `selection_ready=false`, with null canonical fixture IDs and pending identity review.
- **Source Status:** Raw source status counts across the 2,916 rows are 441 completed and 2,475 unknown.
- **Artifact References:** The review packet is derived from the retained OpenFootball artifact (run #46219666784, artifact #15293800014). The expanded worksheet is contained in artifact #15572103647.

### 2.3 Result Sources
Results are collected from public, provider-neutral sources. The project guidelines state that the engine must remain independent of the existing football prediction application and that integration is a later, read-only consumer task.

## 3. Canonical Fixture Result Matching

### 3.1 Current State: Unreviewed Candidates
The current state of canonical fixture matching is defined by the large pool of unreviewed candidates. The `docs/PROGRESS_TRACKER.md` details the status of these candidates:

- **Candidate Count:** 2,916 unique fixture rows across eight competitions.
- **Canonical IDs:** All 2,916 rows have null canonical fixture IDs (`null` in the CSV). No canonical fixture/team IDs, mappings, or schedule approvals have been created.
- **Identity Review:** All rows are pending identity review. The `P12.3 identity review gate` tests verify the official-membership evidence file's Git blob SHA and that no 11footy link has been inserted into the identity registry. Currently, 20 11footy source links remain candidates, with zero approved.
- **Schedule Lifecycle:** All rows have unknown schedule lifecycles. The `P12.1 catalogue pin` and `P12.3 identity review gate` work has not reconfirmed the current schedule for these candidates.
- **Timezone Assumptions:** All 2,916 rows have unreviewed timezone assumptions. The candidate builder's Europe/London interpretation is an assumption, not an independently source-reported timezone.

### 3.2 Implementation Status: Absent
A mechanism to link a final result to the exact canonical fixture and store a prediction without ambiguous IDs is **not implemented**. The `docs/PROGRESS_TRACKER.md` explicitly states:

- **P12.2 Retained Fixture Audit and SoS Recheck:** The offline integration regression test validates that there are 0 approved links, 380 unreviewed timezone assumptions, and null canonical fixture IDs.
- **P12.3 Identity Review Gate:** The tests confirm that no 11footy link has been inserted into the identity registry, and the current state is a verified **contract boundary**, not a completed producer-to-consumer adapter.

### 3.3 Blocking Factors
The absence of a canonical matching mechanism is blocked by:
1.  **Identity Review Gate (P12.3):** The identity registry requires two distinct reviewer IDs for any future approved `11footy` source link. Existing non-11footy source-link approvals retain their prior single-reviewer contract, but no new approvals are being made.
2.  **Schedule Reconfirmation:** The `P12.1 catalogue pin` and `P12.3 identity review gate` have not reconfirmed the current schedule for the 2,916 candidates. The `latest canonical SoS offline build` (run #46812832011) reports 0 emitted features, confirming the current identity-link blocker.

## 4. Evaluation and Learning/Training Paths

### 4.1 Current State: Blocked
Evaluation and learning/training paths are **blocked**. The `docs/PROGRESS_TRACKER.md` and `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` provide evidence of this blockage.

- **P12 Overall Status:** The `P12 coordinated two-repository implementation update` states that prediction readiness remains **BLOCKED**. No source-to-canonical mapping has been approved and no fixture-scoped optional feature payload is currently eligible.
- **Explicit Exclusions:** The `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` explicitly excludes prediction-feature activation, training, prediction, and model-weight changes.
- **Contract Boundary:** The `docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md` confirms that the current state is a verified contract boundary, not a completed producer-to-consumer adapter. The app's picker requires a different contract (`openfooty-fixture-selection-catalogue-v2`) that is not wire-compatible with the engine's review packet.

### 4.2 Implementation Status: Absent
The following components are absent or not yet implemented:

- **Canonical Result Linking:** A mechanism to link a final result to the exact canonical fixture is absent.
- **Prediction Storage:** A mechanism to store a prediction for a canonical fixture is absent.
- **Feature Activation:** The activation of prediction features for the 2,916 unreviewed candidates is absent.
- **Training and Model Weights:** The training of models and the changing of model weights are absent.

### 4.3 Blocking Factors
The absence of evaluation and learning paths is blocked by:
1.  **Unresolved Identity Review Gate:** The absence of approved canonical fixture links prevents the activation of prediction features.
2.  **Unresolved Schedule Reconfirmation:** The unknown schedule lifecycles for the 2,916 candidates prevent the use of their data for evaluation and training.
3.  **Contract Boundary:** The lack of a completed producer-to-consumer adapter prevents the flow of data to the prediction app for evaluation.

## 5. Conclusion

The audit confirms that while the engine successfully retains results from the current and previous seasons, the path to canonical fixture result matching and subsequent evaluation/learning is currently blocked. The primary blockers are the unresolved identity review gate and the lack of schedule reconfirmation for the large pool of unreviewed candidates. Until these gates are passed and a completed adapter is implemented, prediction, training, and model-weight changes cannot proceed.