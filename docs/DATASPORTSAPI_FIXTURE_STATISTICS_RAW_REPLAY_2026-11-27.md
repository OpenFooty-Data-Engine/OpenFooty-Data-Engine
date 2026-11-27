# DataSportsAPI match-statistics raw replay audit — 27 November 2026

## Result

The retained workflow artifact has been replayed offline. **All 11 raw payload hashes verify**, and the nested parser finds **1,433 statistic observations across 50 provider-native metric keys**. Every observation has both home and away values and display strings.

No provider requests were made.

## Source evidence

- Workflow run: [#45956895120](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45956895120)
- Artifact ID: `15178948035`
- Artifact: `datasportsapi-fixture-statistics-45956895120.zip`
- ZIP SHA-256: `ab82c084cabbb1930b29e19f0c7481c6223fe60c7b3c0f2ab885357d0b3b7eba`
- Raw response files: 11
- Competitions: 11
- Per fixture: 3 periods and 21 groups

## Corrected raw coverage

| Measure | Replayed result |
|---|---:|
| Fixtures | 11 |
| Statistic observations | 1,433 |
| Distinct provider-native metric keys | 50 |
| Home values present | 1,433/1,433 |
| Away values present | 1,433/1,433 |
| Home display values present | 1,433/1,433 |
| Away display values present | 1,433/1,433 |
| Raw SHA-256 hashes verified | 11/11 |

Period counts: `all` 541, `period1` 446, `period2` 446.

Group counts: match overview 394; shots 280; passes 176; defending 176; duels 165; attack 143; goalkeeping 99.

Metric kinds: 1,224 `value` and 209 `ratio`.

## Per-fixture replay

| Competition | Fixture | Observations | Distinct keys | Hash |
|---|---|---:|---:|---|
| 2. Bundesliga | FC St. Pauli – VfL Bochum 1848 | 135 | 47 | verified |
| Championship | Bolton Wanderers – Portsmouth | 129 | 45 | verified |
| Segunda División | CD Tenerife – Mallorca | 118 | 40 | verified |
| Serie B | Empoli – Pisa | 125 | 43 | verified |
| Saudi Pro League | Al-Ahli – Al-Nassr | 134 | 46 | verified |
| Premier League | Newcastle United – Arsenal | 140 | 48 | verified |
| Bundesliga | FC Schalke 04 – VfB Stuttgart | 129 | 45 | verified |
| Serie A | SSC Napoli – Torino | 133 | 47 | verified |
| La Liga | Real Madrid – Celta Vigo | 128 | 44 | verified |
| Ligue 1 | RC Lens – Toulouse | 133 | 47 | verified |
| Premiership | Motherwell – Rangers | 129 | 45 | verified |

Exact raw response hashes and event IDs are recorded in the companion JSON.

## Defect found in the archived derived report

The original `report.json` and `snapshots.json` label all 11 responses `NO_STATISTIC_ENTRIES`, with zero statistic entries and zero unique fields. Direct parsing of the retained raw response bodies contradicts those derived summary fields: the payloads contain 1,433 nested observations.

The original artifact is immutable. This sidecar corrects only the derived accounting; it does not rewrite raw data, original report values or hashes.

## Official-validation boundary

The committed direct official-comparison baseline remains **three fixtures across three competitions, 40 scalar comparisons: 34 matches and six conflicts**. The separate St. Pauli–Bochum yellow-card check records an exact match total but a conflicting home/away split; it is not added to the 40-comparison denominator. The FPL match-detail addendum contributes two total-only checks for Newcastle–Arsenal, not a new fixture.

This replay performs no new official comparison. It improves the raw coverage denominator only; it does not satisfy Issue #834's wider official-validation acceptance criteria.

## Limitations and controls

- Provider-native keys and metric kinds are retained; no semantic equivalence to official metrics is inferred.
- Value presence does not prove accuracy, completeness or prediction readiness.
- Provider expected-goals fields remain excluded from cross-source equivalence without documented methodology.
- No canonical promotion, feature activation, scoring, training or prediction occurred.
- The original model weights and ten-match 60/40 recency split are unchanged.

Machine-readable companion: `diagnostics/datasportsapi_fixture_statistics_raw_replay_2026-11-27.json`.
