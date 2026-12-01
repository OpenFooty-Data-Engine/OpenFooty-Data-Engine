# Layer 6 deduction and postponed-match evidence triage — 1 December 2026

**Outcome: PARTIAL_EVIDENCE_TRIAGE_COMPLETE.** This offline pass classifies the deduction and postponement evidence already retained in the repository. It does not claim that every event is fully adjudicated. The 13 retained DataSportsAPI standings snapshots (282 rows) were reviewed through their existing manifests and official-rule register; no provider request or new source retrieval was made.

Machine-readable record: `data/verification/layer6_deduction_postponement_evidence_triage_2026-12-01.json`.

## Points deductions and similar-looking events

### Named official deduction: Juve Stabia, Serie B 2026/27

The 27 November Lega B comparison explicitly marks Juve Stabia with a four-point deduction. The official table and DataSportsAPI both report 12 points. The complete 20-team table matched across 180/180 compared field values. This is a documented points-deduction event and not a provider arithmetic conflict.

The official page did not expose a precise as-of timestamp, and the retained audit does not include the underlying disciplinary decision. The event note is therefore preserved as published rather than expanded with an inferred effective date.

Evidence: [official comparison report](DATASPORTSAPI_SERIE_B_STANDINGS_OFFICIAL_2026-11-27.md) and [machine-readable comparison](../../data/verification/datasportsapi_serie_b_standings_official_2026-11-27.json).

### Second legacy four-point reference: not identifiable

The 29 November Layer 6 report says that **two** four-point arithmetic differences have provider deduction notes. The retained summary does not name both clubs, competitions, seasons or row-level references. Juve Stabia is independently named in the Serie B official comparison, but there is no retained linkage proving that it is one of the two earlier arithmetic cases.

Accordingly, the audit records one named official deduction and one unidentified legacy reference. It does not invent a second club or merge the two statements. The row-level source trail is required to close this blocker.

### Do not conflate these rule types

- DFL §2(3)(d), for Bundesliga and 2. Bundesliga, includes 2–0 treatment for matches subsequently awarded and for matches missed by a suspended club. These are match-result treatments, not a general points-deduction schedule.
- RFEF Circular 84 Articles 11 and 18 describe exclusion after two non-appearances (except force majeure) or withdrawal: non-participant, last place and zero points. This is an exclusion consequence, not a generic discretionary deduction.
- UEFA 2026/27 Article 18 uses disciplinary points only as a final league-phase tie-break criterion (yellow 1, red 3, dismissal for two yellows 3). These are not league-table points deductions.
- The retained Serie A Section 9 extraction does not establish a general points-deduction schedule.

## Postponed and suspended matches

### Nine postponed observations in the retained recent sample

The 27 November qualification summary reports 75 DataSportsAPI recent target rows: 66 explicitly finished with scores and nine explicitly postponed. That count is useful lifecycle evidence, but the summary excerpt does not identify the nine fixture IDs or their competition/team mapping. They are not part of the 13-table, 282-row standings manifest.

No standings impact is inferred from the count alone. Each fixture must be matched to its official rescheduled/completed event and then included or excluded according to the exact standings snapshot cutoff.

### One explicit rescheduling example: Rayo Vallecano–Athletic Club

The retained OpenLigaDB audit records the official LALIGA fixture in its original 10 October slot and the current English LALIGA page showing it rescheduled to 9 December. An OpenLigaDB observation on 9 December paired Rayo Vallecano with AFC Ajax, so it was excluded as contaminated. This is an identity/date example, not evidence of a points or standings impact.

### Competition-specific timing already verified

- **UEFA Europa League and Conference League:** Articles 27 and 28 cover rescheduling and completion of suspended matches. A match that cannot start or finish on matchday is normally completed the next day; otherwise UEFA fixes a new date. Article 28 also governs restart position, eligible players and retained sanctions.
- **Primera and Segunda División:** RFEF Circular 84 Article 31 provides for the away team to remain near the locality so play can resume within 24 hours if the cause ends; otherwise LALIGA sets a new date after hearing the affected clubs and RFEF.
- **Bundesliga and 2. Bundesliga:** the retained DFL §2(3) evidence is a tie-break/result-treatment source, not a postponement rule. Scheduling semantics remain separately unverified in this audit.
- **Other competitions:** do not transfer UEFA, DFL or RFEF rules to the Championship, Ligue 1, Scottish Premiership, Saudi Pro League, Serie A or Serie B without competition- and season-scoped official evidence.

## Disposition

| Question | Finding | Status |
|---|---|---|
| Named official deduction | Juve Stabia, −4; official and provider both show 12 points | Explicit event preserved |
| Second legacy four-point reference | No club/competition/row ID in retained summary | Unresolved |
| Recent postponed sample | Nine DataSportsAPI rows; fixture identities not present in summary | Count known, row mapping pending |
| Rayo–Athletic reschedule | Official reschedule recorded; wrong OpenLigaDB pairing quarantined | Fixture/date example only |
| Official timing rules | UEFA and RFEF scoped rules retained | Competition-specific, not generalized |

The next offline task is to locate the exact source artifact/row references for the second four-point case and the nine postponed observations, then reconstruct only their affected standings at the historical cutoff. If those row-level artifacts are not retained, the limitation must remain explicit rather than being filled by a fresh provider collection.

## Safeguards

- No provider/API requests or new public-source retrieval.
- No raw observation, standings row, canonical entity, fixture or prediction record modified.
- No source promotion, feature activation, training, prediction, imputation or model-weight change.
- Layer 6 remains **PARTIAL**.
