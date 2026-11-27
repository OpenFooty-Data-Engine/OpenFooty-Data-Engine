# Official fixture review expansion 4 — 27 November 2026

## Decision

<badge>PASS — official fixture context only</badge>

The 27 November scheduled run produced 81 manual-review candidate-pair rows. The 56 pairs already present together in the official fixture register represented 39 fixture contexts. The remaining 25 pair rows were independently checked against official competition schedules and all 25 passed exact ordered-team and UTC-kickoff checks.

Across the run, the 81 candidate-pair rows cover **64 distinct event contexts**. This closes the run's manual-review evidence gate; it does not create team links or canonical IDs.

## Newly corroborated candidate pairs

| Competition | Official fixture | Kickoff UTC | Provider event IDs |
|---|---|---|---|
| 2. Bundesliga | SG Dynamo Dresden – FC St. Pauli | 28 Nov 12:00 | DataSportsAPI 1221776; Highlightly 1341388683 |
| 2. Bundesliga | Hertha BSC – Karlsruher SC | 28 Nov 12:00 | DataSportsAPI 1221777; Highlightly 1341386130 |
| 2. Bundesliga | Holstein Kiel – 1. FC Kaiserslautern | 28 Nov 12:00 | DataSportsAPI 1221778; Highlightly 1341386981 |
| Bundesliga | TSG Hoffenheim – FC Augsburg | 29 Nov 16:30 | Highlightly 1340523216; football-data.org 565871 |
| Bundesliga | Borussia Dortmund – Bayer 04 Leverkusen | 29 Nov 18:30 | Highlightly 1340521514; football-data.org 565872 |
| Eredivisie | ADO Den Haag – FC Utrecht | 29 Nov 11:15 | Highlightly 1320952769; football-data.org 558827 |
| Eredivisie | Fortuna Sittard – sc Heerenveen | 29 Nov 13:30 | Highlightly 1320957875; football-data.org 558821 |
| La Liga | Valencia CF – CA Osasuna | 29 Nov 13:00 | Highlightly 1336472456; football-data.org 564761 |
| La Liga | RC Deportivo – FC Barcelona | 29 Nov 15:15 | Highlightly 1336466499; football-data.org 564766 |
| La Liga | Celta – Villarreal CF | 29 Nov 17:30 | Highlightly 1336465648; football-data.org 564758 |
| La Liga | Real Sociedad – Sevilla FC | 29 Nov 20:00 | Highlightly 1336471605; football-data.org 564764 |
| La Liga | FC Barcelona – Atlético de Madrid | 2 Dec 20:30 | Highlightly 1336543089; football-data.org 564857 |
| Premier League | Everton – Liverpool | 29 Nov 12:00 | Highlightly 1325416264; football-data.org 560656 |
| Premier League | Fulham – AFC Bournemouth | 29 Nov 14:05 | Highlightly 1325417115; football-data.org 560657 |
| Premier League | Crystal Palace – Hull City | 29 Nov 14:05 | Highlightly 1325415413; football-data.org 560661 |
| Premier League | Arsenal – Manchester City | 29 Nov 16:30 | Highlightly 1325413711; football-data.org 560654 |
| Premier League | Liverpool – Sunderland | 2 Dec 19:30 | Highlightly 1325427327; football-data.org 560663 |
| Premier League | Hull City – Nottingham Forest | 2 Dec 19:30 | Highlightly 1325426476; football-data.org 560664 |
| Premier League | Chelsea – Crystal Palace | 2 Dec 19:30 | Highlightly 1325424774; football-data.org 560665 |
| Premier League | Newcastle United – Manchester United | 2 Dec 20:15 | Highlightly 1325429029; football-data.org 560670 |
| Premier League | Brentford – Arsenal | 2 Dec 20:15 | Highlightly 1325423923; football-data.org 560667 |
| Premier League | Aston Villa – Everton | 2 Dec 20:15 | Highlightly 1325422221; football-data.org 560666 |
| Segunda División | UD Las Palmas – FC Andorra | 28 Nov 13:00 | DataSportsAPI 1221732; Highlightly 1336106526 |
| Serie A | AS Roma – AC Monza | 29 Nov 17:00 | Highlightly 1319226941; football-data.org 558512 |
| Serie A | Cagliari Calcio – AC Milan | 30 Nov 19:45 | Highlightly 1319227792; football-data.org 558510 |

All listed kickoff values are UTC. Official source schedules were published in the competition's local timezone and converted using the named zone. The DFL fixture export also publishes UTC values.

## Official evidence

- **2. Bundesliga:** [DFL/Bundesliga Matchday 13](https://www.bundesliga.com/en/2bundesliga/news/second-division-matchday-13-highlights-heidenheim-nuremberg-hertha-berlin-40129), Europe/Berlin.
- **Bundesliga:** [DFL official fixture export](https://products.bundesliga.com/fixtures), Europe/Berlin; includes local CET and UTC kickoff columns.
- **Eredivisie:** [KNVB official programme](https://www.knvb.nl/competities/eredivisie/programma), Europe/Amsterdam.
- **La Liga:** [LALIGA official results/schedule](https://www.laliga.com/es-EG/laliga-easports/resultados), Europe/Madrid; [Barcelona–Atlético official match page](https://www.laliga.com/en-ES/match/temporada-2026-2027-laliga-ea-sports-fc-barcelona-atletico-de-madrid-23).
- **Premier League:** [official 2026/27 fixtures](https://www.premierleague.com/en/news/4675097/all-380-fixtures-for-2026-27) and [December fixture amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-premier-league-matches-in-december), Europe/London.
- **Segunda División:** [LALIGA official Las Palmas–Andorra match page](https://www.laliga.com/en-GB/match/temporada-2026-2027-laliga-hypermotion-ud-las-palmas-fc-andorra-16), Europe/Madrid.
- **Serie A:** [Lega Serie A Matchday 13 referee appointments](https://www.legaseriea.it/serie-a/news/le-designazioni-arbitrali-della-13a), Europe/Rome.

## Provenance and safeguards

- Source artifact: [scheduled run #45939359065](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45939359065), artifact ID `15172465291`, SHA-256 `7682feaebd0404eff008c8803f7dd73643a18dfb2b6fa292bbb74729fd914bb9`.
- The artifact retains provider-native event/team IDs, source URLs, retrieval timestamps, response hashes and raw-record hashes for the 50 observations in this addendum.
- This audit verifies fixture identity and kickoff only. It does not validate results, provider-wide accuracy, upstream independence, or rights for collection, retention, redistribution, training or prediction.
- Provider observations remain quarantined. No raw observation was changed, no automatic link or canonical ID was created, and no source was promoted.
