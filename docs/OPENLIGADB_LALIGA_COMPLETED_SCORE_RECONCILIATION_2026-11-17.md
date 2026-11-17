# OpenLigaDB La Liga completed-score reconciliation — 2026-11-17

## Scope and source snapshot

This audit expands the earlier ten-match sample to every completed OpenLigaDB La Liga observation whose two participants and ordered home/away pairing match the official LALIGA 2026/27 season.

- OpenLigaDB artifact: workflow run [44079406971](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44079406971), artifact ID `14327160033`, file `provider_match_observations.csv`.
- Artifact ZIP SHA-256: `594111b12c840ed49a31a3a12b00321de94243a8d5f0334047431da8ce901b78`.
- CSV SHA-256: `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`.
- Official references: LALIGA 2026/27 results pages for matchdays 1–11, linked in the table.
- Provider score extraction: only `resultTypeKind == "After90Minutes"`; no fallback to extra-time or penalty results.
- Team aliases are deterministic and explicit; fixture identity was already independently reconciled against the official full-season calendar in [the pairing audit](OPENLIGADB_LALIGA_OFFICIAL_FIXTURE_RECONCILIATION_2026-11-17.md).

## Result

<badge color="success">69/69 exact score agreements</badge>

| Population | Count |
|---|---:|
| OpenLigaDB La Liga observations | 380 |
| Ordered pairings confirmed against official calendar | 240 |
| Completed observations among those 240 | 69 |
| Completed clean observations compared with official LALIGA results | 69 |
| Exact score agreements | 69 |
| Score disagreements | 0 |
| Completed observations involving out-of-roster clubs, held out | 40 |

Every one of the 69 completed observations whose ordered fixture pairing matches the official LALIGA calendar has an `After90Minutes` score that agrees with the official LALIGA matchday result page. These observations span matchdays 1–11, including fixtures rescheduled from their original matchday windows.

## Full 69-match comparison

| Matchday | OpenLigaDB ID | Provider kickoff UTC | Provider fixture | After90Minutes | Official reference |
|---:|---:|---|---|---:|---|
| 1 | 85335 | 2026-08-15T17:30:00Z | Deportivo Alaves vs FC Getafe | 3-0 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-1) |
| 1 | 85336 | 2026-08-15T19:30:00Z | FC Sevilla vs Rayo Vallecano | 2-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-1) |
| 1 | 85337 | 2026-08-16T15:00:00Z | Racing Santander vs FC Villareal | 2-2 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-1) |
| 1 | 85338 | 2026-08-16T17:00:00Z | Espanyol Barcelona vs Levante UD | 3-0 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-1) |
| 1 | 85340 | 2026-08-17T19:00:00Z | Deportivo A Coruña vs Elche CF | 1-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-1) |
| 2 | 85345 | 2026-08-20T19:00:00Z | Rayo Vallecano vs Deportivo Alaves | 1-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-2) |
| 2 | 85346 | 2026-08-21T19:00:00Z | Real Betis vs Real Sociedad | 1-0 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-2) |
| 2 | 85348 | 2026-08-22T17:30:00Z | FC Valencia vs Celta Vigo | 0-0 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-2) |
| 2 | 85349 | 2026-08-22T19:30:00Z | Espanyol Barcelona vs Real Madrid | 1-2 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-2) |
| 2 | 85351 | 2026-08-23T17:30:00Z | FC Getafe vs Racing Santander | 1-0 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-2) |
| 2 | 85354 | 2026-08-24T19:30:00Z | FC Malaga vs Deportivo A Coruña | 1-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-2) |
| 1 | 85342 | 2026-08-25T19:00:00Z | FC Valencia vs Real Betis | 0-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-1) |
| 1 | 85343 | 2026-08-26T19:00:00Z | Real Madrid vs Real Sociedad | 4-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-1) |
| 3 | 85355 | 2026-08-28T17:00:00Z | Racing Santander vs Elche CF | 3-2 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-3) |
| 3 | 85356 | 2026-08-28T19:30:00Z | Deportivo Alaves vs FC Villareal | 1-0 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-3) |
| 3 | 85357 | 2026-08-29T15:00:00Z | Levante UD vs Real Betis | 5-2 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-3) |
| 3 | 85358 | 2026-08-29T17:00:00Z | Real Sociedad vs Espanyol Barcelona | 2-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-3) |
| 3 | 85360 | 2026-08-30T15:00:00Z | Real Madrid vs FC Malaga | 4-0 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-3) |
| 3 | 85361 | 2026-08-30T17:30:00Z | Deportivo A Coruña vs FC Valencia | 3-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-3) |
| 6 | 85394 | 2026-09-03T19:00:00Z | Real Sociedad vs Celta Vigo | 0-0 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-6) |
| 4 | 85367 | 2026-09-04T19:00:00Z | Real Betis vs Real Madrid | 1-0 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-4) |
| 4 | 85372 | 2026-09-05T16:30:00Z | Rayo Vallecano vs Racing Santander | 3-2 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-4) |
| 4 | 85374 | 2026-09-05T19:00:00Z | FC Villareal vs Deportivo A Coruña | 2-3 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-4) |
| 4 | 85371 | 2026-09-06T16:30:00Z | FC Malaga vs Levante UD | 0-0 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-4) |
| 4 | 85369 | 2026-09-06T19:00:00Z | Espanyol Barcelona vs FC Sevilla | 1-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-4) |
| 4 | 85370 | 2026-09-07T17:00:00Z | FC Getafe vs Celta Vigo | 1-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-4) |
| 4 | 85368 | 2026-09-07T19:30:00Z | Elche CF vs Real Sociedad | 2-3 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-4) |
| 5 | 85383 | 2026-09-11T19:00:00Z | FC Sevilla vs FC Valencia | 1-0 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-5) |
| 5 | 85380 | 2026-09-12T12:00:00Z | Racing Santander vs Deportivo Alaves | 2-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-5) |
| 5 | 85381 | 2026-09-12T19:00:00Z | Real Madrid vs Rayo Vallecano | 4-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-5) |
| 5 | 85376 | 2026-09-13T12:00:00Z | Celta Vigo vs FC Malaga | 1-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-5) |
| 5 | 85377 | 2026-09-13T16:30:00Z | FC Getafe vs Deportivo A Coruña | 1-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-5) |
| 5 | 85384 | 2026-09-14T19:00:00Z | FC Villareal vs Real Betis | 1-2 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-5) |
| 6 | 85393 | 2026-09-15T17:00:00Z | Rayo Vallecano vs Espanyol Barcelona | 2-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-6) |
| 6 | 85385 | 2026-09-15T18:00:00Z | Deportivo Alaves vs FC Valencia | 0-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-6) |
| 6 | 85389 | 2026-09-15T19:30:00Z | Elche CF vs Real Madrid | 2-3 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-6) |
| 6 | 85388 | 2026-09-16T17:00:00Z | Deportivo A Coruña vs FC Sevilla | 0-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-6) |
| 6 | 85387 | 2026-09-17T17:00:00Z | Real Betis vs FC Getafe | 1-0 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-6) |
| 6 | 85392 | 2026-09-17T19:30:00Z | FC Malaga vs FC Villareal | 1-3 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-6) |
| 7 | 85399 | 2026-09-18T19:00:00Z | Espanyol Barcelona vs Elche CF | 1-3 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-7) |
| 7 | 85397 | 2026-09-19T16:30:00Z | Celta Vigo vs Racing Santander | 5-0 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-7) |
| 7 | 85400 | 2026-09-20T12:00:00Z | FC Getafe vs FC Malaga | 1-0 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-7) |
| 7 | 85398 | 2026-09-20T16:30:00Z | Deportivo A Coruña vs Real Betis | 1-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-7) |
| 7 | 85404 | 2026-09-20T16:30:00Z | FC Villareal vs Levante UD | 3-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-7) |
| 7 | 85403 | 2026-09-20T19:00:00Z | FC Valencia vs Real Sociedad | 2-3 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-7) |
| 8 | 85410 | 2026-10-09T19:00:00Z | FC Malaga vs Espanyol Barcelona | 1-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-8) |
| 8 | 85413 | 2026-10-10T19:00:00Z | Real Madrid vs FC Villareal | 1-0 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-8) |
| 8 | 85407 | 2026-10-11T12:00:00Z | Elche CF vs Celta Vigo | 0-0 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-8) |
| 8 | 85414 | 2026-10-11T14:15:00Z | Real Sociedad vs Deportivo A Coruña | 3-2 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-8) |
| 8 | 85411 | 2026-10-11T19:00:00Z | Racing Santander vs FC Valencia | 2-2 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-8) |
| 8 | 85409 | 2026-10-12T19:00:00Z | Levante UD vs FC Sevilla | 3-3 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-8) |
| 9 | 85417 | 2026-10-16T19:00:00Z | Deportivo A Coruña vs Levante UD | 1-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-9) |
| 9 | 85424 | 2026-10-17T14:15:00Z | FC Villareal vs Elche CF | 0-0 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-9) |
| 9 | 85416 | 2026-10-18T14:15:00Z | Celta Vigo vs Deportivo Alaves | 2-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-9) |
| 9 | 85420 | 2026-10-18T16:30:00Z | FC Malaga vs Real Sociedad | 2-5 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-9) |
| 9 | 85422 | 2026-10-18T19:00:00Z | Real Madrid vs FC Sevilla | 4-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-9) |
| 9 | 85419 | 2026-10-19T19:00:00Z | FC Getafe vs Rayo Vallecano | 1-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-9) |
| 10 | 85425 | 2026-10-23T19:00:00Z | Deportivo Alaves vs FC Malaga | 1-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-10) |
| 10 | 85431 | 2026-10-24T12:00:00Z | Rayo Vallecano vs Elche CF | 0-3 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-10) |
| 10 | 85430 | 2026-10-24T14:15:00Z | Racing Santander vs Espanyol Barcelona | 2-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-10) |
| 10 | 85434 | 2026-10-24T16:30:00Z | FC Valencia vs FC Villareal | 1-2 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-10) |
| 10 | 85428 | 2026-10-25T15:15:00Z | Celta Vigo vs Real Betis | 0-0 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-10) |
| 10 | 85432 | 2026-10-25T17:30:00Z | Real Sociedad vs Levante UD | 2-1 | [Official results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-10) |
| 11 | 85444 | 2026-10-30T20:00:00Z | FC Villareal vs Espanyol Barcelona | 0-1 | [Official results](https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-11) |
| 11 | 85443 | 2026-10-31T15:15:00Z | Rayo Vallecano vs Celta Vigo | 3-0 | [Official results](https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-11) |
| 11 | 85436 | 2026-10-31T17:30:00Z | Real Betis vs FC Malaga | 2-1 | [Official results](https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-11) |
| 11 | 85440 | 2026-11-01T13:00:00Z | FC Getafe vs FC Sevilla | 3-1 | [Official results](https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-11) |
| 11 | 85442 | 2026-11-01T15:15:00Z | Racing Santander vs Real Madrid | 0-3 | [Official results](https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-11) |
| 11 | 85438 | 2026-11-01T17:30:00Z | Elche CF vs FC Valencia | 0-1 | [Official results](https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-11) |

## Interpretation and limitations

- This is a complete comparison of the **69 completed, roster-clean, official-pairing-matched rows in the retained artifact**, not a validation of all 380 provider observations.
- The 40 completed observations involving AFC Ajax, AZ Alkmaar, Excelsior Rotterdam or SC Cambuur remain excluded and unresolved.
- The other 171 roster-clean observations are not marked completed in this snapshot; no result is inferred for them.
- Kickoff UTC instants and timezone conversion were not verified by this score audit. The timestamps shown are copied from the provider snapshot.
- This audit does not establish provider correction latency, historical revision behavior, season completeness, or whether the provider may safely be used as a canonical fixture source.
- The previously documented Premier League AFC Bournemouth–Brentford conflict (OpenLigaDB match 86558: 2-1 vs official 2-2) remains a separate unresolved conflict.

## Decision

- Record **69/69 completed clean La Liga score agreements** against official LALIGA results.
- Retain all 380 OpenLigaDB observations in the provider evidence/quarantine layer and leave `result_verification_status=unverified`.
- Do not promote scores, canonical results, fixture/team mappings, standings, training data or prediction inputs based solely on this score reconciliation.
- Next gates: resolve the 140 out-of-roster fixture rows and 40 contaminated completed scores; separately verify kickoff UTC/timezone values, source correction behavior and full-season completeness.
