# Model component evidence v1 adapter

## Purpose

`openfooty.model_component_evidence_v1.build_model_component_evidence_v1`
serializes an existing unified pre-match feature record into the separate
`openfooty-model-component-evidence-v1` app contract.

It is an evidence-status adapter only. It does not calculate model scores,
normalize features, apply weights, infer missing values, approve evidence,
execute predictions, write a prediction ledger, or enable training.

## Identity requirements

The producer derives canonical fixture, home-team, away-team, competition and
season IDs plus exact UTC kickoff from the validated v2 response. A source
feature record is separately bound by exact source fixture ID, source ID,
canonical team IDs, competition, season and kickoff. Provider-native fixture
IDs are not incorrectly assumed to equal canonical fixture IDs. The adapter
does not resolve provider IDs, infer canonical IDs from names, or create
crosswalks.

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

## Workflow artifact

The prediction-fixture-request workflow now emits
`model_component_evidence_v1.json` beside the v2 response whenever the v2
response is `DATA_AVAILABLE`. The producer validates the v2 response before
deriving the canonical fixture identity, then validates the emitted envelope
against the v1 schema.

The workflow currently has no fixture-specific unified feature-record input.
Therefore its default artifact reports all ten components as
`not_supplied`, with null scores and scoring disabled. The producer accepts an
explicit `--feature-record` path for a future upstream feature-record producer;
it rejects source fixture, source, team, competition, season or kickoff
mismatches. It does not search for or guess a feature-record file.

The app transport/consumer is not yet wired. This milestone establishes a
real, fixture-bound blocked artifact in the Engine workflow, not production
component evidence and not end-to-end prediction readiness.
