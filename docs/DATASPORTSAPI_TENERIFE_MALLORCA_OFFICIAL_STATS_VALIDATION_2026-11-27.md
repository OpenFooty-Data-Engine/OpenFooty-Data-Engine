# DataSportsAPI official match-statistics comparison — Tenerife vs Mallorca

## Outcome

A bounded comparison was completed for CD Tenerife 0–0 RCD Mallorca (LALIGA HYPERMOTION, 21 November 2026) using the retained DataSportsAPI raw response and the official RCD Mallorca match page.

**Result: 4/5 exact scalar comparisons; one one-count home-passes difference.**

No provider calls were made.

## Sources

- Official club match page: https://www.rcdmallorca.es/en/matches/season-2026-2027-laliga-hypermotion-15-cd-tenerife-vs-rcd-mallorca-3465
- Retained provider workflow run: https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45956895120
- Artifact ID: `15178948035`
- Raw response: `raw/fixture_statistics_1065000.raw`
- Raw response SHA-256: `55750fedfb1f842f863db25e89924c4b73e13c6d5b3ad57fa8e22149de2c6150`

## Field comparisons

| Metric | DataSportsAPI (home-away) | Official (home-away) | Outcome |
|---|---:|---:|---|
| Total shots | 10–10 | 10–10 | Exact |
| Shots on target | 2–2 | 2–2 | Exact |
| Total passes | 373–460 | 372–460 | One-count home difference |
| Fouls | 16–10 | 16–10 | Exact |
| Corners | 8–5 | 8–5 | Exact |

The official page labels a separate field **Clear chances** (2–0). The provider field is `bigChances`; this differently named metric is excluded rather than assumed equivalent.

## Interpretation

The four exact comparisons provide bounded evidence of agreement for this fixture. The home-pass discrepancy is retained as a conflict; no provider value is overwritten and no tolerance is applied. The official page does not expose an exact statistics as-of timestamp, and it is an official club page rather than a league match center.

This adds one fixture and five comparisons to the broader Layer 7 evidence base, but it does not meet Issue #834's target of ten fixtures across five competitions. It does not alter the existing 40-comparison baseline or its six conflicts.

No canonical promotion, feature activation, training, scoring or prediction follows from this audit.
