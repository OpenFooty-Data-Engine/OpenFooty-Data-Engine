# Model component evidence contract v1

**Status:** contract-only; scoring, prediction, training and app activation remain disabled.  
**Contract:** `openfooty-model-component-evidence-v1`  
**Weight configuration:** `openfooty-original-model-weights-v1`

## Purpose

Provide a separately versioned, machine-validatable envelope for the exact model-component evidence the app will eventually consume. The existing prediction-data response v2 remains unchanged. This contract does not calculate scores, infer values from observations, approve evidence, or change prediction readiness.

## Fixed component weights

| Component | Weight |
|---|---:|
| Recent form | 20% |
| Goals scored | 10% |
| Goals conceded | 10% |
| Home/away | 10% |
| Strength of schedule | 15% |
| Player availability | 5% |
| Playing style | 6% |
| Defensive structure | 7% |
| Attacking approach | 7% |
| Tactical compatibility | 10% |
| **Total** | **100%** |

The four tactical subcomponents total 30%. The ten-match history and 60/40 recency policy remain governed by the existing model contract and are not redefined here.

## Required evidence envelope

Each response binds to one canonical fixture, both canonical team IDs, competition, season and exact UTC kickoff. Each component carries its fixed weight, an explicit status (`not_supplied`, `incomplete`, `observations_only`, `not_validated`, or `approved`), score, score unit, algorithm version, evidence references and blockers.

For every status other than `approved`, score must be null. An approved component requires a numeric score, a non-empty unit, algorithm version and at least one evidence reference, with no outstanding component blockers. Unknown or missing values must never be encoded as zero.

The top-level `scoring_enabled` flag may be true only when all ten components are approved and the top-level blocker list is empty. This flag is not permission to execute a prediction: fixture identity, schedule, data freshness, model governance and app-side action gates remain independently required.

## Non-goals and safety

- No scoring formula is implemented by this contract.
- No score range or normalization is assumed; each algorithm must declare its score unit and version.
- No missing-weight renormalization, imputation or weight changes are permitted.
- The existing prediction-data response v2 schema and producer remain unchanged.
- The contract does not activate Layer 7 metrics, Layer 8 player impact, tactical compatibility, training or predictions.

## Validation

`tests/test_model_component_evidence_contract_v1.py` checks the blocked baseline, fixed weights, mandatory fixture identity, score-null semantics for unapproved evidence, evidence requirements for an approved component, and fail-closed scoring activation.
