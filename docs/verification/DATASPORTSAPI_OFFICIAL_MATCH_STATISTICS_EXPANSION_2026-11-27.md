# DataSportsAPI official match-statistics audit expansion — 27 November 2026

## Result

Two additional fixtures across two competitions were compared with official match-statistics pages. The comparisons deliberately preserve provider disagreements rather than correcting source data.

| Competition | Fixture | Metric families | Scalar values | Matches | Conflicts |
|---|---|---:|---:|---:|---:|
| La Liga | Real Madrid 2–1 Celta Vigo | 6 | 12 | 12 | 0 |
| Serie A | Napoli 1–0 Torino | 7 | 14 | 8 | 6 |
| **Total** | **2 fixtures / 2 competitions** | **13** | **26** | **20** | **6** |

## La Liga — Real Madrid v Celta Vigo

Official source: [LALIGA match centre](https://www.laliga.com/en-NL/match/temporada-2026-2027-laliga-ea-sports-real-madrid-rc-celta-13).

- Possession: official 63.7% / 36.3%; provider 64% / 36%. This matches after rounding the official one-decimal percentages to the provider's whole-percent display.
- Total shots: 24–8, exact.
- Fouls: 4–13, exact.
- Yellow cards: 1–2, exact.
- Offsides: 2–3, exact.
- Corners: 8–3, exact.

Result: 12/12 scalar values match under the stated possession rounding rule.

## Serie A — Napoli v Torino

Official source: [Lega Serie A match statistics](https://www.legaseriea.it/serie-a/match/dec209353af94fbf91dd6a654ce80f55/napoli-vs-torino/stats_club).

Exact matches:
- Shots on target: 10–2
- Saves: 2–9
- Corners: 8–5
- Fouls: 13–8

Conflicts retained:
- Possession: official 51%–49%; provider 53%–47%.
- Expected goals: official 1.72–0.63; provider 1.74–0.53.
- Total shots: official 23–11; provider 22–12.

Result: 8/14 scalar values match and 6/14 conflict. Distance covered and pass-completion fields were excluded because the available labels/definitions do not establish exact denominator equivalence.

## Combined status with the earlier Newcastle–Arsenal audit

The prior official audit for Newcastle United 2–2 Arsenal checked 12/12 scalar values for total shots and shots on target across three periods. Including this expansion, the current field-level sample covers three fixtures across three competitions, 40 scalar comparisons, 34 matching scalar values and six recorded conflicts. This remains a small validation sample, not full provider accuracy certification.

## Provenance

- Provider raw source artifact: [run #45956895120](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45956895120), artifact 15178948035.
- Raw file hashes and retrieval timestamps are recorded in the machine-readable audit.
- No raw observations were changed; discrepancies are separate adjudication evidence.

No canonical ingestion, feature activation, training, prediction or model-weight change follows from this audit.
