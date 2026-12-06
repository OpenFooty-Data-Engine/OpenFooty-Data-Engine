# E2E Feature Record Assembler Design

## Overview
The `build_from_files` function is the primary entry point for the E2E feature record assembler. It reads raw evidence files, validates them, and emits a structured evidence envelope. It does not assemble unified pre-match features; that responsibility lies with `build_unified_pre_match_feature_record`.

## Function Signatures

### `build_unified_pre_match_feature_record`

**Signature:**
python
def build_unified_pre_match_feature_record(
    temporal_feature: Mapping[str, Any],
    strength_feature: Mapping[str, Any],
    tactical_feature: Mapping[str, Any],
    availability_feature: Mapping[str, Any] | None = None,
    *,
    weights_path: str | Path = DEFAULT_WEIGHTS_PATH,
    now: datetime | None = None
) -> dict[str, Any]:


**Parameters:**
- `temporal_feature`: Mapping of temporal features (e.g., kickoff time, season, matchday).
- `strength_feature`: Mapping of team strength features (e.g., recent form, home/away advantage).
- `tactical_feature`: Mapping of tactical features (e.g., formation, playing style).
- `availability_feature`: Optional mapping of player availability (e.g., injuries, suspensions).
- `weights_path`: Path to the weights file (default: `DEFAULT_WEIGHTS_PATH`).
- `now`: Optional current datetime for freshness checks.

**Returns:**
- A dictionary containing the unified pre-match feature record.

### `build_from_files`

**Signature:**
python
def build_from_files(
    response_path: str | Path,
    output_path: str | Path,
    feature_record_path: str | Path | None = None
) -> dict[str, Any]:


**Parameters:**
- `response_path`: Path to the raw evidence file (e.g., provider response).
- `output_path`: Path to the output evidence envelope file.
- `feature_record_path`: Optional path to a pre-existing feature record file.

**Returns:**
- A dictionary containing the evidence envelope.

### `build_model_component_evidence_v1`

**Signature:**
python
def build_model_component_evidence_v1(
    feature_record: Mapping[str, Any],
    canonical_target: Mapping[str, Any],
    *,
    generated_at_utc: str | None = None
) -> dict[str, Any]:


**Parameters:**
- `feature_record`: The unified pre-match feature record.
- `canonical_target`: The canonical target fixture information.
- `generated_at_utc`: Optional timestamp for the evidence generation.

**Returns:**
- A dictionary containing the model component evidence.

## Target Scope and Season Policy

The assembler enforces the following scope invariants:
- `target_fixtures_current_season_only=true`: Only fixtures from the current season are processed for feature assembly.
- `older_season_fallback=false`: No fallback to older seasons is permitted.

These invariants are derived from the project owner's binding scope policy (see `config/project_scope.json`). The two-season claim (current + previous) applies to discovery and historical feature preparation, but the feature assembler itself is scoped to the current season only.

## Source Target Fields

The assembler expects the following fields in the source evidence:
- `fixture_id`: Unique identifier for the fixture.
- `competition`: Competition name or code.
- `season`: Season identifier.
- `home_team`: Home team identifier.
- `away_team`: Away team identifier.
- `kickoff_utc`: Kickoff time in UTC.
- `venue`: Venue name (optional).
- `status`: Fixture status (e.g., `scheduled`, `postponed`, `cancelled`, `live`, `completed`).
- `home_score`: Home team score (null if not completed).
- `away_score`: Away team score (null if not completed).
- `scoring_enabled`: Boolean indicating if scoring is enabled (e.g., for live matches).

## Pre-Kickoff Retrieval Policies

- **Discovery:** Only current-season fixtures are discovered and retrieved.
- **Validation:** All retrieved fixtures are validated against the scope invariants.
- **Freshness:** Evidence is checked for staleness using the `now` parameter.
- **Timezone:** Kickoff times are expected in UTC. No timezone conversion is performed.

## Optional Availability Validation

- **Input:** The `availability_feature` parameter is optional. If provided, it must be a mapping of player availability information.
- **Validation:** The assembler validates the structure and completeness of the availability feature. Missing or invalid availability data is logged but does not block the assembly process.
- **Policy:** Availability is not used to infer team strength or impact scores. It is recorded as evidence only.

## Status Handling

- **Scheduled:** Fixtures with `status='scheduled'` are included if they are in the current season.
- **Postponed/Cancelled:** These statuses are preserved in the evidence envelope but are not processed for feature assembly.
- **Live:** Live fixtures are included, but scoring is only recorded if `scoring_enabled=true`.
- **Completed:** Completed fixtures are included, and scores are recorded.

## Null Scores and Scoring Enabled

- **Null Scores:** For completed fixtures, if `scoring_enabled=false`, the scores (`home_score`, `away_score`) are set to `null`.
- **Scoring Enabled:** The `scoring_enabled` field is derived from the source evidence. If the source does not provide this field, it is assumed `true` for completed fixtures.

## Evidence Envelope

The `build_from_files` function emits an evidence envelope with the following structure:
- `evidence_type`: 'feature_record_assembler'
- `source_path`: Path to the input file.
- `output_path`: Path to the output file.
- `timestamp_utc`: ISO 8601 timestamp of the assembly process.
- `scope_invariants`: Dictionary containing `target_fixtures_current_season_only` and `older_season_fallback`.
- `records`: List of assembled feature records.
- `validation_errors`: List of any validation errors encountered.

## Dummy Stubs Removal

All dummy `pass` stubs have been removed from the function implementations. The functions now contain the logic described above.

## References

- Project Guidelines: `PROJECT_GUIDELINES.md`
- Project Scope: `config/project_scope.json`
- Progress Tracker: `docs/PROGRESS_TRACKER.md`
- Non-Collection Engineering Priorities: `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md`
- Cross-Repository Contract Boundary: `football-prediction-app/docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md`
