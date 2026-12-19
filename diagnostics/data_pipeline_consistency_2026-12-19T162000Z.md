# Data pipeline consistency audit

Generated: `2026-12-19T16:20:00Z`

This report compares source permission, advertised capability and actual canonical rows.
It does not promote, repair or delete any record.

| Source | Control | Matrix canonical | Canonical rows | Verdict |
|---|---|---:|---:|---|
| espn | DOWNSTREAM_USE_APPROVED | True | match_statistics=8290, results=2, source_observations=6 | `CONSISTENT` |
| pitchapi | DOWNSTREAM_USE_APPROVED | True | match_statistics=5452 | `CONSISTENT` |
| cornerflick | DOWNSTREAM_USE_APPROVED | True | match_statistics=5341 | `CONSISTENT` |
| openfootball | DOWNSTREAM_USE_APPROVED | True | fixtures=6217, results=3669, teams=159 | `CONSISTENT` |
| football-data-org | DOWNSTREAM_USE_APPROVED | True | source_observations=189680 | `CONSISTENT` |
| statsbomb | DOWNSTREAM_USE_APPROVED | True | fixtures=40, match_statistics=20, results=40, teams=1 | `CONSISTENT` |
| thesportsdb | DOWNSTREAM_USE_APPROVED | True | standings=6 | `CONSISTENT` |
| highlightly | DOWNSTREAM_USE_APPROVED | True | source_observations=60 | `CONSISTENT` |
| api-ninjas | DOWNSTREAM_USE_APPROVED | True | fixtures=25, source_observations=72, teams=34 | `CONSISTENT` |
| goal-api | DOWNSTREAM_USE_APPROVED | True | fixtures=46, source_observations=6530, teams=46 | `CONSISTENT` |
| football-charts-free-api | DOWNSTREAM_USE_APPROVED | True | results=144, source_observations=64939 | `CONSISTENT` |
| fpl | DOWNSTREAM_USE_APPROVED | True | player_availability=917, team_availability=20 | `CONSISTENT` |
| football-data-co-uk | DOWNSTREAM_USE_APPROVED | True | results=93, source_observations=12633 | `CONSISTENT` |
| premier-league-pulselive | DOWNSTREAM_USE_APPROVED | True | match_statistics=2807, results=8, source_observations=24 | `CONSISTENT` |

## Findings


## Rule

A source is only consistent when its control status, capability-matrix
canonical flag and canonical rows agree. Any disagreement is a finding,
not an instruction to promote or backfill data.
