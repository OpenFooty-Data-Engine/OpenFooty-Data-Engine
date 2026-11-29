# Canonical strength-of-schedule build

## Purpose

Build the existing leakage-safe opponent-strength and strength-of-schedule calculation using retained results, but only after exact source-native team IDs have been projected through the engine-owned canonical identity registry.

## Identity gate

For each side of every history or target fixture, all of the following are required:

1. An exact source ID + source team ID + competition ID + season ID link.
2. The source link has status `approved`.
3. The canonical team has identity status `evidence_reviewed`.
4. The canonical team has a `confirmed` membership for that exact competition and season.

Candidate, ambiguous, missing, rejected or differently scoped records are not projected. Unresolved history rows are excluded and counted; unresolved target fixtures are blocked. Team names are never used as fallback keys.

## Calculation

The build delegates to `openfooty.strength_of_schedule.build_strength_of_schedule_features` and validates each result with the existing v1 semantic/schema validator. It preserves the two-season limit, strict pre-kickoff and retrieval-time boundaries, ten-match window, 60% latest-five / 40% preceding-five weighting, same-competition default, and no-imputation policy.

The v1 feature payload is wrapped with the registry namespace and exact target-side mapping evidence. The v1 schema is not changed.

## Automation

The GitHub Actions workflow runs:
- automatically when the offline 11footy two-season scope audit completes successfully;
- automatically when the identity registry or build code changes on `main`;
- manually through `workflow_dispatch`, using a previously retained offline artifact run ID.

It downloads an existing GitHub Actions artifact only. It does not call football providers or perform natural collection.

## Current known limitation

The 29 November registry snapshot contains 156 canonical team seed rows, 156 candidate source links and 156 candidate memberships. It contains zero approved source links and zero confirmed memberships. The current retained 11footy data is a separate source namespace and has no approved exact-scope links in that registry. Therefore the first automatic build is expected to produce a blocked report with zero canonical features. This is intentional: no unreviewed source IDs are silently promoted.

## Safety boundary

This is a read-only feature audit. It does not create or approve identity decisions, mutate the registry or schema-v6 datasets, write production data, activate model features, change weights, train, predict, or write the prediction ledger. A built feature remains an audit artifact until separately validated and approved for downstream use.
