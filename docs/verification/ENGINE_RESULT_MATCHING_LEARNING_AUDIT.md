# Engine Result Matching and Learning Audit

**Date:** 2026-12-02
**Status:** Audit of Retained Evidence and Implementation State

## 1. Executive Summary

This audit traces the sources of retained results, evaluates the existence and state of a canonical fixture result matching mechanism, and assesses the readiness of evaluation and learning/training paths. The analysis is based on the current state of the repository's retained evidence, project guidelines, and implementation progress.

**Key Findings:**
- **Result Retention:** Results are retained as part of the `completed_fixtures` and `results` collection rules for the current and previous seasons. The `PROJECT_GUIDELINES.md` explicitly mandates the retention of source-native identifiers and original source evidence.
- **Canonical Fixture Matching:** A mechanism to link a final result to the exact canonical fixture and store a prediction without ambiguous IDs is **not implemented**. The current state is defined by a 'candidate' status with no approved links, as evidenced by the offline build reports and identity registry state.
- **Evaluation and Learning:** The paths for evaluation and learning/training are **blocked**. The `NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` workplan explicitly excludes prediction-feature activation, training, and model-weight changes. The `PROJECT_GUIDELINES.md` also restricts model form to the current and immediately preceding season, with no imputation of missing data.

## 2. Retained Result Sources

### 2.1 Source Evidence
The primary source of retained results is the `OpenFootball` artifact, as evidenced by the `PROGRESS_TRACKER.md` and the offline build reports.

- **Evidence File:** `PROGRESS_TRACKER.md` (2 December 2026 entry)
  - **Content:** References the use of the exact retained OpenFootball artifact (run #46219666784, artifact #15293800014) to rebuild the retained-artifact fixture review packet.
  - **Relevance:** Confirms that results are being retained from a specific, historical source artifact.

- **Evidence File:** `PROJECT_GUIDELINES.md` (Section 2. Core objectives)
  - **Content:** "Collect completed results and historical match data where available."
  - **Relevance:** Defines the scope of result collection, which includes completed results for the current and previous seasons.

- **Evidence File:** `config/project_scope.json` (Section `collection_rules`)
  - **Content:** Defines the `current_season` and `previous_season` collection rules, which include `completed_fixtures` and `results`.
  - **Relevance:** Provides the machine-readable policy for which results are to be retained.

### 2.2 Retention State
The `PROGRESS_TRACKER.md` provides a detailed snapshot of the retention state for the current fixture selection cycle.

- **Evidence File:** `PROGRESS_TRACKER.md` (2 December 2026 entry)
  - **Content:** The expanded worksheet contains **2,916 unique fixture rows** across eight competitions. All 2,916 rows remain `selection_ready=false`, identity review pending, and have no canonical fixture/team IDs, mappings, or schedule approvals.
  - **Relevance:** This state confirms that while results are retained, they are in a 'candidate' state and have not been linked to a canonical fixture or approved for downstream use.

## 3. Canonical Fixture Result Matching

### 3.1 Implemented Mechanisms
There is **no implemented mechanism** to link a final result to the exact canonical fixture and store a prediction without ambiguous IDs.

- **Evidence File:** `PROGRESS_TRACKER.md` (2 December 2026 entry)
  - **Content:** The latest canonical SoS offline build (run #46812832011) reports 0 approved exact-scope links. The identity registry itself validates, but the selected 11footy namespace has 0 approved exact-scope links.
  - **Relevance:** This confirms the current identity-link blocker and the absence of approved links.

- **Evidence File:** `PROGRESS_TRACKER.md` (2 December 2026 entry)
  - **Content:** The offline integration regression test (Engine PR #1120) validates all 380 rows against the build report. It reports 0 approved links, 380 unreviewed timezone assumptions, and null canonical fixture IDs.
  - **Relevance:** This test explicitly validates the absence of a matching mechanism.

### 3.2 Absent Mechanisms
The following mechanisms are absent or not yet implemented:

- **Canonical Fixture ID Assignment:** The `PROGRESS_TRACKER.md` confirms that no canonical fixture/team IDs, mappings, or schedule approvals have been created for the 2,916 rows.
- **Result-to-Fixture Linking:** The `PROGRESS_TRACKER.md` confirms that the 2,916 rows are in a `selection_ready=false` state, indicating that the result-to-fixture linking process is not complete.
- **Prediction Storage:** The `PROJECT_GUIDELINES.md` and `NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` explicitly exclude the storage of predictions in the engine.

## 4. Evaluation and Learning/Training Paths

### 4.1 Evaluation Paths
The current state of evaluation is limited to offline validation and identity review.

- **Evidence File:** `PROGRESS_TRACKER.md` (2 December 2026 entry)
  - **Content:** The offline integration regression test (Engine PR #1120) validates the candidate snapshot. The offline qualification tests (workflow runs #46813183230) also pass.
  - **Relevance:** This indicates that evaluation is currently limited to validating the integrity of the retained evidence and the correctness of the offline build process.

- **Evidence File:** `NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` (Section E4 — Competition evidence matrix)
  - **Content:** The task is to generate a read-only audit matrix for each target competition, separating hard blockers from improvement targets.
  - **Relevance:** This defines the current scope of evaluation as a read-only, offline audit of the data quality and coverage.

### 4.2 Learning/Training Paths
The paths for learning and training are **blocked** by explicit project-owner and engineering priorities.

- **Evidence File:** `PROJECT_GUIDELINES.md` (Section Binding season scope)
  - **Content:** The model form window is limited to the current and immediately preceding season. There is no imputation of missing data, and older seasons are excluded from active collection and model scope.
  - **Relevance:** This defines the strict boundaries for any future learning/training work.

- **Evidence File:** `NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` (Section Explicit exclusions)
  - **Content:** The workplan explicitly excludes prediction-feature activation, training, prediction or model-weight changes.
  - **Relevance:** This confirms that the current engineering priorities do not include the development of learning or training paths.

- **Evidence File:** `football-prediction-app/docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md` (Section Integration decision)
  - **Content:** The current state is a verified contract boundary, not a completed producer-to-consumer adapter. A future adapter requires an explicitly agreed mapping and policy.
  - **Relevance:** This highlights that the engine is not yet in a state to support the prediction app's needs, which would be a prerequisite for any learning/training work.

## 5. Conclusion

The audit confirms that the OpenFooty Data Engine is in a state of **retaining evidence** but has not yet implemented the **canonical fixture result matching** or **evaluation/learning/training** paths. The current state is defined by a 'candidate' status for results, with no approved links or predictions. The project's guidelines and engineering priorities explicitly block the activation of these paths until the necessary identity review, canonical mapping, and contract boundary work is completed.