# Competition qualification audit update — 18 November 2026

Research-only record. This document does not promote any provider or competition.

## World Cup — FIFA comparison status (artifact recheck)

Source artifact: OpenLigaDB qualification run 44320054682, artifact 14434122731, ZIP SHA-256 `d82369ce81d9d781d5875a64bb9be753505424bf58666492ae54d1d7bd28c895`.

The downloaded ZIP contains:
- `openligadb_2026.json`
- `openligadb_worldcup_2026_ledger.json`

The ledger integrity check confirms 104 rows, 104 unique provider match IDs, and no duplicate provider match IDs. However, the official-reconciliation fields in the actual artifact are not populated:
- FIFA regulation scores: 0/104 populated.
- FIFA after-extra-time scores: 0/104 populated.
- FIFA penalty outcomes: 0/104 populated.
- FIFA evidence URLs: 0/104 populated.
- `comparison_status=awaiting_official_reconciliation`: 104/104.
- `result_verification_status=unverified`: 104/104.
- Provider result kind `Unknown`: 104/104.
- No explicit `After90Minutes` row: 95/104.

**Correction to the earlier narrative:** the earlier statement that 104/104 pairings and scores had been independently matched to FIFA is not reproducible from the cited artifact. It must not be counted as completed. A new, bounded nine-match comparison against FIFA's official results page has since been completed for the nine provider rows that explicitly contain `After90Minutes`, `AfterExtraTime` and (where applicable) `AfterPenalties` values. The nine row-level comparisons are retained separately in `diagnostics/FIFA_WORLDCUP_2026_OFFICIAL_RESULT_COMPARISON_SLICE_9_2026-11-18.json`; the original 104-row raw ledger remains unchanged. This verifies a small subset only; the remaining 95 fixtures have no explicit provider `After90Minutes` result.

FIFA's official schedule states that kick-off times are listed in Eastern Time (ET): https://www.fifa.com/en/articles/match-schedule-fixtures-results-teams-stadiums. The artifact contains provider UTC kickoffs, but no row-level timezone conversion or official kickoff comparison has been recorded. Kickoff reconciliation remains 0/104.

Provider semantics remain unresolved for the 104 `Unknown` result rows. OpenLigaDB's explanation means the result slot's meaning has not been recorded; it cannot be treated as a regulation-time score. Keep all 104 observations held, and all 95 rows without an explicit `After90Minutes` value excluded from regulation-time score evaluation.

### Full FIFA 104-fixture/result comparison — completed

The original 104-row OpenLigaDB World Cup ledger has now been cross-referenced against FIFA's official tournament results page. All 104 provider fixtures match an official FIFA fixture; no unmatched or missing fixture rows remain.

The provider's result type is `Unknown` for the score field under comparison. The audit therefore records a **numeric final-outcome comparison**, not a claim that every value is a regulation-time score:

| Comparison | Result |
|---|---:|
| Official FIFA fixture pairings matched | 104/104 |
| Provider Unknown numeric value matches FIFA cumulative final outcome | 104 |
| Numeric discrepancies after normalization | 0 |
| Total numeric agreements | 104/104 |
| Explicit AfterExtraTime values matching FIFA final outcome | 9/9 |
| Penalty tallies agreeing after normalization | 4/4 |

The initial three apparent penalty discrepancies are now resolved as a score-representation difference, not incorrect provider tallies. OpenLigaDB's `AfterPenalties` value is cumulative (score after extra time plus successful penalties), whereas FIFA reports the penalty tally separately. The normalized penalty tallies agree in all four shootouts.

The normalized 104-row comparison is retained in `diagnostics/FIFA_WORLD_CUP_2026_104_RESULT_RECONCILIATION.csv`, with the summary and interpretation limits in `diagnostics/FIFA_WORLD_CUP_2026_104_RESULT_RECONCILIATION_SUMMARY.json`. The four source-native penalty payloads and score arithmetic are retained in `diagnostics/OPENLIGADB_FIFA_PENALTY_NORMALIZATION_2026-11-18.json`. Regression coverage is in `tests/test_fifa_104_result_reconciliation.py`.

Official source: https://www.fifa.com/en/articles/match-schedule-fixtures-results-teams-stadiums

**Interpretation limit:** the 95 rows without explicit `After90Minutes` values remain unverified for regulation-time score semantics. FIFA's published results page gives final outcomes and PSO tallies, not every 90-minute score state. The `Unknown` provider field must not be relabelled as regulation time. No values are overwritten, promoted, or used for training/prediction. The World Cup remains held pending clarification of result-type metadata and regulation-time semantics.

### OpenLigaDB result-type semantics — official clarification

OpenLigaDB's own announcement #136 (10 August 2026) explains that clients must use `resultTypeKind`, not infer meaning from `resultTypeID`. The announcement defines `Unknown` as a result slot whose meaning is not yet recorded and warns that `resultTypeID == 2` must not be assumed to mean the score after 90 minutes. The API exposes `/getresulttypes` and league-specific `/getresultinfos/{leagueId}`.

Official provider references:
- Announcement #136: https://github.com/OpenLigaDB/OpenLigaDB-Samples/discussions/136
- API Swagger: https://api.openligadb.de/index.html

This confirms the interpretation limit used in the FIFA audit: an `Unknown` value may be compared numerically with a final outcome, but must not be labelled a regulation-time score. The live source-native audit also shows a World Cup-specific mismatch between the numeric resultTypeID mapping and match-level resultTypeKind; the latter is the provider's documented semantic field.

### Penalty-score normalization — three apparent discrepancies resolved

The live read-only probe retrieved the global result-type catalogue, the `wm26` league's result metadata and all four original penalty-match detail payloads (workflow #44335756536, artifact #14440802885; SHA-256 `daed117c7106cb1da0bc55a3ec35838b57e55839baabf40a351446fc206fb0c3`). All four details were retrieved with zero errors.

OpenLigaDB's `AfterPenalties` result is a **cumulative score**, not the penalty-shootout tally alone. It equals the score after extra time plus the successful penalties:

| Fixture | After extra time | FIFA penalty tally | OpenLigaDB AfterPenalties | Normalized result |
|---|---:|---:|---:|---|
| Germany–Paraguay | 1–1 | 3–4 | 4–5 | Agrees |
| Netherlands–Morocco | 1–1 | 2–3 | 3–4 | Agrees |
| Australia–Egypt | 1–1 | 2–4 | 3–5 | Agrees |
| Switzerland–Colombia | 0–0 | 4–3 | 4–3 | Agrees |

All four normalize exactly. The goal-event payloads show the cumulative score progression through successful penalty kicks. The earlier three mismatches came from comparing a cumulative provider score directly with FIFA's penalty-only tally. They are **not confirmed provider score errors**.

The `Unknown` final-result row duplicates the `AfterPenalties` cumulative value in these four details. It remains untyped and must not be treated as a regulation-time score.

A separate metadata inconsistency remains: the `wm26` league result-info response maps resultTypeID 2 to After90Minutes and ID 3 to Unknown, while the match-level rows carry ID 3 with kind After90Minutes and ID 2 with kind Unknown. OpenLigaDB's announcement #136 says to trust `resultTypeKind`, not infer semantics from the numeric ID. Preserve this inconsistency for provider clarification.

### First retained FIFA comparison slice — nine knockout matches

The nine provider rows with an explicit `After90Minutes` result were compared with the official FIFA World Cup 2026 schedule/results page. FIFA's page reports the post-extra-time score for matches marked AET and the score before the penalty shootout for matches marked PSO. It does not expose the regulation-time score for these matches in the page summary, so no 90-minute score agreement is claimed.

| Provider match ID | Fixture | Provider After90 | Provider AfterExtraTime | Provider AfterPenalties | FIFA official result | Finding |
|---:|---|---:|---:|---:|---|---|
| 82101 | Germany–Paraguay | 1–1 | 1–1 | 4–5 | 1–1 (PSO 3–4) | 4–5 = 1–1 + 3–4; agrees |
| 82102 | Netherlands–Morocco | 1–1 | 1–1 | 3–4 | 1–1 (PSO 2–3) | 3–4 = 1–1 + 2–3; agrees |
| 82107 | Belgium–Senegal | 2–2 | 3–2 | — | 3–2 (AET) | Extra-time score agrees |
| 82112 | Australia–Egypt | 1–1 | 1–1 | 3–5 | 1–1 (PSO 2–4) | 3–5 = 1–1 + 2–4; agrees |
| 82113 | Argentina–Cabo Verde | 1–1 | 3–2 | — | 3–2 (AET) | Extra-time score agrees |
| 82134 | Switzerland–Colombia | 0–0 | 0–0 | 4–3 | 0–0 (PSO 4–3) | 4–3 = 0–0 + 4–3; agrees |
| 83126 | Norway–England | 1–1 | 1–2 | — | 1–2 (AET) | Extra-time score agrees |
| 84295 | Argentina–Switzerland | 1–1 | 3–1 | — | 3–1 (AET) | Extra-time score agrees |
| 85183 | Spain–Argentina | 0–0 | 1–0 | — | 1–0 (AET) | Extra-time score agrees |

Results from this initial slice:
- Post-extra-time score: 9/9 agreements.
- The first penalty-only comparison appeared to show 1/4 agreements; source-native detail retrieval later established that the provider's `AfterPenalties` value is cumulative, and the normalized penalty tallies agree 4/4.
- Regulation-time score: 0/9 independently verified by the FIFA summary page; provider values are retained but not independently confirmed.
- The full tournament fixture-pairing reconciliation is now complete at 104/104.

The apparent Germany–Paraguay, Netherlands–Morocco and Australia–Egypt penalty discrepancies were representation differences: the provider stores the post-shootout cumulative score (e.g. 1–1 plus 3–4 = 4–5), not the penalty tally alone.

Official FIFA references:
- Full 104-match schedule and results (FIFA states all kick-off times are ET): https://www.fifa.com/en/articles/match-schedule-fixtures-results-teams-stadiums
- FIFA knockout-stage results: https://www.fifa.com/en/tournaments/mens/worldcup/2026/articles/knockout-stage-match-schedule-bracket

This comparison is a first retained evidence slice only. The nine match rows, their provider IDs and score-type separation are explicit in the separate JSON evidence file; no inference has been made from `Unknown` values.

## 2. Bundesliga — additional independent checks

Provider-native OpenLigaDB artifact: run 44318059264, artifact 14433022672, observed 2026-11-18T13:51:59Z.

The artifact records 306 fixture rows, 18 team identities, 99 finished rows and 207 upcoming rows. The provider roster contains the 18 expected clubs after documented name normalization for Dynamo Dresden and Energie Cottbus. All 306 provider kickoff fields are parseable UTC timestamps. These structural checks do not by themselves establish exact fixture correctness.

### Cumulative official fixture/result baseline

The earlier DFL reconciliation established 18/306 ordered home/away pairings across Matchdays 1–2 and 9/99 completed scores for Matchday 1. The subsequent checks add nine ordered pairings and nine official results for Matchday 11, plus nine ordered pairings and exact kickoff instants for Matchday 12. That arithmetic gives 36—not 27—verified pairings across Matchdays 1, 2, 11 and 12. The prior 27/306 cumulative figure was an arithmetic/documentation error and is corrected here.

A further read-only comparison against the official DFL fixture-list PDF adds Matchdays 13–18. The provider artifact contains exactly nine rows in each corresponding date window; all 54 ordered home/away pairings match the DFL list after only the documented name normalizations for Dynamo Dresden, Energie Cottbus and VfL Bochum. These are pairing checks only: the 2 July DFL PDF is explicitly provisional and its broad weekend windows do not establish exact kickoffs. The DFB Datencenter provides exact scheduling for MD13, and the 5 November DFL announcement confirms exact dates and kick-off times for 2. Bundesliga MD14–18; the detailed row-level UTC comparison remains open.

Cumulative independently checked counts:
- Ordered fixture pairings: 306/306 (all 34 matchdays; the MD19–34 tranche closes the remaining 144).
- Completed regulation-time results: 99/99 (Matchdays 1–11).
- Exact UTC kickoff instants: 162/306 (Matchdays 1–18: 99 MD1–11, 9 MD12, 54 MD13–18).
- All 306 ordered fixture pairings are now checked against the DFL fixture-list baseline. Exact kickoff verification is 162/306, with 144 pending. Completed-result verification is 99/99 for the 99 matches played so far. The 99 exact kickoffs for Matchdays 1–11 were verified against the DFB Datencenter, not inferred from the provisional DFL date windows.

Official references:
- DFL club register: https://www.bundesliga.com/en/2bundesliga/clubs
- Official 2026/27 fixture-list PDF (status 2 July 2026; explicitly subject to change): https://media.dfl.de/sites/3/2026/07/EN_uvW2SdCp_Bundesliga-2_Fixture-List_2026_27.pdf
- Official Matchday 11 results: https://www.bundesliga.com/en/2bundesliga/news/second-division-matchday-11-highlights-hertha-wolfsburg-heidenheim-hannover-bochum-39854
- Official Matchday 12 schedule: https://www.bundesliga.com/en/2bundesliga/news/second-division-matchday-12-highlights-cottbus-hertha-wolfsburg-kiel-40013
- DFL scheduling update published 5 November 2026, confirming exact dates/times for 2. Bundesliga MD14–18: https://www.bundesliga.com/en/bundesliga/news/confirmed-kick-off-times-dates-2026-27-fixtures-23955/

### Newly rechecked Matchday 11 results

All nine provider `After90Minutes` scores for Matchday 11 (6–8 November) agree with the official Bundesliga Matchday 11 results:

| Match | OpenLigaDB | Official DFL |
|---|---:|---:|
| Dynamo Dresden–Greuther Fürth | 3–0 | 3–0 |
| Eintracht Braunschweig–Energie Cottbus | 0–0 | 0–0 |
| Nürnberg–Darmstadt | 2–0 | 2–0 |
| Holstein Kiel–Arminia Bielefeld | 1–2 | 1–2 |
| Osnabrück–Kaiserslautern | 0–1 | 0–1 |
| Hertha–Wolfsburg | 2–1 | 2–1 |
| Heidenheim–Hannover | 2–2 | 2–2 |
| Bochum–Karlsruhe | 3–2 | 3–2 |
| Magdeburg–St. Pauli | 4–1 | 4–1 |

Result check: 9/9 exact agreements for this matchday. This is a sample, not completion of the 99-result audit.

### Newly rechecked Matchday 12 fixtures and kickoffs

All nine ordered home/away pairings and exact kickoff instants in the provider artifact match the official DFL Matchday 12 schedule (20–22 November). DFL's announcement gives local CET times; the provider UTC values are one hour earlier, as expected for CET:

| Fixture | Provider kickoff UTC | Official DFL local time |
|---|---:|---:|
| Arminia Bielefeld–Magdeburg | 20 Nov 17:30 | 18:30 CET |
| Darmstadt–Heidenheim | 20 Nov 17:30 | 18:30 CET |
| Nürnberg–Eintracht Braunschweig | 21 Nov 12:00 | 13:00 CET |
| Hannover–Greuther Fürth | 21 Nov 12:00 | 13:00 CET |
| Wolfsburg–Holstein Kiel | 21 Nov 12:00 | 13:00 CET |
| St. Pauli–Bochum | 21 Nov 19:30 | 20:30 CET |
| Energie Cottbus–Hertha | 22 Nov 12:30 | 13:30 CET |
| Karlsruhe–Osnabrück | 22 Nov 12:30 | 13:30 CET |
| Kaiserslautern–Dynamo Dresden | 22 Nov 12:30 | 13:30 CET |

Fixture/kickoff check: 9/9 exact agreements for this matchday. The DFL PDF's provisional weekend windows are not used as exact kickoff evidence.

### Exact kickoff reconciliation — Matchday 12

All nine Matchday 12 kickoff instants were compared with the DFB Datencenter's exact local schedule and converted from Europe/Berlin to UTC. All nine match the provider timestamps.

The row-level evidence is retained in `diagnostics/OPENLIGADB_2BL_MATCHDAY_12_KICKOFF_AUDIT_2026-11-18.json`, with regression coverage in `tests/test_bl2_matchday_12_kickoff_audit.py`.

### Exact kickoff reconciliation — Matchdays 13–18

A further 54 exact kickoff instants were checked against the DFB Datencenter schedule and the DFL's 5 November scheduling announcement. The local Europe/Berlin dates and times were converted to UTC and compared with provider `matchDateTimeUTC`.

**54/54 match exactly**, with no discrepancies or missing rows (9/9 for each Matchday 13–18).

The row-level evidence is retained in `diagnostics/OPENLIGADB_2BL_MATCHDAY_13_18_KICKOFF_AUDIT_2026-11-18.json`, with regression coverage in `tests/test_bl2_matchday_13_18_kickoff_audit.py`.

### Exact kickoff reconciliation — Matchdays 1–11

The DFB Datencenter's official 2026/27 season schedule was compared against the provider's UTC kickoff timestamps for all 99 completed fixtures across Matchdays 1–11. Every local German kickoff was converted using the `Europe/Berlin` timezone database, including the daylight-saving transition on 25 October 2026.

**99/99 exact kickoff instants agree.** No timestamp discrepancies or missing fixtures were found.

The row-level evidence is retained in `diagnostics/OPENLIGADB_2BL_MATCHDAY_1_11_KICKOFF_AUDIT_2026-11-18.json`, with regression coverage in `tests/test_bl2_matchday_1_11_kickoff_audit.py`.

Official source: https://datencenter.dfb.de/competitions/3/seasons/current

Combined with the 9/9 Matchday 12 verification and 54/54 Matchdays 13–18 checks, exact kickoff coverage is now **162/306**. Remaining: 144/306 (Matchdays 19–34), whose exact dates and times await later official scheduling announcements.

### Full 99-match standings aggregate cross-check — Matchday 11

All 99 provider fixtures marked finished were recalculated into club-level played, wins, draws, losses, goals for, goals against and points using only explicit `After90Minutes` result rows. Those derived aggregates were compared with the official DFL/Bundesliga standings after Matchday 11.

**All 18 clubs match exactly across all seven aggregate fields (18/18).** No club-level played-count, W/D/L, goals-for, goals-against or points discrepancy was found.

The row-level comparison is retained in `diagnostics/OPENLIGADB_2BL_MATCHDAY_11_STANDINGS_RECONCILIATION_2026-11-18.json`, with regression coverage in `tests/test_bl2_standings_reconciliation.py`.

Official standings: https://www.bundesliga.com/en/2bundesliga/table/2026-2027

This aggregate cross-check is corroborating evidence, not a substitute for individual match-result comparison: offsetting errors across fixtures could still preserve a club's totals. Individual score verification remains **99/99**.

### Final completed-result round — Matchday 2

The nine Matchday 2 provider `After90Minutes` scores were compared with the DFB Datencenter's official 2. Bundesliga season-plan results. All nine agree (9/9); no unmatched fixtures, missing scores or discrepancies were found.

The row-level evidence is retained in `diagnostics/OPENLIGADB_2BL_MATCHDAY_2_RESULT_AUDIT_2026-11-18.json`, with regression coverage in `tests/test_bl2_matchday_2_result_audit.py`.

Official source: https://datencenter.dfb.de/competitions/3/seasons/current

**Completed-result verification is now 99/99 for all 11 completed matchdays.** This closes the season-to-date individual score-comparison gate, not the full-season result gate: 207 fixtures remain unplayed in the 306-match season.

### Newly reconciled official results — Matchdays 7–10

A further 36 provider `After90Minutes` scores were compared against the official DFB Datencenter/Bundesliga results. All 36 agree (9/9 for each of Matchdays 7, 8, 9 and 10). No unmatched fixtures, missing provider scores or score discrepancies were found.

The row-level evidence is retained in `diagnostics/OPENLIGADB_2BL_MATCHDAY_7_10_RESULT_AUDIT_2026-11-18.json`, with regression coverage in `tests/test_bl2_matchday_7_10_result_audit.py`.

Official references:
- Matchday 7: https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/7
- Matchday 8: https://datencenter.dfb.de/de/competitions/2-bundesliga/seasons/2026-2027/matchday/8
- Matchday 9: https://www.bundesliga.com/en/2bundesliga/news/second-division-matchday-9-highlights-nuremberg-kaiserslautern-bochum-wolfsburg-hertha-39657
- Matchday 10: https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/10

At the end of the Matchdays 7–10 tranche, individual result coverage stood at 90/99 with Matchday 2 outstanding. The subsequent Matchday 2 pass closes the season-to-date result audit: **99/99**.

### Newly reconciled official results — Matchdays 3–6

A row-level comparison of OpenLigaDB's explicit `After90Minutes` results against the official Bundesliga 2 matchday result records adds 36 completed matches. All 36 provider scores agree with the official DFL/Bundesliga results (9/9 for each of Matchdays 3, 4, 5 and 6). No score discrepancies, missing provider scores or unmatched ordered fixtures were found.

The retained machine-readable evidence is `diagnostics/OPENLIGADB_2BL_MATCHDAY_3_6_RESULT_AUDIT_2026-11-18.json`, with a regression test in `tests/test_bl2_matchday_3_6_result_audit.py`.

Official references:
- Matchday 3: https://www.bundesliga.com/en/2bundesliga/news/second-division-matchday-3-highlights-nuremberg-hertha-berlin-pauli-kaiserslautern-38767
- Matchday 4: https://www.bundesliga.com/en/2bundesliga/matchday/2026-2027/4
- Matchday 5: https://www.bundesliga.com/en/2bundesliga/news/second-division-matchday-5-highlights-hertha-berlin-nuremberg-st-pauli-wolfsburg-39087
- Matchday 6: https://www.bundesliga.com/en/2bundesliga/news/second-division-matchday-6-highlights-hertha-berlin-nuremberg-st-pauli-wolfsburg-39239

Historical checkpoint after the Matchdays 3–6 tranche: 54/99 individual results verified; the later MD7–10 and MD2 tranches close the season-to-date total at 99/99.

### Final fixture-pairing tranche — Matchdays 19–34

The remaining 144 scheduled pairings were compared row by row with the official DFL fixture-list PDF, pages 8–15. All 144 ordered home/away pairings match the OpenLigaDB season artifact (9/9 for every matchday 19–34). No missing fixtures, home/away reversals or duplicate provider IDs were found in this tranche.

The row-level evidence is retained in `diagnostics/OPENLIGADB_2BL_MATCHDAY_19_34_PAIRING_AUDIT_2026-11-18.json`, with regression coverage in `tests/test_bl2_matchday_19_34_pairing_audit.py`.

**Full-season ordered fixture-pairing verification is now 306/306.** This verifies the 306 ordered team pairings against the DFL's 2 July 2026 fixture-list baseline. That PDF explicitly says it is subject to change; the pairing gate is closed against that baseline, but later rescheduling must still be checked against subsequent DFL notices. This does not certify exact kickoff timestamps.

### Newly reconciled official fixture pairings — Matchdays 3–10

The provider's 306-row 2. Bundesliga fixture artifact (run 44318059264, artifact 14433022672; ZIP SHA-256 `3d83d7f9f73f5a30fc6739caa2fd7f82a4f68cc5dd611552cbc524a1aa015cf2`) was compared against the ordered home/away pairings on pages 3–5 of the official DFL 2026/27 fixture-list PDF (status 2 July 2026, subject to change).

All 72 matchday 3–10 pairings matched (9/9 on each matchday). Team-name normalization was limited to the provider's documented labels for Dynamo Dresden, Energie Cottbus and VfL Bochum. No home/away reversals, missing pairings or duplicate official pairings were found in this slice.

| Matchday | Provider match IDs | Pairings |
|---|---|---:|
| 3 | 83539, 83540, 83541, 83542, 83543, 83544, 83545, 83546, 83547 | 9/9 |
| 4 | 83548, 83550, 83554, 83556, 83557, 83558, 83559, 83560, 83561 | 9/9 |
| 5 | 83565, 83567, 83569, 83570, 83573, 83582, 83587, 83588, 83589 | 9/9 |
| 6 | 83591, 83593, 83595, 83597, 83598, 83600, 83604, 83606, 83607 | 9/9 |
| 7 | 83608, 83609, 83611, 83613, 83615, 83616, 83617, 83620, 83622 | 9/9 |
| 8 | 83626, 83627, 83628, 83629, 83630, 83632, 83635, 83639, 83641 | 9/9 |
| 9 | 83645, 83648, 83650, 83652, 83655, 83658, 83659, 83660, 83661 | 9/9 |
| 10 | 83663, 83664, 83665, 83667, 83668, 83669, 83671, 83673, 83674 | 9/9 |

A machine-readable row-level comparison is retained at `diagnostics/OPENLIGADB_2BL_MATCHDAY_3_10_PAIRING_AUDIT_2026-11-18.json`. This is pairing-only evidence: the provisional DFL list's broad date windows are not treated as exact kickoff confirmation.

Updated cumulative pairing coverage: **162/306** (nine pairings for each matchday 1–18). Remaining: 144/306. Result and exact kickoff counts are unchanged.

### Additional official pairing checks — Matchdays 13–18

The following 54 provider rows were compared with the ordered home/away pairings on pages 7–9 of the official DFL fixture-list PDF. All 54 pairings agree (9/9 for each matchday). Provider IDs are retained to make the check reproducible:

| Matchday | Provider match IDs | Pairing result |
|---|---|---:|
| 13 | 83707, 83709, 83708, 83710, 83712, 83722, 83715, 83717, 83719 | 9/9 |
| 14 | 83741, 83742, 83733, 83735, 83738, 83731, 83726, 83729, 83732 | 9/9 |
| 15 | 83747, 83748, 83743, 83746, 83749, 83745, 83744, 83750, 83751 | 9/9 |
| 16 | 83760, 83766, 83752, 83753, 83765, 83762, 83755, 83756, 83757 | 9/9 |
| 17 | 83774, 83777, 83773, 83775, 83776, 83771, 83770, 83772, 83778 | 9/9 |
| 18 | 83861, 83865, 83858, 83860, 83868, 83859, 83862, 83863, 83867 | 9/9 |

The provider rows fall within the DFL PDF's published matchday windows. The pairing comparison does not certify the provider's exact UTC timestamps. The DFB Datencenter supplies MD13 exact scheduling, and the DFL's 5 November update confirms exact scheduling for 2. Bundesliga MD14–18; detailed row-level UTC comparison remains open.

All 306 ordered pairings and all 99 completed results are verified against the stated sources. Exact kickoff verification is 108/306, with 198 pending. The completed-result gate is closed for matches already played; the full-season result gate necessarily remains open until the remaining 207 fixtures are completed. No promotion is justified until the other qualification gates pass.

## UEFA Champions League — Barcelona/Excelsior identity anomaly

The OpenLigaDB 2026/27 UCL artifact (run 44318059264; artifact 14433022672) records 36 team identities, including `Excelsior Rotterdam` (provider team ID 356), while `Barcelona` is absent.

The eight fixtures attached to team ID 356 are:

| Provider match ID | Kickoff UTC | Opponent | Provider score/status |
|---:|---|---|---|
| 87394 | 2026-09-09 16:45 | Feyenoord | 5–1 |
| 87409 | 2026-10-13 19:00 | Galatasaray | 1–4 |
| 87432 | 2026-10-20 19:00 | Paris Saint-Germain | 4–2 |
| 87445 | 2026-11-03 20:00 | Aston Villa | 3–0 |
| 87469 | 2026-11-25 17:45 | Sabah | Upcoming |
| 87480 | 2026-12-08 20:00 | Manchester City | Upcoming |
| 87508 | 2027-01-20 20:00 | Sporting CP | Upcoming |
| 87517 | 2027-01-27 20:00 | Como | Upcoming |

UEFA's official Barcelona schedule lists the same eight opponents, dates and four completed scores: https://www.uefa.com/uefachampionsleague/news/02a8-2176fa83582b-d99f0b27f405-1000--champions-league-league-phase-fixtures-by-team/. FC Barcelona independently confirms the same eight fixtures and local kick-off times: https://www.fcbarcelona.com/en/news/4568631/dates-and-times-for-uefa-cl-league-phase-fixtures-confirmed.

The same provider team ID 356 / `Excelsior Rotterdam` appears in the LaLiga 2026/27 provider roster and in 38 LaLiga fixture rows. This cross-competition recurrence supports investigating the provider's shared entity identity/catalogue, not treating the UCL anomaly as an isolated display typo.

### New provider single-match endpoint verification — 18 November 2026

A targeted read-only run retrieved the individual OpenLigaDB match-detail endpoint for all eight affected match IDs. Run 44324445847 succeeded and uploaded artifact 14435353397 (ZIP SHA-256 `81e30c99703e28aaa97bce65c0aef098377549b6d4669a8f07e820d955e4f120`). Observation time: 2026-11-18T14:28:02.442126Z.

- 8/8 single-match requests returned HTTP-success JSON objects with the requested match ID.
- 0 retrieval/parser errors.
- All eight detail responses independently repeat provider team ID 356 and team name `Excelsior Rotterdam` in the nested home/away team object.
- All eight detail responses identify the competition as league ID 4946, shortcut `ucl`, season 2026.
- After normalizing the season field's representation (integer in detail response, string in season response), all eight single-match identity records agree with the corresponding full-season record on league, kickoff, home/away team IDs and names.
- The expanded artifact records 46 occurrences of team ID 356 across the probed season payloads: 38 LaLiga rows and eight UCL rows.

Per-match raw detail response SHA-256:

| Match ID | Raw response SHA-256 |
|---:|---|
| 87394 | `48c6f17c7658abc95a46233984e63f0cba7eb14e1deecc2e4097d6f84a8b67eb` |
| 87409 | `3fc515fd6dbe6efb4e0d866e4e1b981d6dd4ca346768e9ddc6518954b5300b25` |
| 87432 | `77cd79b660aa6a1d19485be1785953a75b249830980fd4dd4c61264dc3a2fa22` |
| 87445 | `dcbf57f2253a17e2ab69776394127fc5528905fb0cf9ba38b5a558d36a9299ce` |
| 87469 | `5d36047015e18b821c41c05f2997791356bd69f73d82b26364bf3ce0ce80efbe` |
| 87480 | `1f252bd634f0d00b67d5ed16c49efa8eef9496be36c99711dd2a210a38060533` |
| 87508 | `1304366897d44c531378241eaaca36a77fc7b8bc110daeb2c39b3b96642ac0e6` |
| 87517 | `6182bbc6cfe6547cd38e381c4ba21ae9d9af7251a0da30a4ad559ee6358f401d` |

**Root-cause narrowing:** the mismatch is present in the provider's own single-match API responses as well as its season API responses. This rules out the OpenFooty ingestion/entity-linking layer as the origin of the observed team label/ID assignment in these records. The deeper provider-side cause (incorrect provider catalogue/team association, source entry process, or another provider data defect) remains unknown. No mapping correction is authorized. Keep all eight UCL records quarantined; keep the 38 LaLiga rows quarantined under the existing 140-fixture contamination finding.

**What is established:** provider-native season evidence labels ID 356 as Excelsior in both competitions; the eight UCL fixtures correspond to Barcelona's official schedule; Barcelona is absent from the provider's UCL roster.

### Nested team-object and goal-event contradiction — 18 November 2026

The downloaded targeted-detail artifact (run 44324445847, artifact 14435353397; ZIP SHA-256 `81e30c99703e28aaa97bce65c0aef098377549b6d4669a8f07e820d955e4f120`) contains all eight original nested match-detail payloads, not only normalized projections.

Across all eight detail responses, team ID 356 resolves to the same provider team object:
- `teamName=Excelsior Rotterdam`
- `shortName=Excelsior`
- `tla=EXC`
- `wikidataId=Q165188`

However, the completed UCL match records and their goal events correspond to FC Barcelona's official fixtures:
- Match 87394, Barcelona 5–1 Feyenoord: the provider's goal events for team ID 356 list Raphinha, Karim Adeyemi, Raphinha and Lamine Yamal; the Feyenoord goal is Sem Steijn; Gabriel Jesus scores the sixth. UEFA's official Matchday 1 report identifies the fixture as Barcelona 5–1 Feyenoord and describes the same scorers: https://www.uefa.com/uefachampionsleague/news/02a9-218d8d30549a-1b24ad6c6a98-1000--champions-league-matchday-1-wednesday-highlights-and-roun/.
- Match 87445, Barcelona 3–0 Aston Villa: the provider's goal events for team ID 356 are Lamine Yamal (7'), Raphinha (52') and Raphinha (64'). UEFA's official full-time report independently identifies FC Barcelona 3–0 Aston Villa and records those same three Barcelona goals: https://www.uefa.com/newsfiles/UCL/2027/2049607_FR.pdf.
- UEFA's official team-by-team schedule independently identifies the other two completed fixtures as Galatasaray 1–4 Barcelona and Paris Saint-Germain 4–2 Barcelona: https://www.uefa.com/uefachampionsleague/news/02a8-2176fa83582b-d99f0b27f405-1000--champions-league-league-phase-fixtures-by-team/.

This is stronger than a team-name-only anomaly. In the UCL match payloads, the fixture/result/event content identifies Barcelona, while the nested team object attached to the Barcelona side resolves to Excelsior Rotterdam. The same provider ID 356 is also present in 38 LaLiga rows under the Excelsior label.

**Narrowed diagnosis:** OpenLigaDB's own match-detail records contain a cross-competition team-entity metadata inconsistency for ID 356. The evidence is consistent with an incorrect or reused provider team-entity reference, but it does not yet establish whether the provider reused an ID, attached the wrong team object to these matches, or has a deeper catalogue/history defect. Do not globally remap ID 356 to Barcelona or Excelsior. Keep the eight UCL fixtures and the existing LaLiga contamination quarantine intact pending provider-side explanation and historical ID provenance.

**What remains unresolved:** the provider-side origin of the incorrect identity association, the history of team ID 356, and whether a provider catalogue/linking operation or an earlier data-entry process caused it. The downloaded artifact now includes the complete original nested match payloads; a provider maintainer explanation and historical team-ID provenance are still unavailable. Do not silently rename ID 356 to Barcelona. Keep all eight fixtures quarantined pending original payload and provider-side provenance evidence.

## UEFA Europa League and Conference League — Matchday 4 spot checks

The OpenLigaDB latest completed matchday rows were compared with UEFA's official matchday 4 reports:
- UEL: https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-the-league-phase-fixtures-and-results/
- UECL: https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--2026-27-conference-league-all-the-league-phase-fixtures/

The inspected sample includes 18 UEL and 18 UECL Matchday 4 fixtures/results. These are spot checks only, not full 144-row or 108-row season reconciliation. Full roster, ordered-pairing, kickoff and result audits remain required.

## Qualification decisions and safeguards

- OpenLigaDB remains `probe_only`.
- World Cup 2026 remains held: all 104 fixture pairings and final-outcome numeric values have been compared; 101/104 numeric agreements and three penalty discrepancies remain. The 95 rows without explicit `After90Minutes` remain unverified for regulation-time semantics. No results are promoted.
- 2. Bundesliga remains unqualified: 306/306 ordered pairings are now checked against the DFL fixture-list baseline; 99/99 completed results and 162/306 exact kickoff instants are checked. Full-season gates remain open.
- UCL remains unqualified; eight Barcelona schedule fixtures are attached to provider ID 356 labelled Excelsior.
- UEL and UECL remain unqualified; matchday spot checks do not replace full-season validation.
- No canonical ingestion, standings, training, prediction use or production activation is authorized.
- No model weights, production data or prediction calculations are changed.

## Execution update — 18 November 2026, 15:04 UTC

- PR #163 was promoted from draft after current-head tests, qualification workflow and artifact inspection passed, then squash-merged into `main`.
- Merge commit: `0b265bae558137957f69ec38f5be0963b395cdb9`.
- The merge contains only the research/read-only OpenLigaDB probe and evidence-capture changes; no production mappings, data stores, prediction code or model weights were modified.
- A follow-up current-season roster provenance sweep for team ID 356 has been added as a separate read-only workflow. It enumerates the 2026 OpenLigaDB catalogue, checks each competition-season team roster with a 1.2-second request gap, and retrieves full season match data only for competitions whose roster contains ID 356. Workflow run 44331219506 is in progress; no result is claimed until its artifact is inspected.
- PR #165 remains a draft and unmerged while its updated tests and new probe finish.

### LaLiga–Barcelona fixture crosswalk — identity collision now established

The 38 LaLiga rows containing provider team ID 356 were compared with FC Barcelona's official 2026/27 first-team schedule and results.

| Check | Result |
|---|---:|
| Provider rows with ID 356 | 38 |
| Official Barcelona LaLiga fixtures by date | 38/38 |
| Barcelona home/away position agreement | 38/38 |
| Opponent identity agreement | 32/38 |
| Opponent identity discrepancies | 6 |
| Completed score agreements | 11/11 |
| Provider result missing for 8 November | 1 |

The six opponent discrepancies are exactly:
- Two provider `AFC Ajax` rows where Barcelona's official opponent is Athletic Club.
- Two provider `AZ Alkmaar` rows where the official opponent is Atlético Madrid.
- Two provider `SC Cambuur` rows where the official opponent is Osasuna.

The other 32 opponent identities agree after transparent name normalization. All 38 provider fixture dates align with Barcelona's official schedule, and the first 11 completed scores agree with Barcelona's official results. The 8 November provider row has no result, while the official Barcelona result is Atlético Madrid 1–2 Barcelona.

The row-level crosswalk is retained at `diagnostics/OPENLIGADB_LALIGA_TEAM356_BARCELONA_CROSSWALK_2026-11-18.json`, with regression coverage in `tests/test_laliga_team356_barcelona_crosswalk.py`.

Official references:
- FC Barcelona's complete first-team schedule: https://www.fcbarcelona.com/en/football/first-team/schedule
- FC Barcelona's official results: https://www.fcbarcelona.com/en/football/first-team/results
- LALIGA's official Barcelona results: https://www.laliga.com/en-GB/clubs/fc-barcelona/results

**Updated diagnosis:** provider team ID 356 is the Excelsior Rotterdam team object in its team rosters and in 34 Eredivisie match rows, but the same ID is attached to the Barcelona side in 38 LaLiga fixture rows and eight UCL fixture rows. The LaLiga schedule crosswalk independently confirms the Barcelona assignment. This is a cross-competition entity/fixture contamination defect in the provider's data.

The exact internal cause remains unresolved: the evidence cannot yet distinguish global ID reuse, an incorrect team-object attachment during fixture creation, or a historical provider catalogue/linking error. Do not globally remap ID 356. Keep the affected LaLiga and UCL fixtures quarantined, and retain the six opponent mismatches as separate fixture-identity defects.

## Team ID 356 cross-competition roster sweep — first retained result

The first 2026 catalogue sweep (workflow #44331875403, artifact #14438688906; ZIP SHA-256 `5f8c92cda88ec9d4a030be6e0c236b012c0cf48aee25aceaa5d063ea7f827e15`) returned 88 catalogue rows, successfully checked 84 competition-season rosters, and found team ID 356 in four roster entries:

| Competition record | Shortcut | ID 356 label | Match rows involving ID 356 |
|---|---|---|---:|
| LaLiga EA Sports 2026/2027 | `la1` | Excelsior Rotterdam | 38 |
| Champions League 2026/2027 | `ucl` | Excelsior Rotterdam | 8 |
| Champions League 2026/27 | `ucl2026` | Excelsior Rotterdam | 0 |
| Eredivisie 2026 | `ERE` | Excelsior Rotterdam | 34 |

This establishes that the same provider team object is present in LaLiga and UCL rosters as well as the expected Eredivisie roster. The subsequent official crosswalk now confirms that all 38 LaLiga rows align by date and home/away position with FC Barcelona's 38-match schedule; 32/38 opponents agree and six are misidentified. The first 11 completed scores agree 11/11. The eight UCL rows remain the previously quarantined Barcelona fixtures, with UEFA goal-event evidence showing the Barcelona scorer sequence.

### Corrected roster sweep — complete

The percent-encoded rerun completed successfully: workflow #44332626052, artifact #14440022645 (ZIP SHA-256 `c0d18b0bf4f6d3681f36af085efdc20173ce2086143813dc75b7fc989a3e996a`).

- Catalogue entries: 88
- Competition-season rosters checked: 88/88
- Retrieval errors: 0
- Team ID 356 roster occurrences: 4
- Match rows returned for those occurrences: 80 (38 LaLiga, 8 UCL, 0 alternate UCL, 34 Eredivisie)

The first 84/88 run's four errors were entirely due to the probe's URL-encoding defect. The corrected full roster sweep confirms there were no provider retrieval failures in the 2026 catalogue sweep.

**Probe limitation found and fixed:** the four roster retrieval errors were caused by the probe constructing raw URLs for competition shortcuts containing spaces or non-ASCII characters (`Bundesliga 1`, `thüli-26`, `BLÖ`, `öbl`). These were client-side URL-encoding failures, not evidence of provider outages. The probe now percent-encodes shortcut and season path segments, and its regression test covers Unicode/space shortcuts.

An optional extended single-match detail capture was attempted, but it is not required for the current crosswalk and is being kept separate from the bounded roster qualification probe. The 38 season-level LaLiga rows, official Barcelona schedule comparison and 11 completed score agreements already establish the competition-scoped identity contamination. The eight original UCL detail payloads already retain the goal-event evidence. Any further LaLiga detail capture remains supplementary and must not delay the other qualification work.

## Next actions

1. Use the completed 88/88 roster sweep and the retained 38-row LaLiga/Barcelona crosswalk to establish historical team-ID provenance, investigate the six opponent mismatches, and prepare a provider-side explanation request. Optional additional LaLiga detail capture is supplementary, not a gate.
2. Matchdays 1–18 exact kickoff reconciliation is complete (162/162). The remaining 144 fixtures in Matchdays 19–34 await exact official scheduling; do not treat provisional date windows as kickoffs. Recheck those later matchdays as DFL announcements are published.
3. Review the four-match penalty normalization evidence and seek provider clarification for the `resultTypeID` versus match-level `resultTypeKind` inconsistency. The 104-row final-outcome comparison is 104/104 after normalization; keep the raw provider ledger unchanged and all World Cup results held.
4. Complete full-roster and full-fixture reconciliation for UCL, UEL and UECL, retaining duplicate-row anomalies.
5. Continue Premier League, Bundesliga and LaLiga discrepancies.
6. Perform separate-day correction-latency testing and finish source-rights review before any promotion proposal.
