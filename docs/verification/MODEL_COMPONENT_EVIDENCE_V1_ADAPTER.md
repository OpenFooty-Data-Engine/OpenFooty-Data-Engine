# Model component evidence v1 adapter

## Purpose

`openfooty.model_component_evidence_v1.build_model_component_evidence_v1`
serializes an existing unified pre-match feature record into the separate
`openfooty-model-component-evidence-v1` app contract.

It is an evidence-status adapter only. It does not calculate model scores,
normalize features, apply weights, infer missing values, approve evidence,
execute predictions, write a prediction ledger, or enable training.

## Identity requirements

The caller must provide an independently reviewed `canonical_target` mapping
containing canonical fixture, home-team, away-team, competition and season IDs,
plus the exact UTC kickoff. The adapter compares all six values with the
unified feature record and rejects any mismatch. It does not resolve provider
IDs, infer canonical IDs from names, or create crosswalks.

## Status mapping

- A complete feature is reported as `not_validated`, never `approved`.
  Completeness of the feature builder is not production approval.
- An incomplete feature is reported as `incomplete`.
- Availability observations without validated and calibrated team impact are
  reported as `observations_only`.
- Missing availability observations are reported as `not_supplied`.
- Every score, score unit and algorithm version remains null.
- Evidence references are emitted only for valid SHA-256 values already present
  in the feature record. Missing hashes remain missing and create a blocker.
- The original component weights are copied as fixed contract constants and
  are not applied to feature values.

## Activation policy

The adapter always emits `scoring_enabled=false`. It adds global blockers for
unimplemented weighted scoring, disabled prediction/training and the distinction
between feature completeness and production approval. A future producer must
not remove these blockers or mark components approved without separate,
evidence-backed validation and governance.

## Validation

The adapter tests cover schema validity, fixed 100% weights, null scores,
non-promotion of complete features, availability observations-only behavior,
missing availability, missing hash references, and exact fixture/team/
competition/season/kickoff mismatch rejection.

The adapter is not yet wired into the scheduled fixture response workflow or
the app transport. This commit establishes the serializer and its tests only.
