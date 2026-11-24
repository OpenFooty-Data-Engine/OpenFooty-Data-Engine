# OpenLigaDB La Liga 140-row identity reconciliation — 24 November 2026

## Result

The retained 2026 La Liga baseline contains 380 rows. The 140 rows involving AFC Ajax, AZ Alkmaar, Excelsior Rotterdam or SC Cambuur were compared with the KNVB's published 2026/27 VriendenLoterij Eredivisie concept programme.

| Classification | Rows |
|---|---:|
| Ordered pairing absent from KNVB programme | 128 |
| Ordered pairing exists, provider date outside official round window | 11 |
| Provisional date-window candidate | 1 |
| Confirmed Eredivisie rows | **0** |
| **Total** | **140** |

The classification totals reconcile to 140. An earlier comment stating 127 absent was a one-row arithmetic error; the correct count is 128 absent, 11 date mismatches and one candidate.

## Eleven ordered-pairing date mismatches

| OpenLigaDB ID | Fixture | Provider date | Official KNVB round/window |
|---:|---|---|---|
| 85344 | Excelsior Rotterdam vs AFC Ajax | 2026-08-27 | 22: 12–14 February 2027 |
| 85366 | AFC Ajax vs AZ Alkmaar | 2026-09-05 | 11: 31 October 2026 |
| 85386 | AZ Alkmaar vs SC Cambuur | 2026-09-16 | 30: 23–25 April 2027 |
| 85450 | SC Cambuur vs AFC Ajax | 2026-11-07 | 34: 23 May 2027 |
| 85445 | AZ Alkmaar vs Excelsior Rotterdam | 2026-11-08 | 17: 18–20 December 2026 |
| 85521 | SC Cambuur vs Excelsior Rotterdam | 2027-01-10 | 31: 30 April–2 May 2027 |
| 85556 | AFC Ajax vs SC Cambuur | 2027-02-07 | 16: 11–13 December 2026 |
| 85561 | Excelsior Rotterdam vs AZ Alkmaar | 2027-02-07 | 2: 15 August 2026 |
| 85568 | SC Cambuur vs AZ Alkmaar | 2027-02-14 | 9: 18 October 2026 |
| 85585 | AFC Ajax vs Excelsior Rotterdam | 2027-02-28 | 7: 19 September 2026 |
| 85696 | AZ Alkmaar vs AFC Ajax | 2027-05-23 | 32: 8–9 May 2027 |

## Provisional candidate

Event **85670**, Excelsior Rotterdam vs SC Cambuur, is dated 2 May 2027. The KNVB programme places this ordered pairing in Round 31, 30 April–2 May 2027. The date falls inside the published window, but the exact kickoff is not published. This is a candidate only, not a confirmed Eredivisie assignment.

## 128 pairings absent from the KNVB programme

The complete event-ID list is retained in `diagnostics/openligadb_laliga_140_identity_reconciliation_2026-11-24.json`. Absence from the KNVB programme is not proof of the correct competition; these rows remain unresolved rather than being reassigned.

## Separate event 85382 identity defect

OpenLigaDB labels event 85382 as Real Sociedad vs AZ Alkmaar (0–3). The official LALIGA match centre identifies Real Sociedad vs Atlético de Madrid (0–3). The prior goal-array difference was ordering only: the three goal events match by stable `goalID` and per-goal fields. The fixture identity remains wrong and must not be promoted.

## Provenance and handling

- Baseline artifact: [Actions artifact 14327160033](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/44737746114)
- ZIP SHA-256: `594111b12c840ed49a31a3a12b00321de94243a8d5f0334047431da8ce901b78`
- Extracted CSV SHA-256: `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`
- KNVB reference: [2026/27 concept programme PDF](https://www.knvb.nl/downloads/bestand/30057/conceptcompetitieprogrammavriendenloterijeredivisie202627)

All 380 `la1` observations remain quarantined and `result_verification_status=unverified`. No raw source row is changed, no competition assignment is inferred, and no score, standings, training or prediction feature is promoted by this reconciliation.

## Full-season roster comparison against the CC0 reference

The retained [OpenFootball España 2026/27 fixture file](../data/reference/openfootball_espana_2026-27_1-liga.txt) contains 380 fixtures, 20 Spanish clubs and 380 unique ordered pairings. Its declared licence is CC0 1.0 Universal; it is an independent comparison dataset, not an official LALIGA schedule.

OpenLigaDB's 380 `la1` rows contain 16 Spanish clubs plus four Dutch clubs. The four Spanish clubs present in the reference but absent from the OpenLigaDB roster are **Club Atlético de Madrid, FC Barcelona, Athletic Club and CA Osasuna**. The reference contains **140 fixtures involving at least one of these four clubs** that are absent from the OpenLigaDB dataset. The other 240 reference pairings are the complete 16-team shared-roster subset.

The companion [140 missing-fixture JSON](../diagnostics/openligadb_laliga_missing_140_reference_fixtures_2026-11-24.json) lists every missing reference fixture with source line, date and only those kickoff times explicitly printed by OpenFootball. The reference has 87 explicit kickoff times in total; 32 fall among the 140 missing-team fixtures and 55 among the 240 shared-roster fixtures. Date-only rows remain untimed.

**Structural conclusion:** OpenLigaDB's 2026/27 `la1` season is not a complete 20-team La Liga schedule. It contains a 16-team Spanish round-robin subset plus 140 fixtures involving four Dutch clubs, while omitting 140 fixtures involving four Spanish clubs. The 240 clean rows must not be described as complete league coverage.
