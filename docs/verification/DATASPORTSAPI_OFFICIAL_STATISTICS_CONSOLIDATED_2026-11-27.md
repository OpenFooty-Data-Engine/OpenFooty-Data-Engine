# Consolidated DataSportsAPI official match-statistics validation — 27 November 2026

## Result

This is an **offline consolidation** of already-retained official comparison reports. No provider calls were made and no raw payloads were modified.

| Measure | Consolidated result |
|---|---:|
| Unique completed fixtures | 6 |
| Competitions | 6 |
| Metric/period/scope comparison records | 33 |
| Matched comparison records | 27 |
| — exact | 26 |
| — matched after documented rounding | 1 |
| Conflicting comparison records | 6 |
| Scalar values compared | 61 |
| — exact scalar values | 50 |
| — matched after documented rounding | 2 |
| Conflicting scalar values | 9 |

A comparison record is one metric in one period/scope. A scalar value is one separately compared numeric value, normally one side of a home/away pair; match-total comparisons count one scalar each. These denominators are intentionally separate.

## Fixture-level results

| Competition | Fixture | Records matched / total | Exact / rounded / conflicts | Scalar values exact / rounded / conflicts |
|---|---|---:|---:|---:|
| Premier League | Newcastle United 2–2 Arsenal | 8/8 | 8 / 0 / 0 | 14 / 0 / 0 |
| La Liga | Real Madrid 2–1 Celta Vigo | 6/6 | 5 / 1 / 0 | 10 / 2 / 0 |
| Serie A | SSC Napoli 1–0 Torino | 4/7 | 4 / 0 / 3 | 8 / 0 / 6 |
| Saudi Pro League | Al-Ahli 3–1 Al-Nassr | 4/4 | 4 / 0 / 0 | 8 / 0 / 0 |
| 2. Bundesliga | FC St. Pauli 2–0 VfL Bochum | 1/3 | 1 / 0 / 2 | 1 / 0 / 2 |
| LaLiga Hypermotion | CD Tenerife 0–0 RCD Mallorca | 4/5 | 4 / 0 / 1 | 9 / 0 / 1 |
| **Total** | **6 fixtures / 6 competitions** | **27/33** | **26 / 1 / 6** | **50 / 2 / 9** |

## Important adjudications

- **Newcastle–Arsenal:** six period-by-metric comparisons for total shots and shots on target (period 1, period 2 and full match), plus two match-total checks for yellow cards and saves. Player events were not used to infer home/away allocation.
- **Real Madrid–Celta Vigo:** possession is a documented rounding match: official 63.7%/36.3%, provider 64%/36%. It is not counted as an exact raw-value match.
- **Napoli–Torino:** possession, expected goals and total shots conflict on both sides. The six side-level differences remain visible; four other metric families match.
- **Al-Ahli–Al-Nassr:** possession, shots on target, fouls and yellow cards match. xG, big chances, passing accuracy and unavailable official fields are excluded from the denominator.
- **St. Pauli–Bochum:** yellow-card match total matches at five, but home/away allocation conflicts (provider 3/2; official 4/1).
- **Tenerife–Mallorca:** shots, shots on target, fouls and corners match. One home pass count differs by one (provider 373; official 372); the away pass count matches. “Big chances” is not equated with “clear chances”.

## Evidence and provenance

The machine-readable report links each fixture to its source audit, official publication URL, provider-native event ID, kickoff UTC, raw payload path and SHA-256. The shared DataSportsAPI source artifact is workflow run **45956895120**, artifact **15178948035**, SHA-256 `ab82c084cabbb1930b29e19f0c7481c6223fe60c7c3f2ab885357d0b3b7eba`.

No source observation is overwritten. Excluded or unscored fields are not treated as matches or conflicts.

## Remaining gap and decision

Issue #834 requires at least ten completed fixtures across five competitions, if retained evidence supports it. This consolidated sample has six fixtures across six competitions, so the target remains **IN PROGRESS**. The next step is to identify further fixtures in the already-retained raw archive and compare only fields exposed by independently verifiable official match pages.

The audit does not certify all 50 provider-native metric keys, prove upstream independence, or authorize canonical ingestion, feature activation, model training, scoring or prediction. Model weights and the ten-match recency split remain unchanged.
