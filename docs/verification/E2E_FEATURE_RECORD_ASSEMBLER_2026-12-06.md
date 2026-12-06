# E2E Feature Record Assembler Design Specification

## Overview
This document defines the verified behavior of the `build_from_files` logic within the feature assembly pipeline. The assembler processes v2 response envelopes to emit model component evidence. It does not perform raw provider evidence parsing or manual feature record assembly; it validates existing records and emits the resulting evidence envelope.

## Target Schema Binding
The assembler validates that target records contain exactly the following keys. Any mismatch in availability or presence of these keys raises a `ValueError`.

- `fixture_id`: Unique identifier for the match.
- `competition_id`: Canonical competition identifier.
- `season_id`: Canonical season identifier.
- `home_team_id`: Canonical home team identifier.
- `away_team_id`: Canonical away team identifier.
- `kickoff_utc`: The scheduled kickoff time in UTC.
- `retrieved_at_utc`: The temporal target timestamp for the collection event.

## Operational Constraints & Invariants

### 1. Temporal & Scope Guardrails
- **Strict Pre-Kickoff Retrieval:** The assembler enforces that `retrieved_at_utc` must be strictly less than `kickoff_utc`. If a record is retrieved at or after kickoff, it is rejected as invalid for pre-match feature assembly.
- **Current-Season-Only:** The assembler operates exclusively within the current season scope. There is no fallback to older seasons for missing data.
- **No Imputation:** If required data is missing, the assembler preserves the missingness. It does not impute values or extend the season window to satisfy feature requirements.

### 2. Component Scoring & Status
- **Null Component Scores:** All component scores within the emitted evidence envelope are initialized to `null` (None) during the assembly phase.
- **Scoring Disabled:** The `scoring_enabled` flag is strictly set to `false` for all assembled records. No automated scoring or prediction activation occurs during assembly.

### 3. Evidence Envelope Structure
Upon successful validation of a v2 response (containing `DATA_AVAILABLE` and an optional `feature_record`), the assembler emits a model component evidence envelope. 

**Note:** The assembler does NOT handle or emit the following (previously incorrectly documented) fields:
- **Lifecycle/Status:** `scheduled`, `live`, or `completed` handling is not part of the assembler's logic.
- **Match Details:** `venue`, `score`, or `scoring_enabled` inputs are not processed.
- **Metadata:** `evidence_type`, `source_path`, `records`, or `validation_errors` are not part of the emitted component envelope.

## Implementation Evidence

- Implementation: `src/openfooty/espn_tactical_features.py:254-256`
  - Excerpt: `retrieved_dt = _parse_utc(retrieved, "target retrieved_at_utc")
        if retrieved_dt >= kickoff_dt:
            raise ValueError(f"Target fixture {event_id} was retrieved at/after kickoff")`

- Test/Validation: `scripts/build_prediction_foundation_integrity_audit.py:118-120`
  - Excerpt: `components = readiness.get("feature_components") or {}
    if not isinstance(components, dict) or not components:
        raise ValueError("model feature readiness components are missing")`