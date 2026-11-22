# OpenLigaDB La Liga official score spot-check — 2026-11-17

## Scope and method

Read-only score verification of the 2026 OpenLigaDB `la1` observations whose two participants match the official 2026/27 LALIGA club roster and whose ordered fixture pairing was confirmed against the official LALIGA calendar.

- OpenLigaDB artifact: workflow run [44079406971](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44079406971), artifact ID `14327160033`, file `provider_match_observations.csv`.
- Artifact ZIP SHA-256: `594111b12c840ed49a31a3a12b00321de94243a8d5f0334047431da8ce901b78`.
- CSV SHA-256: `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`.
- Official result reference: LALIGA EA SPORTS 2026/27 matchday result pages and one official match page, linked per row below.
- Provider score extraction: only the result entry with `resultTypeKind == "After90Minutes"`; no numeric result-type inference or fallback to extra-time/penalty values.
- Eligible population: 69 completed provider observations whose two teams are on the official 2026/27 roster and whose ordered home/away pairing matches the official calendar.
- Sample: ten matches selected at approximately even chronological intervals from those 69 eligible observations.

This is a targeted systematic spot-check, not a random sample and not a dataset-wide accuracy estimate.

## Sample results — 10/10 agreed

| OpenLigaDB ID | Kickoff UTC in retained row | Provider fixture | Provider After90Minutes | Official LALIGA result | Reference |
|---:|---|---|---:|---:|---|
| 85335 | 2026-08-15 17:30Z | Deportivo Alaves vs FC Getafe | 3-0 | Deportivo Alavés 3-0 Getafe CF | [Matchday 1](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-1) |
| 85348 | 2026-08-22 17:30Z | FC Valencia vs Celta Vigo | 0-0 | Valencia CF 0-0 Celta | [Matchday 2](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-2) |
| 85357 | 2026-08-29 15:00Z | Levante UD vs Real Betis | 5-2 | Levante UD 5-2 Real Betis | [Matchday 3](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-3) |
| 85374 | 2026-09-05 19:00Z | FC Villareal vs Deportivo A Coruña | 2-3 | Villarreal CF 2-3 RC Deportivo | [Matchday 4](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-4) |
| 85376 | 2026-09-13 12:00Z | Celta Vigo vs FC Malaga | 1-1 | Celta 1-1 Málaga CF | [Matchday 5](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-5) |
| 85387 | 2026-09-17 17:00Z | Real Betis vs FC Getafe | 1-0 | Real Betis 1-0 Getafe CF | [Matchday 6](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-6) |
| 85410 | 2026-10-09 19:00Z | FC Malaga vs Espanyol Barcelona | 1-1 | Málaga CF 1-1 RCD Espanyol de Barcelona | [Official match page](https://www.laliga.com/en-GB/match/temporada-2026-2027-laliga-ea-sports-malaga-cf-rcd-espanyol-de-barcelona-8) |
| 85424 | 2026-10-17 14:15Z | FC Villareal vs Elche CF | 0-0 | Villarreal CF 0-0 Elche CF | [Matchday 9](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-9) |
| 85434 | 2026-10-24 16:30Z | FC Valencia vs FC Villareal | 1-2 | Valencia CF 1-2 Villarreal CF | [Matchday 10](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-10) |
| 85438 | 2026-11-01 17:30Z | Elche CF vs FC Valencia | 0-1 | Elche CF 0-1 Valencia CF | [Matchday 11](https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-11) |

All ten selected `After90Minutes` scores agree with the official LALIGA result references.

## Population and limitations

- 240 OpenLigaDB observations have ordered fixture-pair identity corroborated against the official LALIGA calendar.
- Of those 240, 69 are marked completed and contain an `After90Minutes` result in this snapshot; the other 171 are not marked completed in this snapshot.
- Ten of the 69 completed clean observations were checked against official LALIGA references; ten agreed.
- The 40 completed observations involving out-of-roster teams remain contaminated and were not included in this score sample.
- This audit does not establish exact kickoff UTC accuracy. The timestamps above are copied from the provider artifact; the score comparison did not normalize official page display times into UTC.
- This sample does not establish score accuracy for the remaining 59 clean completed observations, the 40 contaminated completed observations, or the provider's correction latency and full-season completeness.
- The previously documented Premier League AFC Bournemouth–Brentford conflict (OpenLigaDB match 86558: 2-1 vs official 2-2) remains a separate unresolved issue and is not affected by this La Liga sample.

## Decision

- Record the La Liga sample as 10/10 official score agreements, not as full-season validation.
- Keep all OpenLigaDB observations quarantined and `result_verification_status=unverified`.
- Do not promote any score, canonical result, fixture/team mapping, standings, training data or prediction input from this spot-check.
- Next: verify the remaining 59 clean completed La Liga scores against official match centres; separately investigate the 40 completed contaminated rows and the 140 out-of-roster fixtures. Keep kickoff-time/timezone verification as a separate acceptance gate.
