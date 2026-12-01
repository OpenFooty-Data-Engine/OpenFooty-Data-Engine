# Layer 6 deduction and postponed-match evidence audit — 1 December 2026

**Outcome: ROW_LEVEL_EVENT_IDENTIFICATION_COMPLETE; OFFICIAL_IMPACT_ADJUDICATION_PARTIAL.** This revision uses only retained workflow artifacts and repository evidence. No provider request or new source retrieval was made.

Machine-readable record: `data/verification/layer6_deduction_postponement_evidence_triage_2026-12-01.json`.

## Points deductions

### Historical Premier League 2023/24 — Everton and Nottingham Forest

The retained 11footy release artifact contains `points_deductions.csv`, `standings.csv` and `teams.csv`. The nested Premier League archive SHA-256 matches the release's `SHA256SUMS` entry.

| Club | Provider team ID | Event ledger | Net deduction in final row | Final earned points | Reported points |
|---|---:|---|---:|---:|---:|
| Everton | 559 | +10 (17 Nov 2023), −4 (26 Feb 2024), +2 (8 Apr 2024) | 8 | 48 | 40 |
| Nottingham Forest | 648 | +4 (18 Mar 2024) | 4 | 36 | 32 |

The signed ledger values reconcile with the `points_deducted` field in the final matchday 38 standings rows. Everton's 13 wins and 9 draws produce 48 earned points; the net deduction of 8 leaves 40. Nottingham Forest's 9 wins and 9 draws produce 36; the deduction of 4 leaves 32. These are retained dataset observations, not direct copies of the underlying Premier League disciplinary decisions. The sign interpretation is supported by the cumulative `points_deducted` field and final-table arithmetic.

Provenance:
- Workflow run [#44360660655](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/44360660655), artifact #14453619765.
- Release archive SHA-256: `1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f`, matching the retained release manifest.
- `points_deductions.csv` SHA-256: `7eff384ab975ce2bc8e0674b0eff58e867186e60ce713279a9dc64e60015fde3`.
- `standings.csv` SHA-256: `b5bc429ec8f0d923ba91c96847d19b0d8c0896e5dbcbacc8d5f2626b1dd43d37`.

### Current Serie B 2026/27 — Juve Stabia

The 27 November Lega B comparison explicitly marks Juve Stabia with a four-point deduction. Both the official table and DataSportsAPI report 12 points; the complete 20-team table matched across 180/180 compared field values. The official page did not expose a precise as-of timestamp, and the retained audit does not include the underlying disciplinary decision.

Evidence: [official comparison report](DATASPORTSAPI_SERIE_B_STANDINGS_OFFICIAL_2026-11-27.md) and [machine-readable comparison](../../data/verification/datasportsapi_serie_b_standings_official_2026-11-27.json).

### Similar-looking rule events remain distinct

- DFL §2(3)(d), for Bundesliga and 2. Bundesliga, includes 2–0 treatment for matches subsequently awarded and for matches missed by a suspended club. These are match-result treatments, not a general points-deduction schedule.
- RFEF Circular 84 Articles 11 and 18 describe exclusion after two non-appearances (except force majeure) or withdrawal: non-participant, last place and zero points. This is an exclusion consequence, not a generic discretionary deduction.
- UEFA 2026/27 Article 18 uses disciplinary points only as a final league-phase tie-break criterion (yellow 1, red 3, dismissal for two yellows 3). These are not league-table points deductions.
- The retained Serie A Section 9 extraction does not establish a general points-deduction schedule.

## Nine postponed Saudi Pro League fixtures

The retained 27 November qualification artifact contains 75 DataSportsAPI recent target score-pair rows: 66 explicitly finished with scores and nine explicitly postponed. The nine postponed rows are now identified individually. All nine belong to the Saudi Pro League, carry provider competition ID `195250`, and show the same scheduled kickoff, 20 November 2026 at 17:00 UTC.

| Provider event ID | Fixture | Provider status |
|---:|---|---|
| 970327 | Al-Ahli – Al Faisaly | postponed |
| 970338 | Al-Hilal – Diriyah | postponed |
| 970339 | Al-Fayha – Al-Fateh | postponed |
| 970348 | Al-Riyadh – Al-Hazem | postponed |
| 970349 | Al-Khaleej – Al-Ittihad | postponed |
| 970350 | Al-Nassr – Al-Qadsiah | postponed |
| 970354 | Neom SC – Al-Kholood | postponed |
| 970355 | Al-Taawoun – Abha | postponed |
| 970356 | Al-Shabab – Al-Ettifaq | postponed |

The full target-competition recent sample contains 139 rows: 66 finished, 64 not started and nine postponed. The 75-row score-pair subset is exactly the 66 finished plus nine postponed rows; the 64 not-started rows are a separate lifecycle group.

Provenance:
- Workflow run [#45939359065](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45939359065), artifact #15172465291.
- Raw file: `qualification_bundle.zip/datasports_2026-11-20_p0.raw`.
- Raw file SHA-256: `df547a0f0e8cb785edb9ba472a60d8a956bfd368dc1a4a6608fe34f92d1fa8a7`.
- Qualification report SHA-256: `b46c706e4dc3f378196a940d2928b6ce8d02b32a0d3711ad721fe3ba2d5ae9db`.

These are provider lifecycle observations. The retained artifact does not establish the official rescheduled dates or subsequent results. No standings impact is inferred until those are independently established and reconstructed against the historical snapshot cutoff.

## One separate rescheduling example: Rayo Vallecano–Athletic Club

The retained OpenLigaDB audit records the official LALIGA fixture in its original 10 October slot and the current English LALIGA page showing it rescheduled to 9 December. An OpenLigaDB observation on 9 December paired Rayo Vallecano with AFC Ajax, so it was excluded as contaminated. This is a fixture identity/date example, not evidence of standings-point impact.

## Disposition

| Question | Finding | Status |
|---|---|---|
| Historical 2023/24 deductions | Everton net 8; Nottingham Forest 4; signed ledger and final arithmetic reconcile | Dataset-level reconciliation complete; primary decisions not retrieved |
| Current 2026/27 deduction | Juve Stabia −4; official and provider tables both show 12 | Explicit event preserved |
| Postponed target observations | All nine IDs recovered; all Saudi Pro League at 20 Nov 17:00 UTC | Row mapping complete; official reschedule/result verification pending |
| Rayo–Athletic reschedule | Official reschedule recorded; wrong OpenLigaDB pairing quarantined | Fixture/date example only |
| Official timing rules | UEFA and RFEF scoped rules retained | Competition-specific, not generalized |

## Technical as-of deduction application gate

The offline rule evaluator now has a separate, versioned points-deduction event contract and an as-of reconstruction result contract:

- contracts/points-deduction-event.v2.schema.json requires an official primary decision, exact competition/season/team scope, negative integer points delta, effective and official publication timestamps, source authority/publisher/URL, decision reference, retrieved payload SHA-256 and retained artifact, evidence references, reviewer and approved review status.
- apply_explicit_points_deduction_events now requires an explicit as_of_utc and a separate knowledge_cutoff_utc. It applies only events effective and officially published by the standings cutoff, and only when the evidence was retrieved and reviewed by the knowledge cutoff.
- A later knowledge cutoff may support a retrospective official-table reconstruction, but the result is explicitly not eligible as a historical model feature. Events published or effective after the as-of cutoff are excluded rather than backfilled.
- Event-register completeness is explicit (OFFICIAL_REGISTER_COMPLETE, PARTIAL or UNKNOWN). OFFICIAL_REGISTER_COMPLETE additionally requires a separately retained official coverage record with exact competition/season, the same as-of timestamp, publisher, HTTPS URL, retrieval time, payload hash, artifact reference, evidence references and approved reviewer. An empty event list is not treated as proof of no deduction without that record and no event-evidence gaps.
- Third-party dataset ledgers, incomplete provenance, secondary-source claims, future evidence and duplicate event IDs cannot be silently applied.

This is a technical safeguard only. It does not promote the 11footy Everton/Nottingham Forest observations into official disciplinary decisions, does not authorize the Juve Stabia deduction for a historical model feature without a precise as-of decision record, and does not resolve the nine Saudi postponements. The current Layer 6 adjudication remains partial.

## Safeguards

- No provider/API requests or new public-source retrieval.
- No raw observation, standings row, canonical entity, fixture or prediction record modified.
- No source promotion, feature activation, training, prediction, imputation or model-weight change.
- Layer 6 remains **PARTIAL** because primary disciplinary decisions, official reschedule/result evidence, per-record provider lineage and official as-of timestamps remain incomplete.
