# Fixture readiness evidence v1 — A3.2

**Status:** additive, offline assessment implementation  
**Date:** 29 November 2026

## Separate evidence axes

The assessment does not collapse source labels, schedule confirmation, kickoff conversion, provenance or freshness into one status.

- `source_reported_status`: normalized display of the retained row's raw status. It is not proof that a fixture is officially scheduled.
- `lifecycle_status`: populated only from an exact reviewed schedule-evidence record; otherwise `unknown`.
- `schedule_confirmation_status`: `confirmed`, `conflicted` or `unconfirmed`. Evidence must match source ID, source fixture ID, source row hash, competition and season, and carry reviewer, timestamp and evidence references.
- `kickoff_at_utc`: derived only from an explicit local date, local clock and IANA timezone using the existing strict DST-aware converter. Missing, invalid, nonexistent or ambiguous clocks remain null.
- `provenance_status`: requires source ID, HTTPS source URL, retrieval timestamp and parser version.
- `freshness_status`: computed from the retrieval timestamp and an explicitly supplied positive freshness limit. No hidden default is applied.

## Prediction-ready rule

The assessment marks a fixture ready only when canonical fixture identity is evidence-reviewed, schedule evidence confirms lifecycle `scheduled`, kickoff conversion is exact, provenance is valid and the retained source snapshot is fresh. Any disagreement between the source-reported status and reviewed lifecycle is a conflict.

## Current-state implication

No reviewed schedule evidence has been created by this change. A row whose raw source status says `scheduled` remains unconfirmed and not prediction-ready until separately reviewed evidence exists. This prevents future dates or source status strings from becoming schedule confirmation by assumption.

## Safety

Read-only input, deterministic output, zero provider requests, zero writes. Schema v6 and the identity projection v1 are unchanged. No lifecycle evidence is auto-approved, and no model features or scores are generated.
