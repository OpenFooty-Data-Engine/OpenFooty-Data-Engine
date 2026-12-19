# Availability reconstruction policy (BT-03)

## Policy

The versioned policy is `config/availability_reconstruction.v1.json`.

| Dataset | Lag | Basis |
|---|---:|---|
| Results | 3 hours after kickoff | Conservative evaluation assumption; not a provider SLA |
| Match statistics | 24 hours after kickoff | Conservative evaluation assumption; not a provider SLA |

OpenFootball results have an explicit entry at three hours. Other sources use
the wildcard results entry.

## Modes

`observed_retrieval` uses the row's own `retrieved_at_utc`. It is the default
and the only mode allowed on the live path.

`reconstructed_kickoff_plus_lag` uses `kickoff_utc + lag_hours`. It is allowed
only on the evaluation path.

## Row fields

Every history row carries:

- `availability_basis`;
- `availability_utc`.

A reconstructed row also carries:

- `availability_policy_version`;
- `availability_source`;
- `reconstructed_at_utc`;
- `original_retrieved_at_utc`;
- `applied_lag_hours`.

The as-of filter compares `availability_utc`. It does not compare the raw
retrieval timestamp.

## Fail-closed behaviour

- Reconstructed rows missing any required provenance field are rejected.
- Reconstruction on the live path is rejected.
- An unknown source/dataset pair is rejected.
- A missing original retrieval timestamp is rejected.

## Code paths

- `src/openfooty/availability_reconstruction.py`
- `src/openfooty/prediction_evidence_package.py` (`_history_rows`)
- `src/openfooty/temporal_features.py`
- `src/openfooty/strength_of_schedule.py`
- `src/openfooty/strength_of_schedule_contract.py`

## Tests

- `tests/test_availability_reconstruction.py`
- `tests/test_prediction_evidence_history.py`
- `tests/test_strength_of_schedule.py`

Full suite: `2387 passed, 1 skipped, 93 subtests passed`.

## Not claimed

This policy does not claim that a provider published a result or statistic at
the reconstructed time. It records a declared evaluation assumption so later
audits can distinguish observed availability from reconstructed availability.


## Bundesliga proof

`diagnostics/AVAILABILITY_RECONSTRUCTION_2025_26_2026-12-19.json` applies the
policy to the 306 completed 2025/26 Bundesliga fixtures with an as-of cutoff of
2026-06-01.

| Mode | Rows | Result |
|---|---:|---|
| `observed_retrieval` | 0 | All rows were retrieved in December 2026, after the cutoff |
| `reconstructed_kickoff_plus_lag` | 306 | All rows available at kickoff plus three hours |

All 306 reconstructed rows carry every required provenance field. The live
path still refuses the reconstruction mode.
