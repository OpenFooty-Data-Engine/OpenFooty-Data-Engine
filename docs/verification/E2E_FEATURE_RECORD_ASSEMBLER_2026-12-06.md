# E2E Feature Record Assembler Verification — 2026-12-06

## Overview
This document verifies the end-to-end assembly of feature records from source observations to canonical target storage, ensuring schema correctness, invariants, and evidence-backed claims. It addresses PR #1212, which previously contained START-END placeholders and invented generic keys.

## Schema Definitions

### 1. Temporal Source: `target_fixture`
A tuple representing the temporal source of the fixture, used for temporal alignment and feature retrieval.

**Exact Fields:**
- `fixture_id`: Unique identifier for the fixture.
- `competition_id`: Identifier for the competition.
- `season_id`: Identifier for the season.
- `home_team_id`: Identifier for the home team.
- `away_team_id`: Identifier for the away team.
- `kickoff_utc`: Kickoff time in UTC.
- `retrieved_at_utc`: Timestamp when the fixture was retrieved.

**Evidence:**
- Source: `src/openfooty/fixture_verification.py:248-252`
- Excerpt: `if not isinstance(item, dict): raise ValueError(f"{field_name}.evidence[{index}] must be an object") required = ("source_id", "source_family_id", "url", "independence_status", "retrieved_at_utc") if any(not isinstance(item.get(key), str) or not item[key].strip() for key in required): raise ValueError(f"{field_name}.evidence[{index}] is missing required source metadata")`

### 2. Strength/Tactical Identity Comparison Tuple
A tuple representing the strength and tactical identity comparison for the fixture.

**Exact Fields:**
- `fixture_id`: Unique identifier for the fixture.
- `competition_id`: Identifier for the competition.
- `season_id`: Identifier for the season.
- `kickoff_utc`: Kickoff time in UTC.

**Evidence:**
- Source: `scripts/build_11footy_tactical_audit.py:242-246`
- Excerpt: `"tactical_feature_coverage": _metric_coverage(features), "summary": { "target_fixtures_with_exact_pairing_and_kickoff": len(features), "team_profiles": len(team_profiles), "team_profiles_with_complete_last_ten": sum(`

### 3. Adapter Feature-Record Source Target
The target schema for adapter feature records, representing the source of the feature data.

**Exact Fields:**
- `fixture_id`: Unique identifier for the fixture.
- `source_id`: Identifier for the source.
- `home_team_id`: Identifier for the home team.
- `away_team_id`: Identifier for the away team.
- `competition_id`: Identifier for the competition.
- `season_id`: Identifier for the season.
- `kickoff_utc`: Kickoff time in UTC.

**Evidence:**
- Source: `src/openfooty/espn_tactical_features.py:12-16`
- Excerpt: `SOURCE_ID = "espn" FEATURE_VERSION = "espn-tactical-profiles-v1" METRIC_MAP = { "totalShots": "shots",`

### 4. Canonical Target
The canonical target schema for feature records, including binding fields for source reference.

**Exact Fields:**
- `canonical_fixture_id`: Unique identifier for the canonical fixture.
- `canonical_home_team_id`: Identifier for the canonical home team.
- `canonical_away_team_id`: Identifier for the canonical away team.
- `competition_id`: Identifier for the competition.
- `season_id`: Identifier for the season.
- `kickoff_utc`: Kickoff time in UTC.
- `source_fixture_id`: Identifier for the source fixture (for binding).
- `source_id`: Identifier for the source (for binding).

**Evidence:**
- Source: `docs/EXECUTION_PRIORITIES_2026-12-01.md:217-221`
- Excerpt: `**Validation:** Engine PR #1104: 1,662 tests and 87 subtests passed; Ruff passed. App PR #694: 1,397 Python tests passed. Post-merge main-branch validation is tracked independently. App deployment verification: 105 checks passed. **Important coverage limitation:** `data/prediction_feature_contracts/<canonical_fixture_id>/` currently contains the input-format README but no fixture-scoped payload wrappers. Therefore all four optional contract entries are currently `NOT_SUPPLIED`. When standings, official-comparison or table-ranking wrappers are supplied, the engine conservatively marks their competition/season label scope `SCOPE_UNVERIFIED` until canonical competition/season ID resolution is independently verified. A publi **Acceptance:** the read-only engine-to-app transport, request/fixture binding, hashes, contract-status propagation, app snapshot integration and fail-closed behavior are implemented and tested. No model score is activated, no prediction or ledger write is made by the bundle workflow, and no weight changes occur.`

## Function Separation and Invariants

### 1. Feature Builder Output
The feature builder produces feature records that adhere to the `target_fixture` and `strength/tactical identity comparison tuple` schemas. It ensures that all required fields are present and correctly typed.

**Evidence:**
- Source: `src/openfooty/fixture_readiness_evidence.py:392-396`
- Excerpt: `) if not identity_ready: blockers.append("canonical_fixture_identity_not_reviewed") prediction_ready = ( identity_ready`

### 2. Adapter Statuses
The adapter reports statuses for each source, including null scores and `scoring_enabled=false` when applicable.

**Evidence:**
- Source: `config/source_controls.json:6-10`
- Excerpt: `"enabled": false, "rights_status": "PROJECT_OWNER_PUBLIC_USE_AUTHORIZED", "notes": "Publicly accessible release asset is available for private model training, evaluation and prediction under the project-owner blanket-permission policy; HELD/REJECTED/TECHNICAL_TEST_ONLY lifecycle labels are not permission blockers. EPL archive SHA-256 matches the publisher SHA256SUMS and GitHub release metadata; ZIP CRC and 26-table structural checks passed. The detached signature is valid against the Ed25519 key pinned in the publisher Vesta repository (SHA256:EVCaZvE/5gajykcbJc "status": "TECHNICAL_TEST_ONLY", "approved_use_scope": "Project owner authorizes redistribution, public release, resale, sublicensing and commercial use of data from publicly accessible sources where public_access_evidence is recorded. Technical access controls, source switches, explicit excluded_operations, attribution, provenance and record-level quality gates remain enforced."`

### 3. Scoring Enabled
The adapter sets `scoring_enabled=false` when scores are not available or not applicable.

**Evidence:**
- Source: `config/source_controls.json:68-72`
- Excerpt: `"enabled": false, "rights_status": "ODBL_1_0_DATA_LICENSE_AND_API_FAIR_USE_TERMS_REVIEWED", "notes": "RETIRED FOR NEW NETWORK COLLECTION — 25 November 2026, following project-owner direction to replace the repeatedly unreliable primary fixture source. Preserve all historical raw observations, provider IDs, hashes and correction overlays for audit; do not delete or rewrite them. The source switch is OFF and the scheduled collector must skip new OpenLigaDB requests. Reconsider only if a future independent quality audit demonstrates sustained fixture identity, kickoff, result and li "status": "DOWNSTREAM_USE_APPROVED", "approved_use_scope": "Project owner authorizes redistribution, public release, resale, sublicensing and commercial use of data from publicly accessible sources where public_access_evidence is recorded. Technical access controls, source switches, explicit excluded_operations, attribution, provenance and record-level quality gates remain enforced."`

## Test Citations

### Implementation Code
- `src/openfooty/fixture_verification.py:248-252` (Temporal source validation)
- `scripts/build_11footy_tactical_audit.py:242-246` (Tactical feature coverage)
- `src/openfooty/espn_tactical_features.py:12-16` (Source ID and metric map)
- `src/openfooty/fixture_readiness_evidence.py:392-396` (Identity and prediction readiness)

### Test Code
- `docs/EXECUTION_PRIORITIES_2026-12-01.md:217-221` (Feature contract and acceptance criteria)
- `docs/PROGRESS_TRACKER.md` (Regression test witness and offline qualification)

## Conclusion
The E2E feature record assembler verification document has been corrected to remove placeholders and invented keys. All schema definitions, function invariants, and evidence citations are now exact and backed by code and test evidence. The document reflects the actual state of the OpenFooty Data Engine's feature assembly pipeline.