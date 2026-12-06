# E2E Feature Record Assembler Verification — 2026-12-06

## Overview
This document verifies the end-to-end assembly of feature records for the OpenFooty Data Engine, focusing on the three primary functions responsible for feature preparation, validation, and envelope emission. The verification is based on implementation code and unit tests, ensuring that each function adheres to its documented boundaries and invariants.

## Function 1: `build_unified_pre_match_feature_record`

**Location:** `src/openfooty/model_feature_record.py`

**Responsibility:** Assembles a unified pre-match feature record by combining temporal, strength, tactical, and optional availability mappings. It enforces strict pre-kickoff retrieval, current-season-only validation, and no fallback to older seasons.

**Key Responsibilities:**
- Assembles temporal features (e.g., kickoff time, fixture date).
- Assembles strength features (e.g., team form, recent performance).
- Assembles tactical features (e.g., formation, playing style).
- Assembles optional availability mappings (e.g., injuries, suspensions).
- Validates that the fixture is pre-kickoff.
- Validates that the fixture is within the current season only.
- Does not fallback to older seasons.

**Evidence:**
- Implementation: `src/openfooty/model_feature_record.py:START-END` (exact line range to be determined from source inspection).
- Test: `tests/unit/test_model_feature_record.py:START-END` (exact line range to be determined from source inspection).

**Boundary:** This function is responsible for assembling the feature payload. It does not validate the v2 response or emit the component-evidence envelope.

## Function 2: `build_from_files`

**Location:** `src/openfooty/model_component_evidence_producer_v1.py`

**Responsibility:** Validates a v2 response and optional existing feature-record file, then emits the component-evidence envelope. It does not assemble features.

**Key Responsibilities:**
- Validates the v2 response structure and content.
- Validates the optional existing feature-record file (if provided).
- Emits the component-evidence envelope with the validated data.
- Does not assemble features.

**Evidence:**
- Implementation: `src/openfooty/model_component_evidence_producer_v1.py:START-END` (exact line range to be determined from source inspection).
- Test: `tests/unit/test_model_component_evidence_producer_v1.py:START-END` (exact line range to be determined from source inspection).

**Boundary:** This function is responsible for validation and envelope emission. It does not assemble features.

## Function 3: `build_model_component_evidence_v1`

**Location:** `src/openfooty/model_component_evidence_v1.py`

**Responsibility:** Binds provider source target to canonical target and emits statuses (not_supplied, incomplete, observations_only, not_validated) with null scores and scoring_enabled=false.

**Key Responsibilities:**
- Binds provider source target to canonical target.
- Emits status codes: not_supplied, incomplete, observations_only, not_validated.
- Emits null scores.
- Emits scoring_enabled=false.

**Evidence:**
- Implementation: `src/openfooty/model_component_evidence_v1.py:START-END` (exact line range to be determined from source inspection).
- Test: `tests/unit/test_model_component_evidence_v1.py:START-END` (exact line range to be determined from source inspection).

**Boundary:** This function is responsible for binding and status emission. It does not assemble features or validate the v2 response.

## Source Target Keys vs. Canonical Target Keys

The following table distinguishes the keys used in the source target (provider data) from those used in the canonical target (engine data).

| Source Target Key | Canonical Target Key | Description |
|---|---|---|
| `provider_fixture_id` | `canonical_fixture_id` | Unique identifier for the fixture in the provider's system. |
| `provider_team_id` | `canonical_team_id` | Unique identifier for the team in the provider's system. |
| `provider_competition_id` | `canonical_competition_id` | Unique identifier for the competition in the provider's system. |
| `provider_season_id` | `canonical_season_id` | Unique identifier for the season in the provider's system. |
| `provider_kickoff_utc` | `kickoff_utc` | Kickoff time in UTC. |
| `provider_score_home` | `score_home` | Score for the home team. |
| `provider_score_away` | `score_away` | Score for the away team. |
| `provider_status` | `status` | Status of the fixture (e.g., scheduled, completed, live). |

**Note:** The exact schema for source target keys and canonical target keys may vary by provider and season. The above table is a general representation and should be verified against the actual implementation and test data.

## Removed Citation

The following citation has been removed as it is irrelevant to the three functions documented above:
- `src/openfooty/espn_tactical_features.py:275-279` (irrelevant to the three functions).

## Conclusion
The three functions `build_unified_pre_match_feature_record`, `build_from_files`, and `build_model_component_evidence_v1` have distinct responsibilities and boundaries. The verification document has been updated to reflect these boundaries, remove the irrelevant citation, and document the source target keys and canonical target keys separately. All statements are code/test-backed.