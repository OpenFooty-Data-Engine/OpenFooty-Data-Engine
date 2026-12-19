# Data pipeline consistency audit

Generated: `2026-12-19T13:20:00Z`

This report compares source permission, advertised capability and actual canonical rows.
It does not promote, repair or delete any record.

| Source | Control | Matrix canonical | Canonical rows | Verdict |
|---|---|---:|---:|---|
| espn | DOWNSTREAM_USE_APPROVED | False | match_statistics=8290 | `MATRIX_STALE_CANONICAL_FLAG` |
| pitchapi | DOWNSTREAM_USE_APPROVED | True | none | `APPROVED_NO_CANONICAL_ROWS` |
| cornerflick | DOWNSTREAM_USE_APPROVED | True | none | `APPROVED_NO_CANONICAL_ROWS` |
| openfootball | DOWNSTREAM_USE_APPROVED | True | fixtures=6217, results=3669, teams=159 | `CONSISTENT` |
| football-data-org | QUARANTINE_ONLY | False | none | `CONSISTENT_BLOCKED` |
| statsbomb | TECHNICAL_TEST_ONLY | False | none | `CONSISTENT_BLOCKED` |
| thesportsdb | REJECTED | False | none | `CONSISTENT_BLOCKED` |

## Findings

- `espn`: `MATRIX_STALE_CANONICAL_FLAG`
- `pitchapi`: `APPROVED_NO_CANONICAL_ROWS`
- `cornerflick`: `APPROVED_NO_CANONICAL_ROWS`

## Rule

A source is only consistent when its control status, capability-matrix
canonical flag and canonical rows agree. Any disagreement is a finding,
not an instruction to promote or backfill data.
