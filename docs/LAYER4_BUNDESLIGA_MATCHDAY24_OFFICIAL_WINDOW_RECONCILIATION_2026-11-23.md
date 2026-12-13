# Bundesliga Matchday 24 — official-window reconciliation

**Review date:** 23 November 2026  
**Competition:** Bundesliga 2026/27, Matchday 24

## Result

The nine fixture pairings from OpenFootball and OpenLigaDB match after one team-name alias normalization: `TSG 1899 Hoffenheim` and `TSG Hoffenheim` refer to the same club.

- OpenFootball: all nine date-only records show **3 March 2027**; no kickoff time or timezone is supplied.
- OpenLigaDB: all nine records show **2 March 2027, 19:30 UTC**; the records remain `result_verification_status=unverified` and the source's `match_finished_flag=false` does not establish a scheduled status.
- Official DFB schedule: all nine pairings are listed within the **2–4 March 2027** Matchday 24 window.
- Official Bundesliga Matchday 24 page: still says the matchday has not yet been scheduled.
- DFL announcement dated 5 November: exact scheduling for later matchdays will be announced no later than the week beginning **21 December 2026**.

Both provider dates fall inside the official matchday window. This is **not a confirmed date conflict**. The exact day and kickoff time remain unverified. Neither provider value should be made canonical until the exact official schedule is published.

## Nine pairings

| Fixture | OpenFootball date | OpenLigaDB kickoff (UTC) | OpenLigaDB ID |
|---|---|---|---:|
| Eintracht Frankfurt vs Borussia Dortmund | 3 Mar | 2 Mar 19:30 | 83365 |
| FC Schalke 04 vs 1. FC Köln | 3 Mar | 2 Mar 19:30 | 83370 |
| Bayer 04 Leverkusen vs TSG 1899 Hoffenheim | 3 Mar | 2 Mar 19:30 | 83364 |
| FC Bayern München vs SC Freiburg | 3 Mar | 2 Mar 19:30 | 83363 |
| SV Werder Bremen vs 1. FSV Mainz 05 | 3 Mar | 2 Mar 19:30 | 83369 |
| 1. FC Union Berlin vs FC Augsburg | 3 Mar | 2 Mar 19:30 | 83366 |
| SV 07 Elversberg vs RB Leipzig | 3 Mar | 2 Mar 19:30 | 83371 |
| Borussia Mönchengladbach vs VfB Stuttgart | 3 Mar | 2 Mar 19:30 | 83367 |
| Hamburger SV vs SC Paderborn 07 | 3 Mar | 2 Mar 19:30 | 83368 |

## Evidence

- DFB season schedule: https://datencenter.dfb.de/competitions/bundesliga/seasons/2026-2027
- Official Bundesliga Matchday 24: https://www.bundesliga.com/en/bundesliga/matchday/cn/24
- DFL exact scheduling notice: https://www.bundesliga.com/en/bundesliga/news/confirmed-kick-off-times-dates-2026-27-fixtures-23955
- OpenFootball fixture source: https://github.com/openfootball/football.json/blob/master/2026-27/de.1.json
- OpenLigaDB source: https://api.openligadb.de/getmatchdata/bl1/2026

Machine-readable details: `diagnostics/bundesliga_matchday24_official_window_reconciliation_2026-11-23.json`.

## Layer 4 impact

The nine pairings are reconciled; the exact kickoff date/time remains unverified until the DFL's next scheduling announcement. OpenFootball timezone provenance remains missing. No canonical fixture values were changed, no source status was promoted, and no new provider requests were made.
