# Feature data quality contracts — Layers 6, 7 and 8

## Status

<badge>Specified and partially implemented — not complete or collection-approved</badge>

This specification defines the evidence and quality controls required before collecting or using standings/team performance, match statistics, or player availability. Existing partial implementations include temporal_features.py, strength_of_schedule.py and model_feature_record.py for Layer 6; tactical_features.py and espn_tactical_features.py for Layer 7; and fpl_pre_match_availability.py for Premier League Layer 8. Their existence does not establish complete layer acceptance, source rights or production readiness. This specification does not authorize new provider calls or model use.

## Common record contract

Every observation must retain:

- Source ID, publisher and exact source URL.
- Provider-native competition, season, fixture, team and player IDs.
- Retrieval timestamp in UTC and source-updated timestamp where published.
- Source timezone where source timestamps are not UTC.
- Raw response SHA-256 and raw-record SHA-256.
- Raw lifecycle/status, schema version and source activity-rights decision.
- Explicit quality state: observed, validated, quarantined, missing, not provided, stale, conflict, not applicable, unknown, not ready or ready.

**No imputation.** Missing statistics are not zero. Retrieval time is not a substitute for source update time. A source without a documented freshness signal is not automatically fresh. Ambiguous team/player identities are not automatically linked.

## Layer 6 — standings and team performance

### Standings

The grain is one team per competition, season and official snapshot. Preserve rank, played, won, drawn, lost, goals for, goals against, goal difference and points exactly as published. Home/away splits are separate source fields; do not synthesize them from the overall table.

Validation checks include team-set reconciliation, unique team rows per snapshot, played = W + D + L where applicable, and goal difference = GF − GA. Points arithmetic is checked only when the competition's scoring rules and deductions are known. Each snapshot must have an as-of time; if the source does not publish one, freshness is unknown.

### Team performance

The grain is one team-side observation per completed fixture. Preserve home/away context, goals for/against, result, exact fixture identity and explicit final lifecycle state.

The agreed performance window is exactly ten completed matches. For the relevant tactical/performance ratings, the latest five carry 60% and the preceding five 40%. Fewer than ten validated matches means NOT_READY. Do not silently extend the window, impute a match, or mix seasons. Opponent strength must reference a versioned standings/rating snapshot.

## Layer 7 — match statistics

The grain is one fixture-side/statistic observation per team and match. Candidate fields include possession, attempted/completed passes, pass accuracy, shots, shots on target/off target, corners, fouls, cards, saves, offsides and xG, but only where a source actually supplies them.

Preserve source-defined units, metric definitions and periods. A missing or unsupported field is NOT_PROVIDED or MISSING, never zero. Home and away values remain separately attributable. Do not merge metrics from providers with incompatible definitions or units. Report field-level coverage by competition, season, provider and fixture.

## Layer 8 — player information and availability

The grain is one player status observation per player/team/source/time. Permitted status values in the schema are AVAILABLE, INJURED, SUSPENDED, DOUBTFUL, OUT, NOT_REPORTED and UNKNOWN.

Prefer official club, league or competition statements. A player's absence from a lineup is not evidence of injury or unavailability. If no explicit status is published, retain UNKNOWN/NOT_REPORTED. Preserve observed time, effective time and validity end where supplied. Player identity requires exact evidence; no fuzzy roster merge.

## Model interface — unchanged

| Component | Weight |
|---|---:|
| Recent form | 20% |
| Goals scored | 10% |
| Goals conceded | 10% |
| Home/away | 10% |
| Strength of schedule | 15% |
| Player availability | 5% |
| Tactical analysis | 30% |
| Playing style / defensive structure / attacking approach / tactical compatibility | 6% / 7% / 7% / 10% |

The agreed tactical/performance window remains ten matches, latest five weighted 60% and previous five 40%. If a required component is missing, stale, conflicted or not rights-approved, the feature is NOT_READY. Do not impute and do not renormalize the remaining weights.

## Rights and readiness gates

- Collection requires `COLLECTION_APPROVED` for the specific source and activity.
- Model feature use requires `DOWNSTREAM_USE_APPROVED` for the specific source and activity.
- `QUARANTINE_ONLY`, `ASSESSMENT_REQUIRED` and `HELD` data cannot enter canonical or model layers.
- Score agreement does not establish upstream lineage or data rights.
- Layers 6, 7 and 8 remain NOT_COMPLETE: some feature and availability modules exist, but implementation coverage, official-source validation, field-level coverage, freshness, missingness, rights and regression tests have not all passed.

The machine-readable version is `data/feature_data_quality_contracts_2026-11-27.json`.
