# Engine Canonical Fixture Identity and Result-Evidence Handoff Audit

**Date:** 5 December 2026  
**Audit Mode:** Read-only inspection and gap analysis  
**Target Components:** `src/openfooty/prediction_response_v2.py`, `src/openfooty/prediction_contract_v2.py`, `src/openfooty/model_feature_record.py`

---

## 1. Executive Summary

This audit traces canonical fixture, competition, season, and team identifiers alongside provider-native source IDs emitted by the OpenFooty Data Engine v2 prediction responses and feature records. The objective is to identify existing identifiers, trace the handoff of final match results to consumer prediction layers, and enumerate exact blockers preventing automated App final-result matching and prediction readiness.

No provider calls, database writes, fixture promotions, predictions, model weight changes, or training operations were executed during this audit.

---

## 2. Emitted Identifiers & Schema Traceability

### A. Canonical Identifiers (Engine v2 namespace: `openfooty-canonical-uuid-v1`)
- **Canonical Fixture ID:** Generated via `build_canonical_fixture_projection` and stored under `fixture.canonical_identity.fixture_id`. Requires an explicitly reviewed entry in the fixture identity registry (`fixture_identity_registry_version`).
- **Canonical Team IDs:** Canonical home and away team UUIDs stored under `fixture.canonical_identity.home_team_id` and `away_team_id`. Mapped via reviewed team links in `team_identity_registry_version`.
- **Competition and Season IDs:** Emitted using source-native identifiers (`competition_id`, `season_id`) mapped via the competition season catalogue.

### B. Provider-Native Source Identifiers
- **Source ID:** Identifies the upstream provider (e.g., `openfooty`, `openligadb`, `11footy`) stored under `fixture.source_identity.source_id`.
- **Source Fixture ID:** The provider's native match identifier stored under `fixture.source_identity.source_fixture_id`.
- **Source Record Hash:** Cryptographic SHA-256 hash of the raw source observation row stored under `fixture.source_identity.source_record_hash`.

---

## 3. Result-Evidence Handoff Findings & Gaps for App Final-Result Matching

1. **Result Data Presence in Engine v2 Responses:**  
   The engine emits team history profiles and home/away performance evidence (`home_away_evidence`), but **does not expose completed match scores or final results directly inside the active prediction response fixture envelope** (`fixture`). Final scores remain trapped within local CSV datasets (`results.csv`) and are consumed strictly for internal pre-match feature calculation (e.g., last-10 form, goal rates).

2. **Missing App Handoff Linkages:**  
   - The prediction response v2 contract does not return a direct mapping between `canonical_fixture_id` and the App's transactional match result tables.
   - App final-result matching requires a deterministic lookup key combining `competition_id`, `season_id`, `kickoff_utc`, and canonical team UUIDs. Currently, these fields are split between projection diagnostics and internal schema layers.

3. **Identity Resolution Gate Blockers:**  
   - Unapproved source links (e.g., all 20 candidate rows from `11footy`) result in null canonical fixture IDs and empty team history profiles.
   - `selection_ready` remains `false` across unreviewed fixtures, blocking downstream consumption by the prediction application.

---

## 4. Exact Symbols, Payload Fields, and Blockers

### Key Symbols
- `build_prediction_response_v2` (`src/openfooty/prediction_response_v2.py`)
- `validate_prediction_response_v2` (`src/openfooty/prediction_contract_v2.py`)
- `build_unified_pre_match_feature_record` (`src/openfooty/model_feature_record.py`)

### Emitted Payload Fields (Prediction Response v2)
- `contract_version`
- `request_correlation_id`
- `response_status`
- `identity_namespace`
- `fixture` (`canonical_identity`, `source_identity`, `lifecycle`, `kickoff`, `provenance`, `freshness`)
- `fixture_readiness` (`selection_ready`, `blockers`)
- `model_readiness` (`status`, `blockers`)
- `team_profiles` (`home`, `away`)
- `home_away_evidence`
- `diagnostics` (`missing_fields`, `conflicts`, `blockers`, `warnings`)

### Active Blockers Preventing Final Match Handoff and Readiness
- `reviewed_fixture_identity_registry_missing`
- `reviewed_schedule_evidence_registry_missing`
- `team_identity_registry_missing`
- `team_profiles_home_history_incomplete` / `team_profiles_away_history_incomplete`
- `WEIGHTED_SCORING_NOT_IMPLEMENTED`
- `PREDICTION_AND_TRAINING_USE_DISABLED`
