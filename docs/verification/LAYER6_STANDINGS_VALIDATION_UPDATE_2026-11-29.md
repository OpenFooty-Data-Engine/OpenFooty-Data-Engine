> **30 November supersession note:** Item 2 below described null fields in the aggregate report, not absent fields in the raw provider response. Inspection of retained workflow artifact #15179070900 confirms that each standings table stores `overall`, `primary`, `tieBreakRule` and `scoreUnit` inside `data[*]`; the report collector incorrectly looked for these fields in `meta`. Engine PR #1052 fixes this offline extraction defect. The raw response's `meta.source = "upstream"` still does not identify the upstream publisher, and no official publisher as-of timestamp is exposed.

# Layer 6 standings validation — superseding update, 29 November 2026

**Status: PARTIAL.** This update records the offline adjudication of the three LaLiga Hypermotion rows that were unresolved in the 28 November consolidation. It does not add the comparison sets together or claim full Layer 6 qualification.

## Provider snapshot

- Provider: DataSportsAPI, season 2026/27.
- Workflow run: [#45955383797](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45955383797).
- Artifact: #15179070900.
- Provider snapshot retrieved: 2026-11-27T06:59:31Z (the Segunda raw response was retrieved at 07:01:40Z).
- Provider artifact SHA-256: 39df028014f2886c3374e60205369ad4368ccbc2eee6ee374a0843c49d411f42.
- Per-record upstream lineage remains unresolved.

## Comparison sets — denominators remain separate

| Existing evidence set | Sample | Result | Temporal and field limitations |
|---|---:|---|---|
| Same-date official audit | 42 rows | 42 exact, 0 conflicts | Same UTC date, not same instant; Bundesliga 18, Serie A 20, LaLiga top four 4 |
| Official expansion | 52 rows | 49 direct exact; 3 LaLiga Hypermotion rows now adjudicated | Official table as-of timestamps absent; UEFA Conference League covers 12 of 36 rows |
| SPFL + Saudi expansion | 18 rows | 18 exact | SPFL page predates provider snapshot by about 33 hours; Saudi timestamp unknown and only top six shown |
| UEFA Europa League | 20 rows / 180 fields | 20 rows and 180 fields exact | Official table published 26 Nov; provider snapshot 27 Nov; top eight and bottom twelve only |
| Premier League full table | 20 rows / 80 fields | 20 rows and 80 fields exact | Official as-of timestamp absent; only position, played, goal difference and points |
| Older LaLiga context | 20 rows | 20 exact | Three-day-old official table; excluded from same-date denominator |

Do not sum these row counts. The sets overlap by competition/team and differ in temporal class and field scope. Only the 42-row audit is labelled same-date, and even it is not same-instant evidence.

## Superseding adjudication: three LaLiga Hypermotion rows

The official LALIGA club-results pages were filtered to league matches completed before the DataSportsAPI snapshot cutoff. Copa del Rey matches and post-cutoff league matches were excluded.

| Club | Reconstructed official state at provider cutoff | Provider row | Decision |
|---|---|---|---|
| Albacete BP | 15 played, 4-1-10, 13 points | 15 played, 4-1-10, 13 points | Exact after dated-results reconstruction |
| AD Ceuta FC | 15 played, 1-2-12, 5 points | 15 played, 1-2-12, 5 points | Exact after dated-results reconstruction |
| Real Sociedad B | 15 played, 3-4-8, 13 points; ranked above Albacete by head-to-head | 15 played, 3-4-8, 13 points; position 19 | Row statistics exact; ordering consistent with official head-to-head and RFEF Circular 84 Article 17 |

Evidence:
- [Detailed historical as-of reconstruction](DATASPORTSAPI_LALIGA_STANDINGS_ASOF_RECONSTRUCTION_2026-11-28.md).
- [Official Albacete results](https://www.laliga.com/en-US/clubs/albacete-bp/results).
- [Official AD Ceuta results](https://www.laliga.com/en-US/clubs/ad-ceuta-fc/results).
- [Official Albacete–Real Sociedad B head-to-head](https://www.laliga.com/en-US/match/temporada-2026-2027-laliga-hypermotion-albacete-bp-r-sociedad-b-2).
- [RFEF Circular 84, 2026/27](RFEF_CIRCULAR_84_STANDINGS_RULES_2026-27.md).

The earlier three LaLiga Hypermotion differences are therefore no longer unresolved for this retained snapshot. The official page's missing as-of timestamp is handled through dated match-result reconstruction, not by assuming its current live table was contemporaneous.

## Remaining technical gaps

1. Provider per-record upstream lineage is unresolved.
2. DataSportsAPI overall-table and tie-break metadata are null.
3. The retained 2025/26 archive has position ties in four snapshots; 2026/27 has ties in three snapshots. Those tie orders need competition-specific official rules and dated evidence.
4. Two four-point arithmetic differences have provider deduction notes; deductions must remain explicit and must not be treated as unexplained points-formula conflicts.
5. Postponed-match timing, split/group tables and competition-specific table scopes still require official rules and as-of evidence.
6. Several official comparison sets are partial in field or table scope, and the source publication timestamp is missing for multiple publishers.

## Decision

**Layer 6 remains PARTIAL.** The three disputed Segunda rows are reconciled, but broader competition/field coverage, as-of semantics, provider lineage, tie-break metadata, deductions and postponed-match behavior remain open. No source promotion, canonical standings write, feature activation, training, prediction, or model-weight change occurred.
