# Layer 6 standings validation consolidation — 28 November 2026

**Status: PARTIAL.** This report consolidates retained official-comparison evidence; it does not claim a new provider collection or new official-source retrieval.

## Source and scope

- Provider: DataSportsAPI, 2026/27 current season.
- Retained provider snapshot: workflow run [#45955383797](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45955383797), artifact 15179070900.
- Artifact SHA-256: 39df028014f2886c3374e60205369ad4368ccbc2eee6ee374a0843c49d411f42.
- Provider snapshot timestamp: 27 November 2026, 06:59:31 UTC.
- Per-record upstream lineage remains unresolved.

## Evidence sets (kept separate)

| Existing audit | Sample | Result | Time/scope qualification |
|---|---:|---:|---|
| Same-date official audit | 42 rows | 42 exact, 0 conflicts | Provider and official crawl share UTC date; publisher timestamps are date-level, not same-instant |
| Official expansion | 52 rows | 49 exact, 3 conflicts | Official as-of timestamps absent; UEFA Conference League only 12 of 36 rows |
| SPFL + Saudi expansion | 18 rows | 18 exact, 0 conflicts | SPFL page updated 25 Nov; Saudi as-of time absent and only top six visible |
| UEFA Europa League | 20 rows / 180 fields | 20 rows and 180 fields exact | Official table published 26 Nov; provider snapshot 27 Nov; top eight and bottom twelve only |
| Premier League full table | 20 rows / 80 fields | 20 rows and 80 fields exact | Full table; official as-of timestamp absent; only position, played, GD and points |
| Older La Liga cross-check | 20 rows | 20 exact | Three-day-old official page; context only, excluded from same-date denominator |

The machine-readable consolidation records each source, denominator, time class, field scope, unresolved conflict and limitation. The sets are **not added together**: some competitions/teams overlap, and the temporal and field scopes differ. Only the 42 same-date rows are reported as a separate same-date denominator, and even those are not certified as same-instant because official page capture times are date-level.

## Conflicts and semantic controls

Three LaLiga Hypermotion rows remain unresolved: Albacete BP, R. Sociedad B and AD Ceuta FC. No provider values were rewritten. The R. Sociedad B difference is rank-only while the row statistics match; the other two rows have played/results/points differences requiring time adjudication.

DataSportsAPI overall-table and tie-break metadata are null. Existing 2025/26 archive checks contain tied positions in four snapshots; 2026/27 contains ties in three snapshots. These require competition-specific official tie-break evidence. Provider-noted deductions and postponed-match effects must remain explicit; a points-formula difference must not automatically be treated as a data error.

## Decision

- Layer 6 remains **partial**.
- No source promotion, canonical ingestion, feature activation, training or prediction is authorized.
- No missing value is imputed and no conflict is auto-resolved.
- No model weights or app prediction logic are changed.

Machine-readable report: data/verification/layer6_standings_validation_consolidated_2026-11-28.json.
