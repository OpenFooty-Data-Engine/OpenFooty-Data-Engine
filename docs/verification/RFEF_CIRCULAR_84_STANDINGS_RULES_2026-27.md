> **Update (1 December 2026):** The official Circular 84 PDF has now been read and the 2026/27 Primera provisions have been extracted separately in [the Primera Article 10 rule review](LAYER6_RFEF_PRIMERA_RULE_EXTRACTION_2026-12-01.md) and [machine-readable extract](../../data/verification/layer6_rfef_primera_rule_extract_2026-12-01.json). The original extract below remains explicitly scoped to Segunda. The 29 November [Layer 6 validation update](LAYER6_STANDINGS_VALIDATION_UPDATE_2026-11-29.md) supersedes the earlier three-row Segunda comparison using dated official match-result reconstruction.

# RFEF Circular 84 — 2026/27 Primera and Segunda División standings rules

## Source identity and effective period

- Issuer: Real Federación Española de Fútbol (RFEF).
- Circular: No. 84, season 2026/27.
- Title: *Normas Reguladoras y Bases de Competición de los Campeonatos Nacionales de Liga de Primera y Segunda División*.
- Official circular index: https://rfef.es/es/federacion/normativas-y-circulares/circulares?page=4
- Exact official PDF: https://rfef.es/sites/default/files/pdf/circulares/1._Circular_84_-_CNL_Primera_y_Segunda_Division___Anexo.pdf?cb=6df81e55
- Index notification date: 30 June 2026.
- Approval stated in the PDF: Comisión Delegada de la Asamblea General, 18 June 2026.
- Entry into force stated in the PDF: 1 July 2026; remains in force until the end of the season.

This document records the current-season official rules relevant to standings interpretation. It does not itself validate a provider snapshot or establish the as-of time of an official standings page.

## Primera División / LaLiga EA Sports

The 2026/27 Primera provisions have been extracted from the same official PDF and are recorded separately in [the Primera rule extraction](LAYER6_RFEF_PRIMERA_RULE_EXTRACTION_2026-12-01.md).

### Articles 6 and 7 — regular league structure

Primera División has 20 clubs in one group. The regular competition has 38 matchdays with home-and-away fixtures. Points are three for a win, one for a draw and zero for a defeat.

### Article 10 — final-classification tie-breaks

For **two clubs level on points**, the exclusive order is:

1. Greater goal difference in matches played between them.
2. Greater overall competition goal difference.
3. More goals scored overall.
4. Better fair-play classification.
5. A match at a neutral venue designated by RFEF, after hearing LALIGA and the affected clubs and seeking consensus.

For **more than two clubs level on points**, the order is:

1. Points obtained in matches among the tied clubs only (mini-table). If all clubs have different points in that mini-table, no further criteria are applied. The next criterion is used only if two clubs remain level on points in the mini-table.
2. Greater goal difference in matches among the tied clubs.
3. Greater overall competition goal difference.
4. More goals scored overall.
5. Better fair-play classification.
6. A neutral-venue match designated by RFEF after hearing LALIGA and the affected clubs.

The multi-club clause is transcribed as written. No recursive mini-table behaviour is inferred beyond its stated stop condition.

### Articles 11 and 31 — exclusion and suspended matches

Article 11 treats a club excluded after two non-appearances (except force majeure), or a withdrawing club, as a non-participant placed last with zero points and counted among relegation places. This is not a general discretionary points-deduction schedule.

Article 31 provides the shared suspended-match timing rule: the away team remains in or sufficiently near the locality so the match can resume within 24 hours if the cause ends; otherwise LALIGA sets a new date after hearing the affected clubs and RFEF.

### Explicit limits

- Article 10 concerns final classification. It does not specify when both head-to-head fixtures must have been completed before applying the head-to-head criterion.
- Fair-play classification is named, but this extraction does not infer a numeric direction or scoring formula.
- The one-group 20-club structure does not establish any split or group phase; provider zone labels are not used as evidence of a split.
- The provider's generic tie-break string does not explicitly establish the Article 10 head-to-head goal-difference measure, fair-play criterion or neutral-venue decider. Provider equivalence remains unapproved.
- The official publisher as-of timestamp and DataSportsAPI upstream per-record lineage remain unknown.

## Segunda División / LaLiga Hypermotion

### Article 14 — regular league system

The regular league has 42 matchdays, with clubs playing each other home and away. Points are awarded as three for a win, one for a draw and zero for a defeat. Final regular-season classification is based on points. Positions 3–6 qualify for the promotion play-off.

### Article 17 — final-classification tie-breaks

For **two clubs level on points**, the order is exclusive and sequential:

1. Greater goal difference in matches between the two clubs.
2. Greater overall competition goal difference.
3. More goals scored overall.
4. Better fair-play classification.
5. A match at a neutral venue designated by RFEF, after hearing LALIGA and the affected clubs and seeking consensus.

For **more than two clubs level on points**, the order is:

1. Points obtained in matches among the tied clubs only (mini-table). The clause states that if all clubs have different points in this mini-table, no further criteria are applied. It proceeds to the second criterion only if two clubs remain level on points in this mini-table.
2. Greater goal difference in matches among the tied clubs.
3. Greater overall competition goal difference.
4. More goals scored overall.
5. Better fair-play classification.
6. A neutral-venue match designated by RFEF after hearing LALIGA and the affected clubs.

The multi-club wording above is intentionally transcribed as written. This audit does not infer additional recursive mini-table behaviour beyond the clause.

### Article 16 — filial and dependent teams

A filial/dependent team cannot be in the same division as its parent/first team. If a parent team is relegated into the division occupied by its filial/dependent team, the latter is relegated to the next lower category.

If a filial/dependent team finishes first or second in Segunda, it may be declared champion for honorary purposes but cannot be promoted. If it finishes in a position that would grant automatic promotion or a play-off place, it cannot be promoted or enter the play-off; the available place passes to the next best-ranked eligible club.

### Article 18 — exclusion and non-appearance

A club excluded after two non-appearances, except where caused by force majeure, or a club that withdraws, is treated as a non-participant, placed last with zero points and counted among the relegation places, with other applicable federation consequences.

This is a specific exclusion/withdrawal consequence, not a general discretionary points-deduction schedule.

### Article 31 and force majeure — postponed or suspended matches

Where a match is suspended before it begins or before it is completed, the away team must remain in or sufficiently near the locality so that, if the cause ends, the match can be played within the following 24 hours. If the cause persists, LALIGA determines a new date after hearing the affected clubs and RFEF.

The extraordinary force-majeure provision states that the competition bases may be modified during the season only for force majeure, through the specified Comisión Delegada de la Asamblea de la RFEF process on a unanimous proposal from the coordination-convention monitoring commission.

## Application to the retained 27 November 2026 standings comparison

The retained provider snapshot for LaLiga Hypermotion was retrieved at `2026-11-27T07:01:40.547612Z`. The official LALIGA page used in the comparison did not expose an exact publisher as-of timestamp. Therefore, the current-season tie-break rules are now known, but the temporal equivalence of the compared table states is not.

The three existing differences remain unresolved:

- **Albacete BP:** official 19th, 14 points; provider 20th, 13 points.
- **Real Sociedad B:** official 20th, 13 points; provider 19th, 13 points.
- **AD Ceuta FC:** official 22nd, played 14, 5 points; provider 22nd, played 15, 5 points.

The Albacete / Real Sociedad B ordering would require verified head-to-head match results in the applicable 2026/27 regular-season scope before Article 17 can be applied. The differing points and W/D/L/goal totals also require temporal/source reconciliation; a tie-break rule alone does not explain those statistical differences. AD Ceuta's played-count difference cannot be resolved by a tie-break rule.

No rows have been adjudicated, overwritten, or promoted. Official page timestamp gaps, provider per-record upstream lineage, and any separate LALIGA/RFEF amendments or decisions remain relevant limitations. This document does not establish the absence of other applicable regulations.

## Controls

- No provider calls were made for this research.
- No raw standings artifact or provider observation was changed.
- No canonical ingestion, source promotion, standings feature activation, training, prediction, or model-weight change occurred.
- Layer 6 remains **PARTIAL** pending as-of reconciliation, head-to-head evidence where required, complete treatment of deductions/postponements and independent provenance.


## Machine-readable rule extract and offline evaluator

The article-level transcription is also represented in `data/verification/layer6_rfef_circular84_rule_extract_2026-11-30.json`. A pure offline evaluator in `src/openfooty/layer6_competition_rules.py` and deterministic tests cover the two-club and multi-club Article 17 cases, explicit deduction events, Article 31 timing, and the separation of regular-season and promotion-playoff table scopes. The evaluator requires an official ordered fair-play rank; it does not infer a numeric direction from the phrase “fair-play classification”. More than two clubs still tied after the mini-table remain unresolved rather than being recursively re-ranked. This module is not integrated into canonical standings or prediction features.
