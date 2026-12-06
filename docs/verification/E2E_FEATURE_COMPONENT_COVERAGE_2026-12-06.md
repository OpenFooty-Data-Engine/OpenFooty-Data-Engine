# E2E Feature Component Coverage — 6 December 2026

## Overview
This document tracks the coverage of specific feature components across the target competitions and teams, distinguishing between evidence snapshots (what has been observed in a specific artifact) and provider capabilities (what the provider claims to offer). This distinction is critical for understanding the current state of data availability versus the potential of a source.

## Current Evidence Snapshot (GOAL API Artifact #15932846882)

The current official GOAL API artifact (ID #15932846882) is **schedule-only**. It provides fixture schedules but does not include the following endpoints:

- `GET /teams/:id/results`
- `GET /teams/:id/statistics`
- `GET /fixtures/:id/statistics`
- `GET /fixtures/:id/lineups`
- `GET /results/date/:date`

**Status for Everton/Fulham:** These endpoints have **not yet been probed** for Everton and Fulham. A separate four-request raw probe is being prepared to test these capabilities.

**Note:** The status is explicitly 'not present in this artifact / not yet probed', not 'provider does not offer'. This means the provider may support these endpoints, but they have not been verified in the current artifact or through a dedicated probe for these teams.

## Provider Capabilities (Official Documentation)

The official GOAL API documentation lists the following endpoints:

- `GET /teams/:id/results`
- `GET /teams/:id/statistics`
- `GET /fixtures/:id/statistics`
- `GET /fixtures/:id/lineups`
- `GET /results/date/:date`

These endpoints are documented as part of the provider's capabilities, but their actual availability and data quality for the current season and target teams have not been confirmed through the current evidence snapshot or a dedicated probe.

## Feature-Gap Counts

The following feature-gap counts remain unchanged from the previous report:

- **Everton:** [Insert previous count here]
- **Fulham:** [Insert previous count here]

**Note:** No feature is marked as complete, and no data availability is inferred. The counts reflect the gap between the current evidence snapshot and the desired feature set.