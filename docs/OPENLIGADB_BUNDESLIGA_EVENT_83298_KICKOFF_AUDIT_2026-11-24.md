# Bundesliga event 83298 kickoff audit — 24 November 2026

**Fixture:** FC Schalke 04 vs SV Werder Bremen  
**OpenLigaDB event:** `83298`  
**Competition:** Bundesliga 2026/27, Matchday 16  
**Disposition:** correct model-feature kickoff only; preserve the raw provider observation.

## Official DFB schedule

The official DFB Datencenter Matchday 16 page lists Schalke–Werder on **Thursday, 14 January 2027 at 20:30 Uhr**:
https://datencenter.dfb.de/datencenter/bundesliga/2026-2027/16

DFB's Datencenter states that kickoff times correspond to the time currently valid in Germany (CET or CEST depending on season). 14 January is winter time in Germany (CET, UTC+01:00); the 2027 summer-time period does not begin until 28 March:
https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX%3A52026XC01660

Therefore the official DFB kickoff is **2027-01-14T19:30:00Z**.

The official Bundesliga match-detail page independently lists Thursday 14 January at 19:30:
https://www.bundesliga.com/de/bundesliga/spieltag/2026-2027/16/fc-schalke-04-vs-sv-werder-bremen/liveticker

## Live OpenLigaDB observation

The current `GET https://api.openligadb.de/getmatchdata/83298` response contains:

- `matchDateTime`: `2027-01-13T20:30:00`
- `timeZoneID`: `W. Europe Standard Time`
- `matchDateTimeUTC`: `2027-01-13T19:30:00Z`
- `team1`: FC Schalke 04
- `team2`: SV Werder Bremen

The provider's local and UTC clock times agree with its timezone field, but the provider date is one calendar day earlier than the official DFB schedule.

## Correction applied

PR [#619](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/619) adds correction ID `openligadb-83298-bundesliga-official-kickoff`:

- Raw provider `kickoff_utc`: remains `2027-01-13T19:30:00Z`
- Model-feature `model_feature_kickoff_utc`: `2027-01-14T19:30:00Z`

The correction is restricted to event ID 83298, league shortcut `bl1`, and the exact ordered team names. A regression test verifies the model-feature correction and raw timestamp preservation. The natural scheduled collector must still verify that the corrected value persists in the schema-v6 artifact.
