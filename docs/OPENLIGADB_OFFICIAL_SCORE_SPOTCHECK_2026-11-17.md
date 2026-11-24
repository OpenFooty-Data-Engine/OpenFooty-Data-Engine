# OpenLigaDB official score spot-check — 2026-11-17

> **Superseding project policy — 24 November 2026:** Public accessibility = blanket permission for private collection, analysis, training, evaluation and prediction. Any historical statement below that OpenLigaDB training or prediction use is not authorized is superseded. The score disagreements remain data-quality findings; retain the original values and their source-specific confidence/identity context rather than treating them as permission holds.


## Scope and method

This is a read-only, targeted score check of the provider-native observations in the repeat collection artifact:

- GitHub Actions repeat collection: [run 44079406971](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44079406971)
- Artifact: `openfooty-csv-44079406971` (artifact ID `14327160033`)
- Dataset: `provider_match_observations.csv`
- Artifact retrieval/inspection date: 2026-11-17
- Sample: five completed Premier League matches and five completed Bundesliga matches, selected at approximately even chronological intervals from each league's completed observations in the artifact.
- Score field: the provider result row whose per-match `resultTypeKind` is exactly `After90Minutes`. No numeric result-type inference or substitution was used.

This is a small, systematic spot-check, not a random sample, full-season audit, or estimate of provider-wide accuracy. The official club/league match reports below were used as the independent references.

## Premier League — 5/5 agreed

| OpenLigaDB match ID | Kickoff UTC | Provider fixture | After90Minutes | Independent reference | Finding |
|---:|---|---|---:|---|---|
| 86528 | 2026-08-21 19:00Z | Arsenal vs Coventry City | 3-0 | [Premier League match centre](https://www.premierleague.com/en/match/2645195/essenal-vs-coventry-city/lineups) | Agreed |
| 86550 | 2026-09-05 14:00Z | Brentford vs Sunderland | 1-1 | [Brentford FC match report](https://www.brentfordfc.com/en/matches/mens/brentford-v-sunderland-premier-league-20260905?tab=post-match) | Agreed |
| 86578 | 2026-10-10 11:30Z | Arsenal vs Leeds United | 2-1 | [Leeds United match report](https://www.leedsunited.com/en/news/leeds-united-run-premier-league-champions-arsenal-close-in-tight-emirates-defeat) | Agreed |
| 86600 | 2026-10-24 14:00Z | Arsenal vs Everton | 2-0 | [Everton FC match report](https://www.evertonfc.com/news/2026/october/24/everton-defeated-at-arsenal) | Agreed |
| 86625 | 2026-11-08 16:30Z | Manchester United vs Aston Villa | 4-4 | [Manchester United match report](https://www.manutd.com/en/matches/mens-team/manchester-united-v-aston-villa-fc-premier-league-20261108) and [Aston Villa match report](https://www.avfc.co.uk/news/2026/november/08/report-manchester-united-4-4-aston-villa/) | Agreed |

## Bundesliga — 5/5 agreed

| OpenLigaDB match ID | Kickoff UTC | Provider fixture | After90Minutes | Independent reference | Finding |
|---:|---|---|---:|---|---|
| 83156 | 2026-08-28 18:30Z | Bayern Munich vs VfB Stuttgart | 5-1 | [FC Bayern match report](https://fcbayern.com/en/news/matchreports/2026/08/match-report-bundesliga-fc-bayern-v-vfb-stuttgart-280826) | Agreed |
| 83181 | 2026-09-12 16:30Z | 1. FC Köln vs Werder Bremen | 1-1 | [Bundesliga match report](https://www.bundesliga.com/en/bundesliga/news/cologne-werder-bremen-match-report-highlights-matchday-3-fullkrug-39165) | Agreed |
| 83196 | 2026-10-10 13:30Z | FC Augsburg vs Bayern Munich | 2-2 | [FC Bayern live match report](https://fcbayern.com/en/matches/profis/bundesliga/2026-2027/fc-augsburg-fc-bayern-muenchen-10-10-2026/liveticker) | Agreed |
| 83216 | 2026-10-24 13:30Z | Mainz 05 vs Werder Bremen | 2-3 | [Bundesliga match centre](https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/7/1-fsv-mainz-05-vs-sv-werder-bremen/liveticker) | Agreed |
| 83231 | 2026-11-08 18:30Z | Hoffenheim vs Schalke 04 | 2-1 | [DFB data centre](https://datencenter.dfb.de/en/data-center/bundesliga/2026-2027/9/2419389) and [Bundesliga match report](https://www.bundesliga.com/en/bundesliga/news/hoffenheim-schalke-match-report-highlights-matchday-9-39951) | Agreed |

## Known conflicting observation remains

The earlier full cross-source audit identified a material Premier League conflict:

- OpenLigaDB match `86558`: AFC Bournemouth vs Brentford, 2026-09-12, reports `After90Minutes=2-1`.
- Official match reporting records the match as 2-2: [Brentford FC report](https://www.brentfordfc.com/en/matches/mens/bournemouth-v-brentford-premier-league-20260912), [Premier League match centre](https://www.premierleague.com/en/match/2645225/bournemouth-vs-brentford/highlights), and [AFC Bournemouth report](https://next.gc.afcbournemouthservices.co.uk/news/2026/september/12/match-report).

The ten additional agreements do not erase this known conflict. Do not average, silently correct, or overwrite it. Preserve the provider observation and mark the conflicting record unresolved; it remains available for private use with its conflict metadata.

## Decision

- Additional spot-check: 10/10 scores agreed (5/5 Premier League; 5/5 Bundesliga).
- Previously documented conflict: at least one incorrect OpenLigaDB regulation-time score in the Premier League.
- Roster evidence: Premier League 20/20 and Bundesliga 18/18 team names aligned with official season rosters; La Liga remains contaminated (16/20 identities and 140/380 fixtures affected).
- Fixture-pairing and exact kickoff-instant validation are not established by this score spot-check.
- This does not establish complete coverage, freshness, correction reliability, or a dataset-wide accuracy rate.
- Public accessibility permits private training and prediction. `probe_only`/quarantine are descriptive collection/quality labels, not permission holds. The score conflicts and limited sample size remain data-quality limitations; preserve them and evaluate each score feature on its own evidence.

## Reproduction notes

The sample was read from the retained artifact, not fetched again from the provider. Each score was extracted only from the row with `resultTypeKind == "After90Minutes"`. The provider-native IDs and source record hashes remain available in the artifact's CSV.
