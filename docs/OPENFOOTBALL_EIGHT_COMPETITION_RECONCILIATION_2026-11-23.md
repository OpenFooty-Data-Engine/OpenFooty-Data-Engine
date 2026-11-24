# OpenFootball eight-competition official schedule audit

**Review date:** 24 November 2026 (updated with official Serie A Matchday 13 schedule)  
**Source artifact:** workflow run #45116552452, artifact #14792225839  
**Season:** 2026/27

## Aggregate result

The audit examined 90 future-date rows across eight competitions. Official schedules are now available for 81 rows; nine remain unverified (Watford–Blackburn on Matchday 17 Wednesday and eight Matchday 18 Saturday fixtures). The ten Serie A Matchday 13 rows have now been reconciled against first-party Lega Serie A match-preview pages and a separate Europe/Rome kickoff overlay.

Among the 81 official comparisons:
- 73/81 ordered team pairings matched; 8 conflicted.
- 54 dates matched; 27 dates conflicted.
- 52 rows had a source clock value: 35 matched and 17 conflicted.
- 20 source clock values were missing (10 LaLiga and 10 Serie A Matchday 13 rows).
- All 90 raw source rows lacked a timezone identifier. The ten Serie A Matchday 13 overlay rows now carry `Europe/Rome` and explicit UTC conversions.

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
| Serie A | 12 | 12 | 11/12 | One earlier pairing conflict remains; the two earlier date/clock conflicts remain; all ten Matchday 13 rows now have official local kickoff and UTC overlay values |

## Important conflicts

**Primeira Liga:** the seven OpenFootball Matchday 12 pairings (Marítimo–Nacional, Moreirense–Santa Clara, Arouca–Rio Ave, Académico–Alverca, Vitória Guimarães–Estrela, Gil Vicente–Estoril, Porto–Sporting) did not match any of the official Matchday 12 pairings published by Liga Portugal. This is a competition-level quality hold.

**Serie A:** OpenFootball lists Juventus–Venezia on 23 November at 20:45, while the official calendar shows that match completed on 22 November at 11:30. It lists Monza–Fiorentina on 23 November at 18:30, while the official calendar shows 19:45. Ten Matchday 13 rows originally dated 29 November are now verified against official Lega Serie A match-preview pages. Their official dates range from 27–30 November and their local kickoff times range from 12:30–20:45. The separate overlay records all ten Europe/Rome local datetimes and UTC instants; the original OpenFootball rows remain unchanged.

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

### EFL Championship Matchday 17 Tuesday — first-party match-centre verification

The official EFL Match Centre page [g2647351](https://www.efl.com/match-centre/g2647351) lists all eight Tuesday 24 November fixtures and exact times. All eight pairings, dates and clock values match OpenFootball rows 192–199; seven were previously outside the selected-TV evidence set. Kickoff times are 19:45 for Bristol City–Wrexham, Cardiff City–Preston, Charlton–Lincoln, Middlesbrough–Swansea, Norwich–QPR, Portsmouth–West Ham and Sheffield United–Southampton; Wolves–Derby is 20:00 (already verified in the selected-TV check). Europe/London is GMT/UTC+00:00 on 24 November 2026. No correction overlay is required because source values already match.

Machine-readable verification: `diagnostics/openfootball_efl_matchday17_tuesday_verification_2026-11-24.json`.

### EFL Championship Matchday 17 Wednesday — official club schedule verification

Two additional Wednesday 25 November fixtures now match official club pages: [Bolton Wanderers–West Bromwich Albion](https://www.bwfc.co.uk/fixture/view/12454) and [Burnley–Birmingham City](https://www.burnleyfootballclub.com/upcoming-events). Both publish 19:45 local time; Burnley explicitly labels 19:45 GMT. These match OpenFootball rows 201 and 202 exactly. No correction overlay is required. Machine-readable verification: `diagnostics/openfootball_efl_matchday17_wednesday_club_verification_2026-11-24.json`.

### Serie A Matchday 13 first-party schedule evidence

- [Sassuolo–Napoli](https://www.legaseriea.it/serie-a/news/il-sassuolo-di-d-aversa-debutta-contro-il-genoa) — 29 November, 15:00 Europe/Rome
- [Cagliari–Milan and Como–Juventus](https://www.legaseriea.it/serie-a/news/como-con-il-cagliari-per-rilanciarsi) — 30 November 20:45 and 29 November 20:45
- [Roma–Monza](https://www.legaseriea.it/serie-a/news/monza-fiorentina-la-12a-si-chiude-con-uno-scontro-salvezza) — 29 November, 18:00
- [Frosinone–Parma](https://www.legaseriea.it/serie-a/news/milan-con-il-frosinone-per-rimanere-in-scia-alle-prime) — 28 November, 15:00
- [Torino–Lazio](https://www.legaseriea.it/serie-a/news/napoli-e-torino-a-caccia-dei-tre-punti) — 28 November, 18:00
- [Venezia–Bologna](https://www.legaseriea.it/serie-a/news/juventus-con-il-venezia-all-ora-di-pranzo) — 27 November, 20:45
- [Lecce–Atalanta](https://www.legaseriea.it/serie-a/news/si-riparte-dalla-capolista-la-lazio-ospita-il-lecce) — 30 November, 18:30
- [Udinese–Fiorentina](https://www.legaseriea.it/serie-a/news/bologna-udinese-momenti-opposti) — 29 November, 12:30
- [Inter–Genoa](https://www.legaseriea.it/serie-a/news/l-inter-chiede-strada-all-atalanta) — 28 November, 20:45
- [Lega Serie A round-scheduling announcement](https://www.legaseriea.it/serie-a/news/anticipi-e-posticipi-fino-alla-fine-del-girone-di-andata)

Machine-readable overlay: `data/corrections/openfootball_serie_a_matchday13_2026-11-24.json`.

## Handling

OpenFootball football.json is CC0 and publicly accessible; private internal use is covered by the project rule. Schedule quality remains competition-specific. Exclude the seven Primeira Liga rows from affected features because their ordered pairings conflict with the official Matchday 12 schedule. Keep the two earlier Serie A date/clock conflict rows out of affected features until revalidated; the ten Matchday 13 rows now have a separate official schedule overlay. Nine Championship rows remain unverified: Watford–Blackburn on 25 November and eight Matchday 18 Saturday fixtures. The EFL Match Centre verifies the eight Tuesday fixtures; official Bolton and Burnley club pages verify two Wednesday fixtures. Do not alter raw source values, infer timezones for other rows, or convert `result_not_reported` into an authoritative scheduled status. This is a manual sample audit, not a full-season validation.

Machine-readable report: `diagnostics/openfootball_eight_competition_official_reconciliation_2026-11-23.json`.
