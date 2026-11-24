# Official LALIGA kickoff publication audit — Matchdays 17–38

**Audit date:** 24 November 2026  
**Competition:** LALIGA EA SPORTS 2026/27  
**Source:** Official LALIGA English-GB matchday results pages, with the official Spanish advance notice and prior locale calibration used for Matchday 23.

## Findings

I checked the official results/match-centre page for every matchday from 17 through 38. The page's `DATETIME` field is the relevant publication evidence:

| Matchdays | Fixtures | Exact kickoff times published | `DATETIME --:--` |
|---|---:|---:|---:|
| 17–22 | 60 | 0 | 60 |
| 23 | 10 | 2 advanced fixtures | 8 |
| 24–38 | 150 | 0 | 150 |
| **Total** | **220** | **2** | **218** |

The two advanced Matchday 23 fixtures are:
- Real Sociedad–Real Madrid: 18:00 GMT/UTC on 2 December 2026 (Spanish announcement: 19:00 CET);
- FC Barcelona–Atlético de Madrid: 20:30 GMT/UTC on 2 December 2026 (Spanish announcement: 21:30 CET).

The English-GB Matchday 23 results page publishes those exact times. The prior Matchday 13 cross-locale audit established that the English-GB results listing aligns with GMT/UTC while the Spanish-local page is one hour later in CET. The two pages agree by a one-hour offset.

## Row-level treatment

### Clean pairing: Real Sociedad–Real Madrid

OpenLigaDB event `85563` is the clean ordered pairing. Its raw provider kickoff remains `2027-02-07T14:30:00Z`, the original Matchday 23 date. PR [#614](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/614) adds the separate model-feature correction `2026-12-02T18:00:00Z`. The raw provider observation is not modified.

### Identity-conflicted pairing: Barcelona–Atlético

The official schedule publishes 20:30 UTC. The retained OpenLigaDB row is event `85561`, currently Excelsior Rotterdam–AZ Alkmaar, one of the team-ID 356 identity conflicts. It remains quarantined under Issue [#171](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/issues/171); no correction or global remap is applied.

## Official page review

Each URL below was fetched on 24 November 2026. For Matchdays 17–22 and 24–38, all ten fixture rows display `--:--` in the `DATETIME` column. Matchday 23 has the two advanced times above and eight remaining `--:--` rows.

- [Matchday 17](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-17)
- [Matchday 18](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-18)
- [Matchday 19](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-19)
- [Matchday 20](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-20)
- [Matchday 21](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-21)
- [Matchday 22](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-22)
- [Matchday 23](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-23)
- [Matchday 24](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-24)
- [Matchday 25](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-25)
- [Matchday 26](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-26)
- [Matchday 27](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-27)
- [Matchday 28](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-28)
- [Matchday 29](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-29)
- [Matchday 30](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-30)
- [Matchday 31](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-31)
- [Matchday 32](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-32)
- [Matchday 33](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-33)
- [Matchday 34](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-34)
- [Matchday 35](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-35)
- [Matchday 36](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-36)
- [Matchday 37](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-37)
- [Matchday 38](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-38)

Official Matchday 23 advance notice:
https://www.laliga.com/es-US/noticias/horarios-de-los-partidos-adelantados-de-la-jornada-23-de-laliga-ea-sports

## Implication for Issue #88

The 240 clean-pairing audit cohort now stands at:
- 83 exact raw provider kickoff matches;
- 17 official scheduled-time model-feature corrections (10 MD14–15, six MD16, one advanced MD23);
- 140 rows without exact official kickoff evidence.

The 22 official matchday pages show only two exact advanced times; one is a clean provider pairing and is now corrected, while the other is quarantined for identity conflict. The 140 unresolved clean-pairing rows have no exact time in the reviewed official pages as of 24 November. Keep their kickoff feature values unresolved; do not infer times from date-only entries or placeholders.
