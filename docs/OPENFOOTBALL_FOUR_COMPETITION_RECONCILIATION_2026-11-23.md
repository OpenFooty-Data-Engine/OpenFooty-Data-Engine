# OpenFootball four-competition official schedule reconciliation

**Review date:** 23 November 2026  
**Source artifact:** Collect Football Data run #45116552452, artifact #14792225839  
**Sample:** 38 future fixtures across four 2026/27 competitions

## Result

All **38/38 ordered team pairings** matched their official league schedules. Kickoff metadata was less reliable:

| Competition | Rows | Team pairings | Date matches | Date conflicts | Clock matches | Clock conflicts | Clock missing | Timezone present |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Premier League | 10 | 10/10 | 3 | 7 | 2 | 8 | 0 | 0 |
| Bundesliga | 9 | 9/9 | 9 | 0 | 9 | 0 | 0 | 0 |
| LaLiga | 10 | 10/10 | 4 | 6 | 0 | 0 | 10 | 0 |
| Ligue 1 | 9 | 9/9 | 9 | 0 | 9 | 0 | 0 | 0 |
| **Total** | **38** | **38/38** | **25** | **13** | **20** | **8** | **10** | **0** |

The date and clock columns are assessed independently. In the LaLiga sample, all ten source times were absent; four dates matched and six conflicted. For Bundesliga and Ligue 1, the local clock values matched the official schedules, but the OpenFootball rows supplied no timezone identifier. For the Premier League, seven dates conflicted and eight clock values conflicted.

## Official references

- [Premier League November fixture amendments](https://www.premierleague.com/en/news/4725574)
- [Bundesliga official Matchday 11 fixture export](https://products.bundesliga.com/fixtures/export/pdf?league%5B0%5D=1d570dd9-b10b-44de-9f64-8c91e56bf168&matchday%5B0%5D=11&season=b2f90c16-d6ef-40b1-a974-e6b1bf102c2a), generated 22 November 2026 18:31 CET
- [LaLiga official Matchday 14 schedule](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-14)
- [Ligue 1 official Matchday 12 TV programming](https://ligue1.com/en/articles/l1_article_5843-programmation-tv-j12-ligue-1-2026-2027)

## Interpretation and handling

The source's team pairings are correct in this sample, but fixture dates and times cannot be treated as uniformly reliable. Preserve all 13 date conflicts, eight clock conflicts and ten missing times. All 38 source timezone identifiers are null. Do not auto-correct source values, infer timezones, or translate `result_not_reported` into an authoritative `scheduled` status.

This is a manual sample reconciliation, not a full-season audit. The source remains CC0 and collection-enabled, but its kickoff metadata needs independent verification before it is considered prediction-ready.

Machine-readable report: `diagnostics/openfootball_four_competition_official_reconciliation_2026-11-23.json`.
