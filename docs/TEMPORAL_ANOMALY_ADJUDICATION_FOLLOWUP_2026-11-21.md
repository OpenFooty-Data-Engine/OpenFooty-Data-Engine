# Temporal anomaly adjudication follow-up — 2026-11-21

**Scope:** Four unresolved cases among the 13 records marked `finished` despite a kickoff later than the qualification snapshot. This is a public-source research supplement to the interim report, not a provider-data correction or model-use approval.

## Summary

| Case | New evidence | Adjudication |
|---|---|---|
| GPS Proitos Neas Tirynthas–A.E.S. Methana | No authoritative fixture notice for the provider's date/time was located. Public competition aggregators do not show a matching upcoming fixture in their available schedules. | **Unresolved.** Exact provider date/time remains unsupported; absence from aggregator schedules is not proof of cancellation or nonexistence. |
| Mineros de Zacatecas Femenil–Agaveros F.C. Femenil | A local Zacatecas newspaper report says Mineras would host Agaveros on 21 Nov. Sofascore lists 21 Nov at 22:00 UTC; Stadiro lists the fixture at 16:00 local time. CheckLive displays 1–0 FT for that same 22:00 UTC kickoff, which was still in the future at the qualification snapshot (19:15:07 UTC). | **Future-fixture evidence with a premature/conflicting final listing.** This supports the interpretation that the provider's pre-kickoff `finished` status is suspect. However, no official federation or club match report/result has been located; do not assert the eventual result or classify the aggregator final as authoritative. |
| AO Niki Sitias–AOS Koutsoura | Sofascore's Niki Sitias team schedule lists Niki–AO Agiou Nikolaou B on 21 Nov and Niki–AOS Koutsoura on 6 Dec. FootballDataHub instead lists Niki–Koutsoura on 21 Nov as a 3–0 result. | **Unresolved; suspected fixture-identity conflict.** The schedules disagree on the opponent/date. Neither located record is an official EPS Lasithi match sheet. Retain the mismatch hypothesis without promoting it to confirmed federation-level mismatch. |
| Dymbëdhëta–Antigonean | FSHF's official site confirms a Sunday League Group B competition page. FSHF's third-week report records Dymbëdhëta's 4–1 win over Sons 9x9 and Antigonean's 1–1 draw with Barrikada. The accessible Group B page did not expose a dated fixture list for the provider's exact pairing. | **Unresolved.** Competition membership is supported, but the exact Dymbëdhëta–Antigonean pairing/date is not. The week-three results are not evidence that the provider's later pairing was or was not scheduled. |

## Evidence references

### GPS Proitos Neas Tirynthas–A.E.S. Methana
- Argolida competition aggregator: https://footballdatahub.net/competition/a1-eps-argolidas/
- Available schedule/result listing: https://top-kladionice.rs/match-center/tournament/a1-eps-argolidas
- No official EPS Argolida schedule, club announcement, or dated match record confirming the provider's precise kickoff was located in this review.

### Mineros de Zacatecas Femenil–Agaveros F.C. Femenil
- Local Zacatecas newspaper report (9 Nov) says Mineras would host Agaveros on 21 Nov at Campo Empastado Minera Fresnillo: https://embed-rech-01.dialog.cm/ntrmedios/docs/09112026
- Sofascore fixture page lists 21 Nov 2026, 22:00 UTC: https://www.sofascore.com/es/football/match/agaverosc-femenil-mineros-de-zacatecas-femenil/HXwksMXwk
- Stadiro schedule lists the fixture on 21 Nov at 16:00 local time: https://stadiro.com/leagues/mexico/liga-tdp-femenil/
- CheckLive shows 1–0 FT for 21 Nov 22:00: https://checklive.com/event-mineros-de-zacatecas-femenil-agaveros-fc-femenil
- The local newspaper and score aggregators are not a substitute for a federation/club match report. The premature FT display is a conflicting aggregator observation, not a verified result.

### AO Niki Sitias–AOS Koutsoura
- Sofascore team schedule: https://www.sofascore.com/football/team/niki-siteias/307497
- FootballDataHub competition results: https://footballdatahub.net/competition/a-eps-lasithiou/
- Sofascore's schedule gives AO Agiou Nikolaou B as Niki's 21 Nov opponent and AOS Koutsoura as the 6 Dec opponent; FootballDataHub lists Niki–Koutsoura on 21 Nov. The official EPS Lasithi fixture sheet was not accessible during this review.

### Dymbëdhëta–Antigonean
- FSHF official Sunday League Group B competition page: https://fshf.org/competition/sunday-league-fshf-gr-b/
- FSHF third-week report and results: https://sot.com.al/english/sunday-league-9x9-mbyllet-me-rezultate-surprize-java-e-trete-i5194624
- FSHF's accessible competition page confirms the official Group B competition but did not expose the dated schedule needed to verify this exact pairing.

## Controls and limitations

- No provider API requests were made.
- No raw provider record, kickoff, status, score, canonical fixture, or prediction eligibility was changed.
- All four cases remain outside prediction eligibility pending authoritative adjudication.
- Do not count these aggregator/publication observations as independent confirmations without technical source-family lineage.
- Do not calculate an accuracy rate from this anomaly subset.
- The remaining source-family independence classifications stay `unknown`.

## Next actions

1. Seek official EPS Argolida and EPS Lasithi match sheets or club announcements for the two Greek cases.
2. Seek a Mineras/Agaveros club or Liga TDP match report after the scheduled kickoff; reconcile any final score only against authoritative evidence.
3. Retrieve the dated FSHF Group B fixture list or direct federation match record for Dymbëdhëta–Antigonean.
4. Preserve all four anomalies as unresolved/flagged until the evidence requirements are met.
