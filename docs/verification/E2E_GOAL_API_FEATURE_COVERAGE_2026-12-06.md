# E2E GOAL API Feature Coverage — 2026-12-06

## Executive Summary

This document provides a machine-readable, evidence-backed assessment of the feature coverage provided by the GOAL API for the 2026/27 season. It is a read-only verification of the data available from the artifact and is not a claim of model readiness. The assessment is based on the following artifacts:

- **OpenFootball Artifact #15913916175**: `results.csv`, `fixtures.csv`, `teams.csv`
- **GOAL API Artifact #15932846882**: Schedule-only captured artifact; historical/results/statistics endpoints not yet probed for Everton/Fulham
- **DataSportsAPI Stats Artifact #15935102995**: 11 fixtures across competitions (Tottenham-Fulham in Premier League; none for Everton)
- **OpenFootball match_statistics.csv**: 0 rows
- **FPL Artifact #15913443248**: Aggregate diagnostics only, prediction_use=false, no validated team-impact score

## Component Matrix

| Component | Implementation/evidence state | Production readiness |
|---|---|---|
| **Recent form, goals for/against, home/away** | **Incomplete (<10 current-season history)** | **Not ready** |
| **Strength of schedule** | **Incomplete (<10 current-season history)** | **Not ready** |
| **Player availability** | Observations-only/not validated | **Not ready** |
| **Playing style, defensive structure, attacking approach** | **Unavailable/incomplete** | **Not ready** |
| **Tactical compatibility** | **Unavailable/incomplete** | **Not ready** |

## Evidence and Rationale

### 1. Fixture and Result Verification

- **Everton**: 4 completed 2026/27 results (from OpenFootball artifact #15913916175)
- **Fulham**: 4 completed 2026/27 results (from OpenFootball artifact #15913916175)
- **GOAL API**: The retained artifact #15932846882 is schedule-only. Current [official API documentation](https://goal-api.com/documentation) also lists `GET /teams/:id/results`, `GET /teams/:id/statistics`, `GET /fixtures/:id/statistics`, `GET /fixtures/:id/lineups`, and `GET /results/date/:date`; these endpoints have not yet been probed for Everton/Fulham. The absence of those payloads from this artifact is not evidence that the provider lacks the endpoints.
- **DataSportsAPI**: 11 fixtures across competitions, only Tottenham-Fulham in Premier League, none for Everton. Not enough for a 10-match history for either team.

### 2. Tactical and Statistical Data

- **OpenFootball match_statistics.csv**: 0 rows.
- **FPL Artifact #15913443248**: Aggregate diagnostics only, prediction_use=false, no validated team-impact score.

### 3. Availability Evidence

- Availability observations are present in the FPL artifact but are not validated for a team-impact score.

## Conclusion

The current retained GOAL API artifact provides only schedule information. The provider documentation lists historical results and statistics endpoints, but no response evidence from those endpoints has yet been captured for Everton/Fulham. The separate four-request raw probe will determine whether current-season histories and statistics are actually available. Until that evidence is reviewed, the existing component gaps remain unchanged: recent form/goals/home-away and SoS are incomplete, tactical/statistics are unavailable/incomplete, and availability is observations-only/not validated.