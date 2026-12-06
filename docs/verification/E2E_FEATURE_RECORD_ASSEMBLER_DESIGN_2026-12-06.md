# E2E Feature Record Assembler Design

**Date:** 2026-12-06
**Status:** Design Document
**Purpose:** Define the contract, logic, and validation for the fixture-bound feature record assembler in the E2E pipeline.

## 1. Assembler Role and Context

The **Feature Record Assembler** is a component in the E2E pipeline that transforms a *fixture-bound feature request* into a *feature record*. This component is responsible for:

1.  **Feature Selection:** Identifying which features are available for the requested fixture based on the current state of the feature evidence (e.g., `standings.csv`, `match_statistics.csv`, `team_performance.csv`).
2.  **Feature Extraction:** Retrieving the values for the selected features from the appropriate source files.
3.  **Feature Validation:** Ensuring the extracted values are valid, complete, and adhere to the project's data quality rules (e.g., no imputation, preserve missing coverage).
4.  **Record Construction:** Creating a single, structured record for the fixture that can be written to the feature dataset.

This assembler is **not** responsible for:
*   Discovering or selecting fixtures (that is the role of the *Fixture Selector*).
*   Collecting or normalizing raw data (that is the role of the *Data Collector*).
*   Creating or managing canonical team/fixture identities (that is the role of the *Identity Registry*).
*   Training or running prediction models.

## 2. Input Contract: Fixture-Bound Feature Request

The assembler receives a **Fixture-Bound Feature Request**. This is a JSON object that specifies the exact fixture and the features to be assembled.

### 2.1 Request Structure


{
  "request_id": "unique-identifier-for-this-request",
  "fixture": {
    "canonical_fixture_id": "string",
    "competition": "string",
    "season": "string",
    "home_team_id": "string",
    "away_team_id": "string",
    "kickoff_timestamp": "ISO-8601 string"
  },
  "features": [
    "standings",
    "match_statistics",
    "team_performance"
  ]
}


### 2.2 Key Fields

*   `request_id`: A unique identifier for the request, used for correlation and logging.
*   `fixture`: A dictionary containing the canonical identifiers for the fixture. This is the primary key for the assembler's lookup.
*   `features`: A list of strings, each representing a feature type to be assembled. The assembler will only attempt to assemble these specific features.

## 3. Output Contract: Feature Record

The assembler produces a **Feature Record**. This is a JSON object that represents the assembled features for the requested fixture.

### 3.1 Record Structure


{
  "fixture_id": "string",
  "competition": "string",
  "season": "string",
  "home_team_id": "string",
  "away_team_id": "string",
  "kickoff_timestamp": "ISO-8601 string",
  "features": {
    "standings": {
      "home_team_position": "integer",
      "away_team_position": "integer",
      "home_team_points": "integer",
      "away_team_points": "integer"
    },
    "match_statistics": {
      "home_team_shots": "integer",
      "away_team_shots": "integer",
      "home_team_xG": "float",
      "away_team_xG": "float"
    },
    "team_performance": {
      "home_team_form": {
        "latest_five_weighted_score": "float",
        "preceding_five_weighted_score": "float"
      },
      "away_team_form": {
        "latest_five_weighted_score": "float",
        "preceding_five_weighted_score": "float"
      }
    }
  },
  "validation": {
    "status": "VALID | INVALID | MISSING_FEATURES",
    "errors": ["list of error messages"],
    "warnings": ["list of warning messages"]
  }
}


### 3.2 Key Fields

*   `fixture_id`: The canonical fixture ID from the request.
*   `features`: A dictionary containing the assembled feature values. The structure of this dictionary is determined by the `features` list in the request.
*   `validation`: A dictionary containing the validation status of the record. This is crucial for downstream consumers to know if the record is usable.

## 4. Validation Rules

The assembler must enforce the following validation rules:

1.  **Feature Availability:** If a requested feature is not available in the feature evidence (e.g., `standings.csv` does not contain a row for the home team in the requested season), the assembler must set the feature's value to `null` and include a `MISSING_FEATURES` error in the `validation` object.
2.  **Data Type and Range:** All extracted values must adhere to their declared types (e.g., `position` must be an integer, `xG` must be a float). The assembler should raise an error if a value is of an unexpected type.
3.  **No Imputation:** The assembler must **never** impute missing values. If a value is missing, it must be `null`.
4.  **Preserve Missing Coverage:** The assembler must preserve the `null` status of a feature if the underlying data is missing, rather than inferring it from other data.
5.  **Form Weights:** The `team_performance` feature must use the exact weights specified in the project scope: `latest_five_weight = 0.6` and `preceding_five_weight = 0.4`.

## 5. Missing Evidence and Dependencies

The design document identifies the following missing evidence and dependencies that must be resolved before the assembler can be fully implemented and tested:

1.  **Canonical Team and Fixture IDs:** The assembler relies on `canonical_fixture_id`, `home_team_id`, and `away_team_id`. The current state of the project, as evidenced in `docs/PROGRESS_TRACKER.md`, indicates that the identity registry is still in a review phase (P12.3) with no approved links. The assembler cannot proceed without a stable, approved set of canonical IDs.
2.  **Approved Competition-Season Crosswalk:** The `competition` and `season` fields in the request must be mapped to the correct source files. The `scripts/build_competition_season_scope_catalogue.py` output indicates that no approved app-to-engine competition-season crosswalk is present. The assembler needs a mechanism to resolve the `competition` and `season` strings to the correct file paths or data sources.
3.  **Feature Evidence Files:** The assembler needs to know the location and schema of the feature evidence files (e.g., `standings.csv`, `match_statistics.csv`, `team_performance.csv`). The current state of the project does not provide a definitive list of these files and their schemas.

## 6. Focused Tests

The following focused tests are proposed to validate the assembler's core logic:

1.  **Test: Successful Feature Assembly**
    *   **Input:** A valid fixture-bound feature request for a fixture with all requested features available.
    *   **Expected Output:** A feature record with all requested features populated with valid values and a `VALID` validation status.

2.  **Test: Missing Feature Handling**
    *   **Input:** A valid fixture-bound feature request for a fixture where one of the requested features is not available.
    *   **Expected Output:** A feature record with the missing feature set to `null`, a `MISSING_FEATURES` error in the `validation` object, and a `VALID` validation status.

3.  **Test: Form Weight Calculation**
    *   **Input:** A fixture-bound feature request for a fixture with team performance data.
    *   **Expected Output:** A feature record where the `team_performance` feature correctly applies the 60% / 40% weights to the latest and preceding five matches.

4.  **Test: No Imputation**
    *   **Input:** A fixture-bound feature request for a fixture with missing data in one of the feature evidence files.
    *   **Expected Output:** A feature record where the missing data is represented as `null`, and no imputed values are present.

5.  **Test: Invalid Data Type**
    *   **Input:** A fixture-bound feature request for a fixture where a feature value is of an unexpected type in the source data.
    *   **Expected Output:** A feature record with an `INVALID` validation status and an error message indicating the data type mismatch.

6.  **Test: Requested Feature Not in List**
    *   **Input:** A fixture-bound feature request with a feature type that is not supported by the assembler.
    *   **Expected Output:** A feature record with an `INVALID` validation status and an error message indicating the unsupported feature type.

## 7. Conclusion

This design document outlines the contract, logic, and validation for the fixture-bound feature record assembler. It highlights the critical dependencies on the identity registry and the competition-season crosswalk. The proposed focused tests will ensure the assembler's core logic is sound and adheres to the project's data quality rules. The implementation of this assembler is contingent upon the resolution of the missing evidence identified in Section 5.