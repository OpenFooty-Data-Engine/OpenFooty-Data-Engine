# SportsAPI Pro live qualification — 19 December 2026

## Scope

Bounded, zero-cost, quarantine-only qualification of SportsAPI Pro as OpenFooty's
secondary statistics source. PitchAPI remains primary. This run did not write
canonical `match_statistics`, training rows or prediction rows.

## Run

- Workflow: `.github/workflows/collect-sportsapipro-statistics.yml`
- Run: [50466629393](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/50466629393)
- Inputs: 2-day lookback, 8 matches, 20 requests, 1 schedule page per day,
  PitchAPI comparison enabled.
- Result: `COLLECTED_QUARANTINE`.

| Measure | Result |
|---|---:|
| Requests attempted | 10 |
| Schedule requests | 2 |
| Statistics requests | 8 |
| Target fixtures seen | 14 |
| Observations collected | 8 |
| Collection errors | 0 |
| Observations with all five requested metrics | 8 / 8 |
| Compared PitchAPI fixtures | 7 |
| Metrics compared | 222 |
| Exact values | 181 |
| Near values | 22 |
| Different values | 19 |
| Exact ratio | 82.3% |

## Coverage

| Competition | Observations | Possession | Shots | Shots on target | Corners | Fouls |
|---|---:|---:|---:|---:|---:|---:|
| `de-2-bundesliga` | 2 | 2 | 2 | 2 | 2 | 2 |
| `de-bundesliga` | 1 | 1 | 1 | 1 | 1 | 1 |
| `eng-championship` | 1 | 1 | 1 | 1 | 1 | 1 |
| `it-serie-a` | 2 | 2 | 2 | 2 | 2 | 2 |
| `it-serie-b` | 1 | 1 | 1 | 1 | 1 | 1 |
| `nl-eredivisie` | 1 | 1 | 1 | 1 | 1 | 1 |

Metric families present: Match overview (96), Shots (51), Passes (48),
Attack (43), Duels (40), Defending (39), Goalkeeping (28), Physical (3).

## PitchAPI overlap

Seven fixtures matched PitchAPI by date and normalized team pair.

| Competition | Match | Compared | Exact | Near | Different |
|---|---|---:|---:|---:|---:|
| `eng-championship` | West Bromwich Albion vs Sheffield United | 32 | 21 | 6 | 5 |
| `it-serie-a` | Lecce vs Inter | 30 | 24 | 4 | 2 |
| `de-bundesliga` | FC Bayern München vs SV Werder Bremen | 30 | 20 | 5 | 5 |
| `it-serie-b` | Hellas Verona vs Cremonese | 32 | 32 | 0 | 0 |
| `it-serie-a` | Frosinone vs Lazio | 32 | 20 | 5 | 7 |
| `de-2-bundesliga` | 1. FC Nürnberg vs VfL Osnabrück | 32 | 32 | 0 | 0 |
| `de-2-bundesliga` | Energie Cottbus vs Holstein Kiel | 34 | 32 | 2 | 0 |

Assessment: `PARTIAL_VALUE_OVERLAP`.

This is value-overlap evidence only. SportsAPI Pro documents itself as an
aggregator of public information, original processing and licensed third-party
data. Per-record upstream lineage is not established.
`independent_from_pitchapi` remains `NOT_ESTABLISHED`.

## Defects found and fixed

1. **Tournament-slug collision.** A Northern Ireland `championship` event was
   initially mapped to `eng-championship` because matching fell back to the
   tournament slug. Matching now requires the configured
   `uniqueTournament.id`. Fixed in PR #1373.
2. **Comparison artifact selection.** The first comparison run selected a
   collection report JSON instead of `pitchapi_statistics.json`, producing
   `NO_COMPARABLE_OVERLAP` despite seven overlapping fixtures. The loader now
   prefers the export. Fixed in PR #1375.

The first live run also recorded three HTTP 404 statistics responses for
finished fixtures. They were recorded in `errors` and did not abort the run.

## Safety boundary

- Output is `data/quarantine/sportsapipro_statistics/` only.
- Raw responses and SHA-256 hashes are retained in the workflow artifact and
  append-only archive branch.
- `canonical_ingestion`, training, prediction, redistribution and commercial use
  remain excluded.
- No paid request, subscription or upgrade was used.

## Reproduce

```bash
gh workflow run collect-sportsapipro-statistics.yml \
  --ref main \
  -f lookback_days=2 \
  -f max_matches=8 \
  -f max_requests=20 \
  -f max_schedule_pages=1 \
  -f compare_pitchapi=true
```
