# Official completed-result corroboration audit — 26 November 2026

## Result

**PASS for the stratified official-final-score sample only.** Thirty completed fixtures were checked against official competition or league results pages across five target competitions, six per competition. All 30 official scores exactly match the retained football-data.org observations.

| Measure | Result |
|---|---:|
| Unique results checked | 30 |
| Target competitions | 5 |
| Results per competition | 6 |
| Provider observations | 30 |
| Provider | football-data.org |
| Observations with raw response provenance | 30 / 30 |
| Score conflicts | 0 |
| Automatic fuzzy links | 0 |

## Results checked

### Premier League

Official source: [Premier League results](https://www.premierleague.com/).

| Match | Official score | Date |
|---|---:|---:|
| Brentford v Everton | 4–0 | 23 Nov |
| Liverpool v Manchester United | 4–0 | 22 Nov |
| Hull City v Brighton & Hove Albion | 2–0 | 22 Nov |
| Newcastle United v Arsenal | 2–2 | 21 Nov |
| Coventry City v Crystal Palace | 3–2 | 21 Nov |
| Chelsea v Leeds United | 1–4 | 21 Nov |

### Bundesliga

Official source: [Bundesliga Matchday 10](https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/10).

| Match | Official score | Date |
|---|---:|---:|
| SV Werder Bremen v Hamburger SV | 4–0 | 22 Nov |
| FC Augsburg v 1. FSV Mainz 05 | 3–1 | 22 Nov |
| FC Schalke 04 v VfB Stuttgart | 0–0 | 21 Nov |
| Eintracht Frankfurt v TSG Hoffenheim | 1–0 | 21 Nov |
| Bayer 04 Leverkusen v SC Paderborn 07 | 4–0 | 21 Nov |
| Borussia Mönchengladbach v Borussia Dortmund | 0–1 | 21 Nov |

### Serie A

Official sources: [Lega Serie A](https://en.legaseriea.it/serie-a) and [Monza results](https://en.legaseriea.it/team/monza).

| Match | Official score | Date |
|---|---:|---:|
| Monza v Fiorentina | 3–0 | 23 Nov |
| Atalanta v Inter | 4–4 | 22 Nov |
| Milan v Frosinone | 5–1 | 22 Nov |
| Bologna v Udinese | 1–1 | 22 Nov |
| Sassuolo v Genoa | 0–2 | 22 Nov |
| Juventus v Venezia | 4–0 | 22 Nov |

### La Liga

Official source: [LALIGA Matchday 13 results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-13).

| Match | Official score | Date |
|---|---:|---:|
| Levante UD v Elche CF | 1–1 | 23 Nov |
| Getafe CF v Atlético de Madrid | 0–3 | 22 Nov |
| CA Osasuna v Málaga CF | 1–0 | 22 Nov |
| Real Racing Club v Real Sociedad | 3–2 | 22 Nov |
| FC Barcelona v Villarreal CF | 3–2 | 22 Nov |
| Real Madrid v Celta | 2–1 | 21 Nov |

### Championship

Official source: [EFL match report](https://www.efl.com/news/2026/november/24/lankshear-winner-keeps-middlesbrough-top-as-wolves-move-into-second/).

| Match | Official score | Date |
|---|---:|---:|
| Wolverhampton Wanderers v Derby County | 3–0 | 24 Nov |
| Cardiff City v Preston North End | 0–4 | 24 Nov |
| Bristol City v Wrexham | 1–1 | 24 Nov |
| Portsmouth v West Ham United | 1–0 | 24 Nov |
| Charlton Athletic v Lincoln City | 4–0 | 24 Nov |
| Middlesbrough v Swansea City | 2–1 | 24 Nov |

## Method and provenance

1. Selected six recent completed fixtures from each of five competitions in the retained 26 November qualification snapshot.
2. Required exact target competition, ordered home/away identity after event-level spelling review, and exact score orientation.
3. Matched each selected observation to the raw football-data.org response, preserving the raw response filename, request URL, retrieval timestamp and SHA-256 hash.
4. Compared home and away goals independently with the official result. No score tolerance, side swapping or automatic fuzzy linking was used.

The source response was captured in [GitHub Actions run #45877780398](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45877780398), artifact ID `15145726727`.

## Interpretation and limits

- This is a 30-result stratified sample, not a full audit of all completed observations or all 20 target competitions.
- The sample contains football-data.org observations only. It does not qualify historical-result accuracy for DataSportsAPI or Highlightly.
- Official final-score agreement validates these selected scores and event contexts only; it does not establish upstream data independence.
- Raw provider rows remain unchanged and quarantined. No canonical IDs, reusable aliases, source promotion, training, model activation or prediction readiness is authorized.

Machine-readable evidence: [`data/verification/official_result_audit_2026-11-26.json`](../data/verification/official_result_audit_2026-11-26.json).
