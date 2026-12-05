# Readiness Policy Reclassification Report — 2026-12-05

## Overview
This document outlines the structural separation between the existing `openfooty-fixture-selection-catalogue-v2` contract fields (required for app consumption) and the proposed readiness-verification fields required to transition from 'candidate' to 'production-ready' status. 

**Note:** This is a documentation-only reclassification. No code, provider collection, or model weight changes are implemented by this report.

---

## 1. Existing v2 Contract Fields (App-Consumer Requirements)
These fields are defined by the current `openfooty-fixture-selection-catalogue-v2` schema required by the `football-prediction-app` picker. They represent the minimum envelope for a selection catalogue.

| Field | Description | Source/Test Reference |
|---|---|---|
| `request_id` | Correlation ID for the selection request. | `docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md` |
| `fixtures` | Array of fixture objects. | `docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md` |
| `canonical_identity_namespace` | The namespace for approved team identities. | `docs/PROGRESS_TRACKER.md` (P12.3) |
| `schedule_evidence` | Provenance of kickoff times. | `docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md` |
| `provenance` | Source-native identifiers and retrieval metadata. | `PROJECT_GUIDELINES.md` (Section 4) |
| `freshness` | Timestamped freshness of the data batch. | `docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md` |
| `readiness_diagnostics` | Metadata regarding validation status. | `docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md` |

---

## 2. Proposed Readiness Fields (Engine-Producer Verification)
To move a fixture from `selection_ready=false` to `true`, the following evidence-backed fields must be populated. These are currently **absent** from the active production pipeline.

### 2.1 Fixture-Readiness Fields
Focus: Identity and structural integrity.

| Proposed Field | Description | Source/Test Reference | Acceptance Criteria |
|---|---|---|---|
| `canonical_team_id` | Verified mapping of source-native IDs to stable engine IDs. | `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` (E0) | Deterministic registry join; no speculative links. |
| `identity_reviewer_ids` | Dual-reviewer signature for 11footy source links. | `docs/PROGRESS_TRACKER.md` (P12.1) | Two distinct, non-whitespace-normalized IDs present. |
| `competition_season_id` | Verified season identity from catalogue. | `config/project_scope.json` | Matches `diagnostics/competition_season_scope_catalogue_*.json`. |

### 2.2 Model-Readiness Fields
Focus: Feature availability and statistical stability.

| Proposed Field | Description | Source/Test Reference | Acceptance Criteria |
|---|---|---|---|
| `form_window_coverage` | Verification that 10 matches (60/40 split) are available. | `config/project_scope.json` (model_form) | No 'missing coverage' flags for the 2-season window. |
| `stat_semantic_validity` | Verification of metric units and denominators. | `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` (E1) | Reproducible JSON report with exact denominators. |
| `availability_status` | Timestamped squad/injury observation state. | `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` (E3) | Distinguishes NOT_REPORTED from UNKNOWN. |

### 2.3 Schedule-Evidence Fields
Focus: Temporal accuracy and timezone certainty.

| Proposed Field | Description | Source/Test Reference | Acceptance Criteria |
|---|---|---|---|
| `source_timezone_utc` | Explicitly reported timezone from source. | `docs/PROGRESS_TRACKER.md` (P12.2) | Non-null; replaces 'Europe/London' assumption. |
| `kickoff_verification_status` | Status of official clock cross-check. | `docs/PROGRESS_TRACKER.md` (P12.2) | Verified against official reference (not broadcaster-only). |

---

## 3. Risk Assessment & Migration

### 3.1 Compatibility Risks
- **Contract Mismatch:** The `openfooty-fixture-candidate-review-packet-v1` is not wire-compatible with the v2 catalogue. Attempting to pass proposed readiness fields directly to the app without an adapter will trigger validator rejection (as witnessed in `tests/fixtures/openfooty_candidate_review_packet_v1_witness.json`).
- **Identity Churn:** Transitioning to `canonical_team_id` requires a stable registry. Any change in the identity registry (E0) during migration may invalidate existing candidate links.

### 3.2 Migration Strategy
1. **Phase 1 (Current):** Maintain the boundary. Use the review packet for human auditing of evidence.
2. **Phase 2 (Proposed):** Implement the Engine-to-App Adapter. This adapter will consume the 'Proposed Readiness Fields' and transform them into the 'Existing v2 Contract Fields'.
3. **Phase 3 (Target):** Enable automated promotion of fixtures once all 'Proposed' fields meet 'Acceptance Criteria'.