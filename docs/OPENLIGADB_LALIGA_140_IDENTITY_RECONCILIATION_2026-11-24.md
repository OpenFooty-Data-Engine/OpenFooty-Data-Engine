# OpenLigaDB La Liga 140-row identity reconciliation — 24 November 2026

## Result

<badge color="warning">Identity unresolved for 139 rows</badge>

The 140 out-of-roster OpenLigaDB observations were compared against the official KNVB 2026/27 Eredivisie programme and the official LALIGA match centre for event 85382.

| Classification | Rows | Meaning |
|---|---:|---|
| Wrong La Liga fixture identity | 1 | Event 85382 names AZ Alkmaar, while LALIGA identifies Atlético de Madrid |
| Pairing absent from KNVB programme | 127 | Not an official Eredivisie pairing in the reviewed programme; other competition remains unknown |
| KNVB pairing, source date mismatch | 11 | Pairing exists in the official programme, but source date falls outside the official date/window |
| Provisional KNVB date-window candidate | 1 | Event 85670 falls inside the official 30 April–2 May window; exact kickoff not yet published |
| Confirmed Eredivisie fixtures | 0 | No row has a fully verified exact fixture/date/time outcome |

Machine-readable row classification: [diagnostics/openligadb_laliga_140_identity_reconciliation_2026-11-24.json](../diagnostics/openligadb_laliga_140_identity_reconciliation_2026-11-24.json).

## Event 85382

OpenLigaDB event 85382 records Real Sociedad vs AZ Alkmaar, 0–3, on 13 September 2026. The official LALIGA match centre identifies the actual Matchday 5 fixture as **Real Sociedad 0–3 Atlético de Madrid** on the same date. The score alone therefore does not establish that the OpenLigaDB fixture identity is correct.

- [Official LALIGA match centre](https://www.laliga.com/en-GB/match/temporada-2026-2027-laliga-ea-sports-real-sociedad-atletico-de-madrid-5)
- [Official LALIGA Matchday 5 results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-5)

The earlier goal-array discrepancy is resolved separately. Three repeated season/single endpoint comparisons found the same three goal records and identical per-goal fields by stable `goalID`; only array order differed. No goal-event content mismatch remains. See [run 44155045595 / artifact 14360133868](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44155045595/artifacts/14360133868).

## KNVB comparison

The 140 rows contain four out-of-roster Dutch clubs: Ajax, AZ, Excelsior Rotterdam and SC Cambuur. The KNVB programme contains 12 ordered pairings that also occur among the 140 provider rows. Eleven of those rows have source dates outside the published official date/date-window evidence available on 24 November. Event 85670 (Excelsior Rotterdam vs SC Cambuur, 2 May 2027) falls within the provisional 30 April–2 May window, but the exact matchday date/time has not yet been published. The KNVB final-programme announcement states that matchdays 22 onward are scheduled in stages; later changes remain possible.

The 127 remaining rows do not match an ordered pairing in the official KNVB programme. They remain unresolved observations; this audit does not assign them to another competition.

Official schedule references:
- [KNVB current Eredivisie programme](https://www.knvb.nl/competities/eredivisie/programma)
- [KNVB final programme announcement](https://www.knvb.nl/node/71918)
- [KNVB concept programme PDF](https://www.knvb.nl/downloads/bestand/30057/conceptcompetitieprogrammavriendenloterijeredivisie202627), used only for provisional date windows where final dates/times are not yet published

## Current provider endpoint state

A live recheck on 24 November 2026 returned:
- `GET /getmatchdata/la1/2026` → `[]`
- `GET /getmatchdata/85382` → HTTP 404

The reason for this change is unknown. It is not evidence that the provider corrected the historical rows. The retained snapshot and provenance artifact remain the baseline.

## Method and limits

- Used the exact retained 140-row provenance artifact (Actions artifact 14355166916; JSON SHA-256 recorded in the machine-readable report).
- Compared ordered home/away pairings deterministically against the official KNVB programme.
- Normalized only the explicit provider aliases `AFC Ajax → Ajax` and `AZ Alkmaar → AZ`; no fuzzy matching.
- Compared source UTC date strings to official published dates/date windows only. No timezone conversion was inferred.
- The KNVB programme leaves exact dates/times for later matchdays pending further publication; a date-window match is a candidate, not exact confirmation.
- No raw provider observation was edited or deleted.

## Decision

Do not relabel all 140 rows as Eredivisie. Keep all raw rows available for private analysis under the blanket public-access rule, but retain row-level identity uncertainty. Only a separate, evidence-backed overlay may record the correction for event 85382; no canonical fixture rewrite is made by this audit.
