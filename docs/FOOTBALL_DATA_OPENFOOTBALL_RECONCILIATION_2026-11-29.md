# football-data.org / OpenFootball fixture candidate reconciliation

**Source window:** 29 November–6 December 2026 (inclusive source-calendar dates).

## Retained inputs

- football-data.org run [#46229697621](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46229697621), artifact #15297102774, SHA-256 `232aabc704a550a0df7cce7765763eb667a80343f459541151b1af72ed8e4125`.
- OpenFootball natural run [#46219666784](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46219666784), artifact #15293800014, SHA-256 `06074761efd9c22bd2f5d5779460e55372bdc41d21966b2983daa51d3a9938f0`.

## Results

| Measure | Result |
|---|---:|
| football-data.org records | 94 |
| OpenFootball candidates | 124 |
| Exact competition/date/ordered-team candidate pairs | 66 |
| Unmatched football-data.org records | 28 |
| Unmatched OpenFootball records | 58 |
| Ambiguous football-data.org records | 0 |
| OpenFootball rows with a local clock | 57 / 124 |
| Matched OpenFootball rows with a local clock | 47 / 66 |
| OpenFootball rows with explicit timezone | 0 / 124 |
| OpenFootball lifecycle | unknown for 124 / 124 |

Candidate matches by competition:

| Competition | Candidate pairs |
|---|---:|
| Premier League | 15 |
| Championship | 12 |
| Eredivisie | 10 |
| Bundesliga | 9 |
| Ligue 1 | 8 |
| Serie A | 4 |
| La Liga | 4 |
| Primeira Liga | 4 |

## Matching rule and interpretation

The reproducible matcher uses an explicit competition crosswalk, source-calendar date, and exact normalized ordered home/away names. It performs no fuzzy matching or time conversion. The 66 rows are candidate identity links only, not confirmed exact-event matches.

football-data.org supplies explicit UTC kickoffs. OpenFootball has no explicit timezone for these 124 rows; a source-local clock cannot be converted to UTC without that missing timezone. OpenFootball lifecycle is unknown for every row. The football-data.org lifecycle values are preserved separately and are not copied to OpenFootball.

No timezone or lifecycle was inferred. No canonical fixture mapping, canonical ingestion, rescheduling, prediction or model use was enabled.

## Reproduction

After downloading and extracting the two named GitHub Actions artifacts, run:

```bash
python scripts/reconcile_fixture_artifacts.py \
  --openfootball-zip openfooty-csv-46219666784.zip \
  --football-data-zip football-data-org-seven-day-probe.zip \
  --output-json diagnostics/football_data_openfootball_reconciliation.json \
  --output-md docs/FOOTBALL_DATA_OPENFOOTBALL_RECONCILIATION_2026-11-29.md
```

The script is offline and makes no provider requests.
