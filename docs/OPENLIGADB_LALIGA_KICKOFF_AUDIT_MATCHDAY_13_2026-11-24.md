# La Liga Matchday 13 kickoff verification — 24 November 2026

## Result

Six previously schedule-only clean-pairing OpenLigaDB observations from Matchday 13 have now been checked against LALIGA's published completed-results page. All six provider UTC timestamps exactly match the official English-GB displayed kickoff times interpreted as GMT (UTC+00:00).

- Provider source artifact: Actions run #44079406971, artifact #14327160033.
- Original `provider_match_observations.csv` SHA-256: `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`.
- New row-level CSV SHA-256: `bb317af24a8cf0e5d0f69e026e1222922811ac25957b49d55e1cbea35712a999`.
- Official English-GB results page: https://www.laliga.com/en-GB/laliga-easports/results
- Official Spanish results page: https://www.laliga.com/en-ES/laliga-easports/results

The English-GB page shows 13:00, 15:15, 17:30 and 20:00 for the relevant fixtures. The Spanish page shows the corresponding times one hour later (14:00, 16:15, 18:30 and 21:00), consistent with Spain's CET UTC+01:00 and UK GMT UTC+00:00 on 20–23 November 2026. No timezone was inferred from provider values; the locale comparison is explicit.

## Six exact matches

| OpenLigaDB ID | Fixture | Provider UTC | Official UTC | Result |
|---:|---|---|---|---|
| 85455 | Deportivo Alavés – RC Deportivo | 2026-11-21 13:00Z | 2026-11-21 13:00Z | 3–1 |
| 85462 | Rayo Vallecano – Valencia CF | 2026-11-21 15:15Z | 2026-11-21 15:15Z | 0–1 |
| 85464 | Sevilla FC – Real Betis | 2026-11-21 17:30Z | 2026-11-21 17:30Z | 1–1 |
| 85463 | Real Madrid – Celta | 2026-11-21 20:00Z | 2026-11-21 20:00Z | 2–1 |
| 85461 | R. Racing Club – Real Sociedad | 2026-11-22 15:15Z | 2026-11-22 15:15Z | 3–2 |
| 85459 | Levante UD – Elche CF | 2026-11-23 20:00Z | 2026-11-23 20:00Z | 1–1 |

## Updated 240-row evidence classification

- 83/240 exact provider kickoff matches (77 previous + these six).
- 10/240 official kickoff times established but provider timestamps mismatch (six Matchday 14, four Matchday 15).
- 147/240 have no kickoff evidence in the reviewed evidence set.
- 0 remain schedule-only from the prior six-row Matchday 13 tranche; all six are now completed and exact.

This does not complete Issue #88. The ten known provider mismatches require correction annotations/evidence outcomes, and 147 rows still lack explicit kickoff evidence. The ten mismatches are not overwritten. The 140 out-of-roster rows remain outside the 240-row La Liga-specific cohort.

## Limits

The official results page provides the published kickoff time and completed result, not a second-level stadium whistle timestamp. This audit verifies the competition's official kickoff instant as represented in its completed match listing. It does not rewrite the immutable provider artifact or infer any missing values.
