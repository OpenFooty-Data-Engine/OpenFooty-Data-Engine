# OpenFooty Data Engine — Readiness Policy Reclassification Report (5 December 2026)

## 1. Executive Summary

This report establishes a rigorous separation between **existing v2 response and contract fields** (currently implemented and tested across the engine and app boundary) and **proposed fields** governing fixture-readiness, model-readiness, and schedule-evidence. 

Per project guidelines and governing scope decisions (specifically `config/project_scope.json` and `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md`), this document is **report-only**. No natural collection runs, provider calls, database migrations, canonical identity approvals, predictions, or training operations are performed. All proposed fields are evaluated against existing repository evidence, source locations, and offline test suites, or explicitly categorized as absent.

---

## 2. Taxonomy of Response and Contract Fields

To prevent silent schema drift and contract violations between the OpenFooty Data Engine and the downstream football-prediction-app (as detailed in `docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md`), fields are classified into two distinct operational tiers:

1. **Existing v2 Response & Contract Fields** — Implemented, schema-validated, and covered by offline regression tests.
2. **Proposed Readiness & Schedule-Evidence Fields** — Under design review; require explicit evidence, dual-reviewer authorization, and schedule reconfirmation before activation.

---

## 3. Detailed Field Analysis and Source Mapping

### Tier 1: Existing v2 Response and Contract Fields

| Field Name | Type | Source Location / Schema | Test Reference / Status | Compatibility & Migration Risk |
|---|---|---|---|---|
| `request_id` | String (UUID) | App-to-Engine Request Envelope (`docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md`) | Verified in app v2 selection-catalogue validator tests | **Low.** Required for correlation; must be echoed by producer without alteration. |
| `fixtures` | Array | Engine candidate review packet / app v2 payload schema | Tested via `tests/fixtures/openfooty_candidate_review_packet_v1_witness.json` | **Medium.** Wire-incompatible between v1 review packets (`openfooty-fixture-candidate-review-packet-v1`) and v2 selection catalogues (`openfooty-fixture-selection-catalogue-v2`). Direct transmission must be blocked by validation gates. |
| `canonical_fixture_id` | String / Null | Identity Registry / Candidate Builder Output (`docs/PROGRESS_TRACKER.md`) | Verified null for all unreviewed 11footy candidates in `tests/` | **High.** Must remain null until two-reviewer approval criteria are satisfied. Emitting fabricated IDs violates safety invariants. |
| `source_namespace` | String | Candidate builder and provider ingestion wrappers | Covered by P12.1 / P12.2 integration tests | **Low.** Distinguishes namespaces (e.g., `11footy` vs. `openfootball`). |
| `record_hash` | String (SHA-256) | Artifact and raw observation manifests | Verified in offline integrity checks (`docs/PROGRESS_TRACKER.md`) | **Low.** Guarantees provenance and immutable audit trails. |
| `selection_ready` | Boolean | Candidate builder metadata (`docs/PROGRESS_TRACKER.md`) | Hardcoded/computed as `false` for unreviewed candidates | **Low.** Core safety gate. Prevents unconfirmed fixtures from entering the prediction picker. |

### Tier 2: Proposed Fixture-Readiness, Model-Readiness, and Schedule-Evidence Fields

| Proposed Field Name | Target Category | Source Location / Citation | Current Test Status / Presence | Compatibility & Migration Risk | Acceptance Criteria |
|---|---|---|---|---|---|
| `fixture_readiness_status` | Fixture-Readiness | Proposed in P12 architecture specs; **Absent** from current production v2 schema | **Absent.** No automated lifecycle evaluator exists; all rows default to `UNREVIEWED` / `selection_ready=false`. | **High.** Risk of premature activation if consumers misinterpret raw presence as schedule confirmation. | Must require explicit verification of kickoff time, venue, and status against at least two independent source observations. |
| `schedule_evidence_source` | Schedule-Evidence | Proposed audit metadata; **Absent** (source timezones currently blank per `docs/PROGRESS_TRACKER.md`) | **Absent.** Source records lack explicit timezone definitions (e.g., OpenFootball README dates lack explicit UTC offsets). | **Medium.** Treating assumed timezones (e.g., `Europe/London`) as source-reported violates provenance rules. | Must record exact source citation string, retrieval timestamp, and explicit timezone offset or flag as `UNKNOWN`. |
| `dual_reviewer_approval_id` | Schedule-Evidence / Identity | Identity registry schema (`OpenFooty-Data-Engine` P12.3 requirements) | Tested via Engine PR #1118 validators requiring two distinct reviewer IDs for `11footy` links | **Low.** Enforces strict governance; legacy single-reviewer approvals are partitioned. | Must validate two distinct non-empty reviewer identifiers and reject whitespace-normalized duplicates. |
| `model_form_window_status` | Model-Readiness | `config/project_scope.json` (`model_form` section) | Enforced via static scope config; active implementation uses 10-match window (latest 5 at 60%, preceding 5 at 40%) | **High.** Widening the window or imputing data for promoted teams without 10 matches violates binding project rules. | Must return missing coverage status (`older_season_fallback: false`) when a team lacks 10 eligible matches in the 2-season scope. |
| `season_scope_compliance` | Model-Readiness / Scope | `config/project_scope.json` & `PROJECT_GUIDELINES.md` | Validated by catalogue pin checks (`docs/PROGRESS_TRACKER.md`) | **Low.** Restricts data ingestion and model features strictly to the current and immediately preceding season. | Must reject any record, feature vector, or training sample falling outside the two-season active window. |

---

## 4. Risk Assessment & Governance

1. **Wire Incompatibility Risk:** The v1 review packet (`openfooty-fixture-candidate-review-packet-v1`) and v2 selection catalogue (`openfooty-fixture-selection-catalogue-v2`) serve distinct pipeline stages. Adapters must not implicitly translate human-review worksheets into production selection feeds without passing explicit schedule reconfirmation and dual-reviewer identity gates.
2. **Timezone Assumption Risk:** As documented in `docs/PROGRESS_TRACKER.md`, source timezones are frequently blank or unverified. Software components must not silently impute local timezones (such as `Europe/London`) without explicit schedule-evidence annotations.
3. **Form Window Integrity:** Model feature calculations must strictly adhere to the 10-match form weighting (60/40 split) without reaching into older out-of-scope seasons or imputing missing historical matches for newly promoted clubs.

---

## 5. Acceptance Criteria for Future Activation

Before any proposed field can transition from **Absent / Proposed** to **Active Production**, the following criteria must be met:

- **Explicit Evidence Traceability:** Every proposed field must be backed by verifiable source artifacts and immutable record hashes.
- **Dual-Reviewer Sign-Off:** Identity links and schedule approvals must satisfy multi-party validation rules as codified in Engine PR #1118.
- **Offline Test Coverage:** Comprehensive unit and integration tests must verify that missing, conflicting, or out-of-scope data correctly triggers fail-closed behavior (`selection_ready=false`, missing data preserved without imputation).
- **Owner Sign-Off:** Workflow changes and contract extensions require explicit project-owner authorization prior to merge.