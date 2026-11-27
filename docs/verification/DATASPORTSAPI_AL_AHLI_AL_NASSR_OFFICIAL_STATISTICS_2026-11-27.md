# Al-Ahli 3–1 Al-Nassr — official match-statistics comparison

**Date:** 27 November 2026  
**Decision:** Pass for one fixture and four metric families only.

## Result

The retained DataSportsAPI response for Al-Ahli v Al-Nassr was compared with the Saudi Pro League's official match page.

| Metric | Official home | Provider home | Official away | Provider away | Result |
|---|---:|---:|---:|---:|---|
| Possession | 48% | 48% | 52% | 52% | Exact |
| Shots on goal | 7 | 7 | 4 | 4 | Exact |
| Fouls | 17 | 17 | 14 | 14 | Exact |
| Yellow cards | 6 | 6 | 4 | 4 | Exact |

**Scored result: 8/8 scalar values exact across four metric families.** No conflict was observed in the scored fields.

## Match and provenance

- Competition: Saudi Pro League
- Fixture: Al-Ahli v Al-Nassr
- Kick-off: 20 November 2026, 17:30 UTC
- DataSportsAPI event ID: `1085943`
- Provider final score in retained qualification record: 3–1
- Official source: [Saudi Pro League match page](https://www.spl.com.sa/en/match/ed04c47b2d9e4684b1a27de38775df5b/ahl-vs-nas)
- Provider raw response: `raw/fixture_statistics_1085943.raw`
- Provider request: `https://api.datasportsapi.com/v2/fixtures/1085943/statistics`
- Provider retrieved: `2026-11-27T07:13:41.750067Z`
- Raw-body SHA-256: `e594a639433747da52448b9e14b933fa545aecbc9241df683f17a6ff43212beb`
- Source artifact: [workflow run #45956895120](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45956895120), artifact `15178948035`
- Artifact ZIP SHA-256: `ab82c084cabbb1930b29e19f0c7481c6223fe60c7b3c0f2ab885357d0b3b7eba`

The official page snapshot exposed possession, expected goals, big chances, shots on goal, passing accuracy, fouls, yellow cards and red cards. Its exact publisher as-of timestamp was not exposed.

## Excluded fields — not scored

- **Expected goals:** official 2.22–2.46; provider 2.21–2.41. The methodologies are not established as equivalent, so this is neither an exact match nor a scored conflict.
- **Big chances:** official and provider both display 2–5, but the source definitions are not documented sufficiently to establish semantic equivalence. Retained as an unscored candidate.
- **Passing accuracy:** the official page shows 79%–83%; the provider response supplies accurate-pass and total-pass counts. The official denominator/counting definition is not exposed, so derived provider ratios are not compared.
- **Total shots, corners and saves:** provider values exist, but the official page snapshot did not expose matching fields.
- **Red cards:** the official page displays 0–0, but no corresponding provider metric was present in this response.

## Interpretation

This adds one fixture and one competition (Saudi Pro League) to the retained official field-level comparison set. It does not establish provider-wide accuracy, upstream independence or feature readiness. The official page is an official competition source, but the publisher's exact statistics timestamp is unavailable.

No raw provider values were changed. No missing values were imputed. No canonical ingestion, feature activation, training, scoring or prediction was performed.

Machine-readable evidence: `data/verification/datasportsapi_al_ahli_al_nassr_official_statistics_2026-11-27.json`.
