# Home/away performance evidence v1

This feature converts the existing canonical team-history profiles into a descriptive venue-split evidence record for the selected canonical fixture.

## What it emits

For the last ten verified completed matches of each selected team, it preserves:
- canonical opponent UUID and home/away venue;
- UTC kickoff, goals for and against, derived W/D/L and points;
- fixture and result provenance (plus available team-statistics provenance);
- separate home-venue and away-venue match counts, points, points rate, goals for/against and goal difference.

## Boundaries

- The input profiles must use `openfooty-canonical-team-history-profile-v1` and exact canonical team IDs from the selected fixture.
- Target fixture identity and source provenance are required; target retrieval must predate kickoff.
- Every historical match must predate target kickoff. Every evidence retrieval timestamp must also predate target kickoff.
- Histories must be chronological, unique by source fixture ID, and count/completeness metadata must agree.
- A venue with no observations retains a null points rate. Incomplete team history remains incomplete.
- The output is descriptive evidence only. It does not calculate a model score, apply weights, impute missing values, or enable prediction execution.

The feature deliberately does not invent a weighting formula for the home/away model component. The existing model's 10% home/away weight is unchanged; a scoring rule requires separate approval and calibration evidence.

## Identity readiness

This producer consumes already-reviewed canonical team profiles; it does not promote source team IDs. The currently staged OpenFootball identity seed remains unreviewed, so it cannot by itself supply production-ready profiles.
