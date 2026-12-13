# Prediction evidence package v1

`openfooty.prediction_evidence_package` builds one read-only evidence package for
one canonical fixture. It is the engine side of the engine-to-app handoff. It
never calculates a component score, a probability, or a missing value.

## Contract

- Version: `openfooty-prediction-evidence-package-v1`
- Schema: `contracts/prediction-evidence-package.v1.schema.json`
- Builder: `build_prediction_evidence_package(...)`
- CLI: `python -m openfooty.prediction_evidence_package --request ... --output ...`

The package embeds the complete `prediction-data-response-v2` document, the
`strength-of-schedule-feature-v1` feature, optional availability evidence, and
the coverage and readiness assessment. The app validates the package hash and
the exact fixture identity before consuming it.

## Readiness

The package reports evidence readiness only, using `config/prediction_policy.v1.json`:

| State | Meaning |
| --- | --- |
| `FULL` | Every compulsory input meets the full threshold and nothing is provisional. |
| `LIMITED` | Minimum evidence exists, but one or more inputs are partial, provisional, or availability is unknown. |
| `BLOCKED` | A compulsory input is missing, invalid, or the fixture is not admitted. |

`missing_fields` names every absent or rejected input. `blockers` names the
reasons a forecast must not be produced. Missing results, missing scores and
postponed fixtures are blockers. Unknown player availability is a flag, never a
blocker for early or updated forecasts.

## What the engine supplies

- Canonical fixture, team and competition identity from the reviewed registries.
- Kickoff, lifecycle, confirmation status and freshness.
- Up to ten verified recent matches per team with source provenance.
- Venue-specific history.
- Strength of schedule with an as-of-kickoff opponent rating for every match.
- Per-match statistics that the app turns into a provisional tactical assessment.
- Optional availability evidence from `availability.csv`.
- Source snapshot file hashes and a package hash.

## Deliberate gaps

- Opponent ratings are produced only for a full ten-match window. A limited
  six-to-nine-match rating needs an approved calculation before it is counted.
- Tactical evidence is provisional until the measured tactical pipeline supplies
  validated metrics.
- Player availability has no approved team-impact score, so the app leaves the
  five-percent term out instead of inventing one.
- The engine does not fit or apply a score-to-probability mapping.

## Acceptance test

`tests/test_prediction_evidence_package.py` builds a twenty-team snapshot,
produces a package, validates it against both schemas, and proves that missing
scores, postponed fixtures and late-retrieved history block the forecast.
