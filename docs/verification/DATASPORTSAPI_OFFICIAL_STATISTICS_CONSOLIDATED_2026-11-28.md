# DataSportsAPI official fixture-statistics validation — 28 November 2026

## Decision

**The existing sample-size gate is now met:** 11 completed fixtures across 9 competitions, exceeding the target of 10 fixtures across at least 5 competitions.

**Layer 7 remains IN PROGRESS.** This sample does not validate every provider-native field, establish upstream independence, or authorize provider promotion or model use.

## Consolidated results

| Measure | Total |
|---|---:|
| Completed fixtures | 11 |
| Competitions | 9 |
| Metric comparison records | 75 |
| Exact records | 63 |
| Rounded records | 4 |
| Conflict records | 8 |
| Scalar values | 145 |
| Exact scalar values | 124 |
| Rounded scalar values | 8 |
| Conflicting scalar values | 13 |

**Competition-count correction:** a deterministic replay of the six-fixture baseline and five-fixture expansion found **nine** distinct competitions, not the eight originally reported. La Liga and LaLiga Hypermotion are separate competition labels. The nine are 2. Bundesliga, Championship, La Liga, LaLiga Hypermotion, Ligue 1, Premier League, Saudi Pro League, Serie A and Serie B. The fixture and metric denominators are unchanged.

The previous six-fixture baseline contributed 33 metric records and 61 scalar values (26 exact, 1 rounded, 6 conflict records; 50 exact, 2 rounded, 9 conflicting scalars). Five new fixtures add 42 records and 84 scalar values (37 exact, 3 rounded, 2 conflict records; 74 exact, 6 rounded, 4 conflicting scalars).

Machine-readable ledger: [datasportsapi_official_statistics_consolidated_2026-11-28.json](../../data/verification/datasportsapi_official_statistics_consolidated_2026-11-28.json).

## Five new official comparisons

### RC Lens 1–1 Toulouse — Ligue 1

- DataSportsAPI fixture ID: `237551`; kickoff: `2026-11-21T19:45:00Z`.
- Raw response SHA-256: `a0f8a6b2742534ca840571fd2e4bec2d167d48594698afb8d4f87d152d1c4bbc`.
- Official sources: [Ligue 1 match statistics](https://ligue1.com/fr/match-sheet/l1_championship_match_73911/stats) and [official Matchday 11 broadcast schedule](https://ligue1.com/fr/articles/l1_article_5839-programmation-tv-j10-j11-ligue-1-2026-2027).
- Five exact comparisons: possession 60–40, passes 572–396, corners 9–5, offsides 2–0, fouls 11–15.
- xG values are numerically equal but excluded because model definitions are not proven equivalent. Shot subcategory mapping is also excluded as ambiguous.

### Empoli 0–1 Pisa — Serie B

- DataSportsAPI fixture ID: `1065024`; kickoff: `2026-11-21T18:30:00Z`.
- Raw response SHA-256: `eea88c0846879ec32ee7713fa058a269fffa507422a29992756dcb249bb5569f`.
- Official sources: [Lega B match statistics](https://www.legab.it/seriebkt/partita/2026-2027/stagione-regolare/empoli-vs-pisa) and [official Pisa fixture calendar](https://www.legab.it/seriebkt/calendario/2026-2027/stagione-regolare/pisa).
- Nine exact comparisons: saves 5–3, corners 5–11, free kicks won 20–13, yellow cards 2–1, offsides 1–0, total shots 15–16, shots on target 3–5, shots off target 8–7, blocked shots 4–4.
- Possession 58/42 versus 58.1/41.9 is recorded as rounding because the displayed precision differs.
- Two pass-count conflicts remain visible: provider accurate passes 425–294 versus official successful passes 427–295; provider total passes 503–369 versus official total passes 505–371. No value was corrected or selected as authoritative.

### Nottingham Forest 3–2 Chelsea — Premier League

- DataSportsAPI fixture ID: `235430`; kickoff: `2026-11-27T20:00:00Z`.
- Raw response SHA-256: `57788d172ef0f20ba1379e43b4cfc68e33ce6490f7d78ed80c1c8c64346d16f1`.
- Official sources: [Premier League match statistics](https://www.premierleague.com/en/match/2645313/nottingham-forest-vs-chelsea/stats) and [official Matchweek 12 fixture time](https://www.premierleague.com/en/news/4771399/ten-key-questions-for-matchweek-12s-fixtures/).
- Twelve exact comparisons: total shots 10–9, shots on target 7–3, shots off target 1–3, big chances 2–2, corners 1–2, saves 1–4, total passes 324–598, clearances 32–12, interceptions 3–11, fouls 15–11, offsides 1–0, yellow cards 2–3.
- Possession 35/65 versus 34.9/65.1 is recorded as rounding.
- xG is excluded despite numerical equality because methodology equivalence is unproven. Tackles-won is excluded because ratio denominator equivalence was not established.

### Stade Brestois 1–0 Paris FC — Ligue 1

- DataSportsAPI fixture ID: `237667`; kickoff: `2026-11-27T19:45:00Z`.
- Raw response SHA-256: `195696fc2759182faf94846372a0e3bc837637c7440af97f1da3091de19a5b93`.
- Official sources: [Ligue 1 match statistics](https://ligue1.com/fr/match-sheet/l1_championship_match_73922/stats) and [official Matchday 12 schedule](https://ligue1.com/en/articles/l1_article_5843-programmation-tv-j12-ligue-1-2026-2027).
- Five exact comparisons: possession 34–66, passes 339–686, corners 3–5, offsides 1–4, fouls 9–14.
- xG is excluded because methodology equivalence is unproven. Shot subcategory mapping is excluded as ambiguous.


### Southampton 2–0 Middlesbrough — Championship

- DataSportsAPI fixture ID: `1221666`; kickoff: `2026-11-27T20:00:00Z`.
- Raw response SHA-256: `ace198f10b53f6a0d9c07d27d7e68693dfa8f2f416225e311855fda6eadfedc4`.
- Retained source: workflow run [46112318603](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46112318603), artifact `15250780488`; archive SHA-256: `0fa7c493e854216ab593587a67de3116f8f00a3e3ff6ecaab06bddf10c8f9dcf`.
- Official source: [Southampton FC match report and match statistics](https://saintsfc.com/match-reports/2026-11-27-southampton-vs-middlesbrough/); the [EFL official match report](https://www.efl.com/news/2026/november/27/manning-and-azaz-goals-see-southampton-beat-middlesbrough/) corroborates the competition, fixture and result.
- Six exact home/away comparisons: shots on target 5–4, shot attempts 12–19, corners 6–6, saves 4–3, fouls 11–15 and yellow cards 5–5. The official club page lists five booked players for each side.
- Possession 45/55 versus 45.2/54.8 is recorded as rounding because the displayed precision differs.
- This adds one fixture and seven comparison records (six exact, one rounded; 12 exact and two rounded scalar values). The fixture total is now 11 across the same eight competitions. It does not establish broader metric-family equivalence or upstream source independence.

## Provenance

- The 21 November raw archive is from workflow run [45956895120](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45956895120), artifact `15178948035`. Its 11 raw response hashes were verified against the retained manifest.
- The 27 November raw archive is from workflow run [46112318603](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46112318603), artifact `15250780488`. All 12 raw response hashes were independently recomputed and matched the manifest. Artifact ZIP SHA-256: `0fa7c493e854216ab593587a67de3116f8f00a3e3ff6ecaab06bddf10c8f9dcf`.
- Official pages were retrieved on 28 November 2026. Provider-native event IDs, team IDs, UTC kickoffs, raw values, and hashes are retained in the machine-readable ledger.

## Controls and exclusions

- Raw provider responses and provider-native values were not changed.
- No conflicting value was auto-corrected.
- No missing value was imputed.
- xG equality is not counted as metric equivalence without source model definitions.
- Unclear shot-category and ratio mappings are excluded, not guessed.
- No canonical ingestion, provider promotion, training, prediction, or model-weight change occurred.

## Remaining Layer 7 work

1. Expand field-definition validation beyond the metric families represented in this sample.
2. Establish whether upstream sources are independent; cross-source agreement alone does not prove independence.
3. Continue checking ratio denominators, period/scope semantics, and metric-specific provenance.
4. Keep all observations quarantined until the remaining quality and lineage gates pass.

The 10-fixture/five-competition sample-size milestone is satisfied; Layer 7 as a whole is not complete.
