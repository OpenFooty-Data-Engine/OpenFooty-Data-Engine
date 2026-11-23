# OpenFootball eight-competition official schedule audit

**Review date:** 23 November 2026  
**Source artifact:** workflow run #45116552452, artifact #14792225839  
**Season:** 2026/27

## Aggregate result

The audit examined 90 future-date rows across eight competitions. Official schedules were available for 62 rows; 28 remain unverified (18 Championship rows not covered by the EFL selected-TV list and 10 Serie A Matchday 13 rows not independently reconciled).

Among the 62 official comparisons:
- 54/62 ordered team pairings matched; 8 conflicted.
- 41 dates matched; 21 dates conflicted.
- 52 rows had a source clock value: 35 matched and 17 conflicted.
- 10 LaLiga source clock values were missing.
- All 90 source rows lacked a timezone identifier.

## Competition-level findings

| Competition | Source rows examined | Officially compared | Pairings matched | Main result |
|---|---:|---:|---:|---|
| Premier League | 10 | 10 | 10/10 | 7 date conflicts; 8 clock conflicts |
| Bundesliga | 9 | 9 | 9/9 | All dates and local clock values matched; timezone missing |
| LaLiga | 10 | 10 | 10/10 | 6 date conflicts; all 10 times missing |
| Ligue 1 | 9 | 9 | 9/9 | All dates and local clock values matched; timezone missing |
| Championship | 24 | 6 | 6/6 | Six selected EFL TV fixtures matched; 18 other rows unverified |
| Primeira Liga | 7 | 7 | 0/7 | All seven source pairings conflict with official Matchday 12 |
| Eredivisie | 9 | 9 | 9/9 | All dates and local clock values matched; timezone missing |
| Serie A | 12 | 2 | 1/2 | Juventus–Venezia date stale; Monza–Fiorentina time conflict; 10 Matchday 13 rows unverified |

## Important conflicts

**Primeira Liga:** the seven OpenFootball Matchday 12 pairings (Marítimo–Nacional, Moreirense–Santa Clara, Arouca–Rio Ave, Académico–Alverca, Vitória Guimarães–Estrela, Gil Vicente–Estoril, Porto–Sporting) did not match any of the official Matchday 12 pairings published by Liga Portugal. This is a competition-level quality hold.

**Serie A:** OpenFootball lists Juventus–Venezia on 23 November at 20:45, while the official calendar shows that match completed on 22 November at 11:30. It lists Monza–Fiorentina on 23 November at 18:30, while the official calendar shows 19:45. Ten Matchday 13 rows dated 29 November remain unverified against an official Matchday 13 schedule.

**Championship:** the six selected fixtures on the official EFL upcoming-TV page matched the OpenFootball date and time. That page is not the complete Championship fixture list, so the remaining 18 rows are unverified, not confirmed.

## Official references

- [Premier League November fixture amendments](https://www.premierleague.com/en/news/4725574)
- [Bundesliga official Matchday 11 fixture export](https://products.bundesliga.com/fixtures/export/pdf?league%5B0%5D=1d570dd9-b10b-44de-9f64-8c91e56bf168&matchday%5B0%5D=11&season=b2f90c16-d6ef-40b1-a974-e6b1bf102c2a)
- [LaLiga official Matchday 14 schedule](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-14)
- [Ligue 1 official Matchday 12 programming](https://ligue1.com/en/articles/l1_article_5843-programmation-tv-j12-ligue-1-2026-2027)
- [EFL official upcoming TV fixtures](https://www.efl.com/how-to-watch/upcoming-tv-games/)
- [Liga Portugal official Matchday 12 schedule](https://www.ligaportugal.pt/noticias/25288/horarios-definidos-ate-a-13.a-jornada)
- [KNVB official Eredivisie programme](https://www.knvb.nl/competities/eredivisie/programma)
- [Lega Serie A official calendar](https://en.legaseriea.it/serie-a/fixtures-results)

## Handling

OpenFootball remains CC0 and collection-enabled, but its schedule quality is competition-specific. Keep Primeira Liga and the checked Serie A sample out of downstream use pending revalidation. Do not auto-correct source values, infer timezones, or convert `result_not_reported` into an authoritative scheduled status. This is a manual sample audit, not a full-season validation.

Machine-readable report: `diagnostics/openfootball_eight_competition_official_reconciliation_2026-11-23.json`.
