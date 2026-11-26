# Football Charts official schedule reconciliation

- Official sample: 47 fixtures
- Exact pairing/date matches: 44
- Missing from Football Charts snapshot: 3
- Pairing match rate: 93.6%
- Exact kickoff matches among matched rows: 44/44
- Kickoff conflicts: 0
- Time semantics: **SAMPLE_CONFIRMED_UTC**
- Qualification: **CANDIDATE_ONLY**

## Competition breakdown

| Competition | Official | Matched | Missing | Kickoff matches |
|---|---:|---:|---:|---:|
| de-bundesliga | 9 | 8 | 1 | 8 |
| eng-premier-league | 10 | 10 | 0 | 10 |
| esp-la-liga | 10 | 9 | 1 | 9 |
| fr-ligue-1 | 9 | 9 | 0 | 9 |
| pt-primeira-liga | 9 | 8 | 1 | 8 |

## Missing official fixtures

- de-bundesliga: 2026-11-28 — 1. FC Köln vs SV 07 Elversberg
- pt-primeira-liga: 2026-11-28 — Vitória SC vs Estrela Amadora
- esp-la-liga: 2026-11-29 — RC Deportivo vs FC Barcelona

## Explicit team aliases used

- Académico -> academico viseu (1 row(s))
- Athletic Club -> ath bilbao (1 row(s))
- Atlético de Madrid -> atl madrid (1 row(s))
- Borussia Dortmund -> dortmund (1 row(s))
- Borussia Mönchengladbach -> monchengladbach (1 row(s))
- Celta -> celta vigo (1 row(s))
- Deportivo Alavés -> alaves (1 row(s))
- Estac Troyes -> troyes (1 row(s))
- Estoril Praia -> estoril (1 row(s))
- FC Bayern München -> bayern (1 row(s))
- Hamburger SV -> hamburg (1 row(s))
- Havre Athletic Club -> le havre (1 row(s))
- Man City -> manchester city (1 row(s))
- Man Utd -> manchester utd (1 row(s))
- Nott'm Forest -> nottingham (1 row(s))
- Olympique Lyonnais -> lyon (1 row(s))
- Olympique de Marseille -> marseille (1 row(s))
- Paris Saint-Germain -> psg (1 row(s))
- R. Racing Club -> racing santander (1 row(s))
- RC Strasbourg Alsace -> strasbourg (1 row(s))
- RCD Espanyol de Barcelona -> espanyol (1 row(s))
- Real Betis -> betis (1 row(s))
- Spurs -> tottenham (1 row(s))
- Stade Brestois 29 -> brest (1 row(s))
- Stade Rennais FC -> rennes (1 row(s))

## Qualification boundary

- This is a bounded official schedule cross-check, not full 15-league coverage validation.
- The API's own model probabilities are excluded.
- No canonical ingestion, training, feature promotion or prediction is enabled.
- The free API tier is personal/research only and is not approved for public-app use.
