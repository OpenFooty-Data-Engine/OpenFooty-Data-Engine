# Data pipeline consistency audit

Generated: `2026-12-19T13:40:00Z`

This report compares source permission, advertised capability and actual canonical rows.
It does not promote, repair or delete any record.

| Source | Control | Matrix canonical | Canonical rows | Verdict |
|---|---|---:|---:|---|
| espn | DOWNSTREAM_USE_APPROVED | True | match_statistics=8290 | `CONSISTENT` |
| pitchapi | DOWNSTREAM_USE_APPROVED | True | match_statistics=5452 | `CONSISTENT` |
| cornerflick | DOWNSTREAM_USE_APPROVED | True | match_statistics=366 | `CONSISTENT` |
| openfootball | DOWNSTREAM_USE_APPROVED | True | fixtures=6217, results=3669, teams=159 | `CONSISTENT` |
| football-data-org | DOWNSTREAM_USE_APPROVED | False | none | `APPROVED_NO_CANONICAL_ROWS` |
| statsbomb | DOWNSTREAM_USE_APPROVED | False | none | `APPROVED_NO_CANONICAL_ROWS` |
| thesportsdb | DOWNSTREAM_USE_APPROVED | False | none | `APPROVED_NO_CANONICAL_ROWS` |

## Findings

- `football-data-org`: `APPROVED_NO_CANONICAL_ROWS`
- `statsbomb`: `APPROVED_NO_CANONICAL_ROWS`
- `thesportsdb`: `APPROVED_NO_CANONICAL_ROWS`

## Rule

A source is only consistent when its control status, capability-matrix
canonical flag and canonical rows agree. Any disagreement is a finding,
not an instruction to promote or backfill data.
