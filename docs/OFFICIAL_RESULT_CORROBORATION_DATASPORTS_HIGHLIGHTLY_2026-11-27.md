# Official completed-result corroboration audit — DataSportsAPI and Highlightly — 27 November 2026

## Result

**PASS for the stratified official-final-score sample only.** Thirty completed fixtures across six target competitions were independently compared with official competition results. Each fixture has one DataSportsAPI and one Highlightly observation; all 60 provider observations match the official home/away score orientation.

| Measure | Result |
|---|---:|
| Unique official results checked | 30 |
| Target competitions | 6 |
| Provider observations | 60 |
| DataSportsAPI observations | 30 |
| Highlightly observations | 30 |
| Explicit finished lifecycle observations | 60 / 60 |
| Raw response provenance | 60 / 60 |
| Score conflicts | 0 |

## Results checked

| Competition | Date | Official home | Score | Official away |
|---|---|---|---:|---|
| Premier League | 2026-11-21 | Manchester City | 1–1 | Fulham |
| Premier League | 2026-11-21 | Bournemouth | 2–0 | Nottingham Forest |
| Premier League | 2026-11-21 | Aston Villa | 0–0 | Sunderland |
| Premier League | 2026-11-21 | Chelsea | 1–4 | Leeds |
| Premier League | 2026-11-21 | Coventry | 3–2 | Crystal Palace |
| Premier League | 2026-11-21 | Newcastle United | 2–2 | Arsenal |
| Bundesliga | 2026-11-20 | Bayern | 1–1 | Köln |
| Bundesliga | 2026-11-21 | Elversberg | 0–1 | Freiburg |
| Bundesliga | 2026-11-21 | Gladbach | 0–1 | Dortmund |
| Bundesliga | 2026-11-21 | Union Berlin | 1–5 | Leipzig |
| Bundesliga | 2026-11-21 | Frankfurt | 1–0 | Hoffenheim |
| Bundesliga | 2026-11-21 | Leverkusen | 4–0 | Paderborn |
| 2. Bundesliga | 2026-11-20 | Bielefeld | 1–2 | Magdeburg |
| 2. Bundesliga | 2026-11-20 | Darmstadt | 3–1 | Heidenheim |
| 2. Bundesliga | 2026-11-21 | Nürnberg | 1–2 | Braunschweig |
| 2. Bundesliga | 2026-11-21 | Hannover | 2–1 | Fürth |
| 2. Bundesliga | 2026-11-21 | Wolfsburg | 3–0 | Holstein Kiel |
| 2. Bundesliga | 2026-11-21 | St. Pauli | 2–0 | Bochum |
| Ligue 1 | 2026-11-20 | Troyes | 3–1 | Le Havre |
| Ligue 1 | 2026-11-21 | Nice | 2–3 | Paris Saint-Germain |
| Ligue 1 | 2026-11-21 | Lens | 1–1 | Toulouse |
| Ligue 1 | 2026-11-21 | Lille | 0–1 | Lyon |
| Ligue 1 | 2026-11-21 | Monaco | 1–1 | Auxerre |
| Ligue 1 | 2026-11-21 | Strasbourg | 0–1 | Brest |
| Serie A | 2026-11-21 | Como | 2–0 | Cagliari |
| Serie A | 2026-11-21 | Lazio | 3–0 | Lecce |
| Serie A | 2026-11-21 | Parma | 1–5 | Roma |
| Serie A | 2026-11-21 | Napoli | 1–0 | Torino |
| La Liga | 2026-11-20 | Athletic Club | 0–1 | Espanyol |
| La Liga | 2026-11-21 | Real Madrid | 2–1 | Celta |

## Official sources

- **Premier League:** [Matchweek 11 Saturday results](https://www.premierleague.com/en/matchweek/2026_11/blog/saturday?tab=reporting)
- **Bundesliga:** [Official Matchday 10 results](https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/10)
- **2. Bundesliga:** [Official Matchday 12 results](https://www.bundesliga.com/es/2bundesliga/partidos/2026-2027/12)
- **Ligue 1:** [Official Matchday 11 recap](https://ligue1.com/en/articles/l1_article_6097-md-11-the-standout-stats)
- **Serie A:** [Lega Serie A results and highlights](https://en.legaseriea.it/serie-a)
- **La Liga:** [Official Matchday 13 results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-13)

## Method and provenance

1. Selected 30 recent completed fixtures from the 27 November scheduled qualification artifact, spanning six target competitions.
2. Matched exact competition, date, ordered home/away teams and kickoff instant in both provider records.
3. Required DataSportsAPI lifecycle `finished` and Highlightly lifecycle description `Finished`; score presence alone was not treated as completion.
4. Compared home and away scores independently with the official source, without side swapping or fuzzy matching.
5. Preserved each selected provider observation’s native event/team/competition/season IDs, lifecycle evidence, raw response filename, request URL, UTC retrieval time and SHA-256 hash.

Machine-readable evidence: [`data/verification/official_result_audit_datasports_highlightly_2026-11-27.json`](../data/verification/official_result_audit_datasports_highlightly_2026-11-27.json).

## Interpretation and limits

- This is a 30-result stratified sample across six competitions, not a full audit of all completed observations or all 20 target competitions.
- The sample independently validates selected DataSportsAPI and Highlightly scores against official competition sources; it does not establish upstream data independence.
- The sampled recent capture is incomplete by date: DataSportsAPI pages cover only 20–21 November and Highlightly pages cover only 20–22 November, with pagination gaps explicitly reported.
- Raw provider rows remain unchanged and quarantined. No canonical IDs, reusable aliases, source promotion, training, model activation or prediction readiness is authorized.
