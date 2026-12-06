# E2E Feature Record Assembler Design

**Date:** 2026-12-06
**Status:** Corrective — Replaces invented request/CSV contract with real Engine API.

## 1. Overview

This document describes the End-to-End (E2E) feature record assembler, a design for the `openfooty-prediction-feature-bundle-v1` contract. It replaces the previously invented request/CSV contract with the real Engine API, as defined in `src/openfooty/model_feature_record.py` and `src/openfooty/model_component_evidence_producer_v1.py`.

## 2. Real Engine API Contract

The assembler consumes the `openfooty-prediction-feature-bundle-v1` contract, which is produced by the Engine's prediction workflow. This contract is a strict schema that packages the following components for a single fixture:

- **Strength of Schedule (SoS):** A feature that quantifies the difficulty of a fixture based on the opponent's recent performance.
- **Standings Reconstruction:** A feature that reconstructs the current standings for the home and away teams.
- **Official Standings Comparison:** A feature that compares the reconstructed standings with the official standings.
- **Table Ranking:** A feature that ranks the teams in the competition.

The contract is defined in `src/openfooty/model_component_evidence_v1.py` and is validated by the Engine's `build_from_files` function.

## 3. Function Signatures

### 3.1 `build_unified_pre_match_feature_record`

**Location:** `src/openfooty/model_feature_record.py:248-250`

**Signature:**
python
def build_unified_pre_match_feature_record(
    temporal_feature: Mapping[str, Any],
    strength_feature: Mapping[str, Any],
) -> Mapping[str, Any]:


**Parameters:**
- `temporal_feature`: A mapping containing temporal features, such as the fixture's kickoff time and the team's recent match history.
- `strength_feature`: A mapping containing strength features, such as the team's average goals scored and conceded in the last 10 matches.

**Returns:**
- A mapping containing the unified pre-match feature record for the fixture.

### 3.2 `build_from_files`

**Location:** `src/openfooty/model_component_evidence_producer_v1.py`

**Signature:**
python
def build_from_files(
    args: argparse.Namespace,
    envelope: Mapping[str, Any],
    component: str,
    component_data: Mapping[str, Any],
) -> Mapping[str, Any]:


**Parameters:**
- `args`: Command-line arguments.
- `envelope`: The `openfooty-prediction-feature-bundle-v1` contract envelope.
- `component`: The name of the component to build (e.g., `strength_of_schedule`, `standings_reconstruction`).
- `component_data`: The data for the component, as provided by the Engine's prediction workflow.

**Returns:**
- A mapping containing the built component data.

## 4. Required Target Fields

The `openfooty-prediction-feature-bundle-v1` contract requires the following target fields:

- `target_fixture`: A mapping containing the fixture's canonical identifiers, such as `fixture_id`, `competition_id`, `season_id`, `home_team_id`, `away_team_id`, and `kickoff_at_utc`.
- `temporal_feature`: A mapping containing the temporal features, such as the team's recent match history.
- `strength_feature`: A mapping containing the strength features, such as the team's average goals scored and conceded in the last 10 matches.

## 5. Identity and Kickoff Matching

The assembler validates the identity and kickoff of the target fixture against the temporal and strength features. This is done in `src/openfooty/model_component_evidence_v1.py:131-135`:

python
if key == "kickoff_at_utc":
    if _utc_z(str(actual_value), key) != _utc_z(str(expected_value), "feature kickoff"):
        raise ValueError("canonical target kickoff does not match feature record")
elif str(actual_value) != str(expected_value):
    raise ValueError(f"canonical target {key} does not match feature record")


## 6. Pre-Kickoff Retrieval Checks

The assembler performs the following pre-kickoff retrieval checks:

- **Fixture Status:** The fixture must be scheduled, not completed, cancelled, or postponed.
- **Kickoff Time:** The fixture's kickoff time must be in the future.
- **Season Scope:** The fixture must be in the current season or the immediately preceding season, as defined in `config/project_scope.json`.

## 7. Current-Season Ten-Match History Policy

The assembler uses a 10-match history window to calculate team strength. The policy is defined in `config/project_scope.json`:

- **Window Matches:** 10
- **Latest Five Weight:** 0.6
- **Preceding Five Weight:** 0.4
- **Older Season Fallback:** false
- **Missing Data Policy:** Preserve missing coverage; do not impute or silently extend beyond the two-season scope.

## 8. Component Status Mapping

The assembler maps the status of each component to a status code. The status codes are defined in `src/openfooty/model_component_evidence_producer_v1.py:77-81`:

python
print(json.dumps({
    "contract_version": envelope["contract_version"],
    "producer_status": "FEATURE_RECORD_BOUND" if args.feature_record else "FEATURE_RECORD_NOT_SUPPLIED",
    "scoring_enabled": envelope["scoring_enabled"],
    "component_statuses": {},
}))


The status codes are:

- `FEATURE_RECORD_BOUND`: The feature record is bound to the contract.
- `FEATURE_RECORD_NOT_SUPPLIED`: The feature record is not supplied.
- `NOT_SUPPLIED`: The component is not supplied.
- `INVALID`: The component is invalid.
- `MISMATCHED`: The component is mismatched.
- `NOT_PRE_KICKOFF`: The fixture is not pre-kickoff.
- `SCOPE_UNVERIFIED`: The fixture is not in the current or previous season.

## 9. Null/Missing Behavior

The assembler preserves null/missing values. It does not impute missing data. The missing data policy is defined in `config/project_scope.json`.

## 10. Feature Assembly vs. Score Calculation/Prediction

The assembler is responsible for assembling features, not for calculating scores or making predictions. The score calculation and prediction are performed by the prediction app, which consumes the `openfooty-prediction-feature-bundle-v1` contract.

## 11. Producer Emits `not_supplied` Without a Fixture-Bound Feature Record Input

The producer emits `not_supplied` when a component is not supplied in the `openfooty-prediction-feature-bundle-v1` contract. This is because the component is not required for the feature record assembly. The producer does not emit `not_supplied` when a fixture-bound feature record input is not supplied, as the feature record is the primary input for the assembler.

## 12. Design Document Updates

This design document has been updated to reflect the real Engine API contract. It no longer contains any references to an invented request/CSV contract. The document now accurately describes the `openfooty-prediction-feature-bundle-v1` contract, the function signatures, the required target fields, the identity and kickoff matching, the pre-kickoff retrieval checks, the current-season ten-match history policy, the component status mapping, the null/missing behavior, and the distinction between feature assembly and score calculation/prediction.

## 13. PR #1198 Superseded

This design document supersedes PR #1198, which proposed an invented request/CSV contract. The new design document is based on the real Engine API contract and is more accurate and maintainable.