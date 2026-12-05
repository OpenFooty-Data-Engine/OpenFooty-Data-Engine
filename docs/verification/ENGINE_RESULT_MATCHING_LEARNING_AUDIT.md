# Engine Result Matching and Learning Audit

**Date:** 2026-12-02
**Status:** Read-Only Verification
**Scope:** Retained result sources, canonical fixture matching, evaluation and learning paths.

## 1. Retained Result Sources

### 1.1 Source Retention and Provenance
- **Evidence:** Retained OpenFootball artifacts (e.g., `15293800014`) and offline review packets (`openfooty-fixture-candidate-review-packet-v1`) are stored as evidence.
- **Implementation:** The engine preserves source-native identifiers and original source evidence. No provider calls, DB writes, or synthetic results are performed.
- **Status:** **Implemented**. The project guidelines explicitly mandate preservation of provenance and source evidence.

### 1.2 Result Data Capture
- **Evidence:** The `PROJECT_GUIDELINES.md` specifies capturing home/away scores, status, and source URL for results.
- **Implementation:** The offline review packet includes raw source status counts (e.g., 441 completed, 2,475 unknown) and preserves these counts without modification.
- **Status:** **Implemented**. The review packet serves as a read-only snapshot of captured result data.

## 2. Canonical Fixture Result Matching

### 2.1 Identity Registry and Matching
- **Evidence:** The `NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` outlines the E0 task for a provider-neutral canonical team identity registry.
- **Implementation:** The identity-registry schema and validator are implemented (Engine PR #1118). They require two distinct reviewer IDs for approved `11footy` source links and reject whitespace-normalized duplicates.
- **Status:** **Implemented**. The registry provides a stable namespace for canonical team IDs, but no links have been approved (zero approved links in the current state).

### 2.2 Fixture Identity and Schedule Confirmation
- **Evidence:** The `PROGRESS_TRACKER.md` reports that 2,916 unique fixture rows remain `selection_ready=false`, with identity review pending and schedule lifecycle unknown.
- **Implementation:** The offline integration regression test (Engine PR #1120) validates candidate snapshots against build reports, confirming the presence of null canonical fixture IDs and unreviewed timezone assumptions.
- **Status:** **Implemented (Partial)**. The matching infrastructure is in place, but the current state is a candidate queue with no approved links or schedule confirmations.

### 2.3 Contract Boundary and Wire Compatibility
- **Evidence:** The `OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md` documents the distinct contracts for the engine's review packet and the app's selection catalogue.
- **Implementation:** The app's v2 validator explicitly rejects the producer packet when supplied directly. The contracts are not wire-compatible.
- **Status:** **Implemented**. The boundary is verified and enforced by tests.

## 3. Evaluation and Learning/Training Paths

### 3.1 Evaluation and Validation
- **Evidence:** The `NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` outlines E1 (statistics semantics), E2 (standings validation), and E4 (competition evidence matrix) as offline validation tasks.
- **Implementation:** These tasks are defined and are intended to use only retained evidence. The current state includes offline qualification tests and regression tests.
- **Status:** **Implemented (Infrastructure)**. The validation framework is established, but the specific reports (e.g., for statistics) are pending completion.

### 3.2 Prediction and Model Weights
- **Evidence:** The `PROJECT_GUIDELINES.md` states the engine must remain independent of the prediction application and that integration is a later, read-only consumer task.
- **Implementation:** No prediction features are activated, and no model weights or TVD are changed. The `PROGRESS_TRACKER.md` confirms no predictions or training occurred.
- **Status:** **Absent**. The engine does not perform prediction or training.

### 3.3 Form Calculation and Season Scope
- **Evidence:** The `PROJECT_GUIDELINES.md` and `config/project_scope.json` define a model form window of 10 matches (60% latest five, 40% preceding five) and a two-season active scope.
- **Implementation:** The form window and season scope are configured. The `PROGRESS_TRACKER.md` notes that the form window is retained but not yet applied to a live prediction model.
- **Status:** **Implemented (Configuration)**. The parameters are defined, but the application to a live model is absent.

## 4. Ambiguous ID Linking and Data Integrity

### 4.1 Ambiguous ID Linking
- **Evidence:** The `PROGRESS_TRACKER.md` reports 51 blocked kickoff conflicts and 380 unreviewed timezone assumptions.
- **Implementation:** The identity-registry schema and validator reject whitespace-normalized duplicates. The offline tests confirm the presence of null canonical IDs and blockers.
- **Status:** **Implemented (Guardrails)**. The system has guardrails to prevent ambiguous linking, but the current state contains unresolved conflicts.

### 4.2 Data Integrity and Imputation
- **Evidence:** The `PROJECT_GUIDELINES.md` mandates preserving missing coverage and not imputing values.
- **Implementation:** The `config/project_scope.json` explicitly sets `missing_data_policy` to "Preserve missing coverage; do not impute or silently extend beyond the two-season scope."
- **Status:** **Implemented**. The policy is enforced in configuration and tests.

## 5. Summary of Implementation vs. Absence

| Feature | Status | Notes |
|---|---|---|
| Retained Result Sources | Implemented | Evidence preserved via offline packets. |
| Canonical Team Identity Registry | Implemented | Schema and validator present; no links approved. |
| Canonical Fixture Matching | Implemented (Partial) | Infrastructure present; no approved links or schedule confirmations. |
| Contract Boundary | Implemented | Verified and enforced by tests. |
| Evaluation Framework | Implemented (Infrastructure) | Offline tests and validation tasks defined. |
| Prediction & Model Weights | Absent | Engine is independent; no training or prediction. |
| Form Calculation | Implemented (Configuration) | Parameters defined; not applied to live model. |
| Ambiguous ID Linking | Implemented (Guardrails) | Conflicts exist but are blocked and tracked. |
| Data Integrity (Imputation) | Implemented | Policy enforced; no silent corrections. |

## 6. Conclusion

The OpenFooty Data Engine has implemented the infrastructure for retaining result sources, establishing a canonical identity registry, and defining a contract boundary with the prediction app. However, the current state is a read-only verification and audit phase. No canonical fixture links have been approved, no predictions have been generated, and no training has occurred. The system is designed to prevent ambiguous ID linking and data imputation, and these guardrails are active. The evaluation and learning paths are defined in configuration and pending the completion of offline validation tasks.