# E2E Feature Record Assembler Design

## Overview
This document outlines the design for the End-to-End (E2E) Feature Record Assembler, a component responsible for building and validating feature records for model component evidence. The assembler adheres to the project's strict season scope and data quality requirements.

## Core Functions

### 1. Unified Pre-Match Feature Record Builder
The `build_unified_pre_match_feature_record` function constructs a comprehensive feature record for a match, aggregating temporal, strength, tactical, and availability features.

**Signature:**
python
def build_unified_pre_match_feature_record(
    temporal_feature: dict,
    strength_feature: dict,
    tactical_feature: dict,
    availability_feature: dict | None = None,
    *,
    weights_path: str = DEFAULT_WEIGHTS_PATH,
    now: datetime | None = None
) -> dict:
    """
    Builds a unified pre-match feature record.

    Args:
        temporal_feature: Dictionary containing temporal features (e.g., kickoff time, season).
        strength_feature: Dictionary containing team strength features (e.g., recent form, home/away advantage).
        tactical_feature: Dictionary containing tactical features (e.g., formation, playing style).
        availability_feature: Optional dictionary containing player availability features.
        weights_path: Path to the weights file for model component evidence.
        now: Current UTC timestamp for freshness checks.

    Returns:
        A dictionary representing the unified pre-match feature record.
    """
    # Implementation details would go here.
    pass


### 2. File-Based Builder
The `build_from_files` function reads data from files and constructs a feature record.

**Signature:**
python
def build_from_files(
    response_path: str,
    output_path: str,
    feature_record_path: str | None = None
) -> dict:
    """
    Builds a feature record from files.

    Args:
        response_path: Path to the response file.
        output_path: Path to the output file.
        feature_record_path: Optional path to the feature record file.

    Returns:
        A dictionary representing the feature record.
    """
    # Implementation details would go here.
    pass


### 3. Model Component Evidence Builder
The `build_model_component_evidence_v1` function creates model component evidence from a feature record.

**Signature:**
python
def build_model_component_evidence_v1(
    feature_record: dict,
    canonical_target: str,
    *,
    generated_at_utc: datetime | None = None
) -> dict:
    """
    Builds model component evidence v1.

    Args:
        feature_record: The unified pre-match feature record.
        canonical_target: The canonical target identifier.
        generated_at_utc: Optional UTC timestamp for generation.

    Returns:
        A dictionary representing the model component evidence.
    """
    # Implementation details would go here.
    pass


## Contract
The output contract is `openfooty-model-component-evidence-v1`, not `openfooty-prediction-feature-bundle-v1` (that is a separate bundle).

## Adapter Requirements
The adapter requires `target_fixture`, `components`, `source_fixture_id` and `source_id`. Statuses are `not_supplied`, `incomplete`, `observations_only`, `not_validated`. The status `approved` is never used. Scores are null and `scoring_enabled` is false.

## Builder Invariants
The builder enforces exact target identity, strict pre-kickoff retrieval, current-season-only and no older-season fallback.

## Season Scope
The project owner's binding decision (25 November 2026) requires the engine to collect and use the current season and immediately preceding season only. This limit applies to discovery, network retrieval, ingestion, canonical storage growth, feature preparation, validation, source qualification, reports, and model inputs. Do not fetch older seasons merely to increase row counts or build a larger archive. Existing older records may be retained unchanged for audit, but they are outside active collection and model scope unless the project owner explicitly changes this rule.

- **Current season:** upcoming and completed fixtures, results, current standings, and available match/team statistics. Current-season fixture discovery must include future fixtures.
- **Previous season:** completed results and performance data needed to establish team strength, opponent strength, home/away baselines, and other pre-match features.
- **Model form window:** retain the existing last-10-match calculation: latest five matches carry 60% of the form rating and the preceding five carry 40%. Do not widen this to older seasons by default. Where a promoted team lacks ten eligible matches in the current/previous-season scope, preserve the shortfall as missing coverage; do not silently reach further back or impute values.
- **Season boundaries:** determine season identity from the competition's season catalogue and source evidence, not a fixed calendar-year assumption. Keep season labels and source-native season IDs.
- **Source selection:** distinguish current-season/future-fixture sources from previous-season historical sources. A provider is not useful merely because it offers deep archives.
- **Storage:** keep provenance and any pre-existing out-of-scope records, but do not expand active datasets with older seasons. Reports must disclose the two in-scope seasons and flag out-of-scope rows separately.

## Implementation Notes
- The `build_unified_pre_match_feature_record` function must use the exact signature provided in the source code.
- The `build_from_files` function must use the exact signature provided in the source code.
- The `build_model_component_evidence_v1` function must use the exact signature provided in the source code.
- The contract name must be `openfooty-model-component-evidence-v1`.
- The adapter must require `target_fixture`, `components`, `source_fixture_id` and `source_id`.
- The adapter must use the statuses `not_supplied`, `incomplete`, `observations_only`, and `not_validated`.
- The adapter must never use the status `approved`.
- The adapter must set scores to null and `scoring_enabled` to false.
- The builder must enforce exact target identity, strict pre-kickoff retrieval, current-season-only and no older-season fallback.
- The builder must adhere to the season scope defined in the project owner's binding decision.
