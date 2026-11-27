# Feature data quality contracts — Layers 6, 7 and 8

## Status

<badge>Specified — not implemented or collection-approved</badge>

This specification defines the data-quality controls for standings/team performance, match statistics, and player availability. Public accessibility supplies blanket permission for private internal use; this specification does not itself initiate a collection run or activate model behavior.

## Common record contract

Every observation must retain:

- Source ID, publisher and exact source URL.
- Provider-native competition, season, fixture, team and player IDs.
- Retrieval timestamp in UTC and source-updated timestamp where published.
- Source timezone where source timestamps are not UTC.
- Raw response SHA-256 and raw-record SHA-256.
- Raw lifecycle/status, schema version and source activity/terms metadata (informational, not a private-use gate).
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

The agreed tactical/performance window remains ten matches, latest five weighted 60% and previous five 40%. If a required component is missing, stale, conflicted or fails record-level quality gates, the feature is NOT_READY. Do not impute and do not renormalize the remaining weights.

## Private-use policy and data-quality readiness

- Public accessibility supplies blanket permission for private internal discovery, technical evaluation, collection, retention, canonical ingestion, analytics, research, training, evaluation and prediction.
- Source activity/rights maps and model-readiness flags are informational metadata, not private-use gates.
- Source ON/OFF switches control new network retrieval only; they do not block offline use of retained data.
- Lifecycle labels such as `QUARANTINE_ONLY`, `HELD`, `REJECTED` and `TECHNICAL_TEST_ONLY` do not block private use; record-level quality determines eligible observations/features.
- Do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks, rate limits or other technical restrictions.
- Public redistribution, resale, sublicensing and commercial deployment remain separate decisions.
- Score agreement does not establish upstream independence; lineage remains relevant to corroboration confidence.
- Layer 6, 7 and 8 remain NOT_COMPLETE until implementation, official-source validation, field-level coverage, freshness, missingness, record-level quality and regression tests all pass.

The machine-readable version is `data/feature_data_quality_contracts_2026-11-27.json`.
