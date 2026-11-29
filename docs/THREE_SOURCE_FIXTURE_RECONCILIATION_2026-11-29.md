# Three-source fixture candidate reconciliation — 29 November 2026

**Scope:** 29 November–6 December 2026 inclusive. Offline artifact analysis; no provider requests.

## Inputs

- OpenFootball: run #46219666784, artifact #15293800014, SHA-256 `06074761efd9c22bd2f5d5779460e55372bdc41d21966b2983daa51d3a9938f0`.
- football-data.org: run #46229697621, artifact #15297102774, SHA-256 `232aabc704a550a0df7cce7765763eb667a80343f459541151b1af72ed8e4125`.
- Football Charts: scheduled run #46120703887, artifact #15253072821, SHA-256 `96b1bb43e89f8f2bd7227d706440a1cd934cea442f87e8627c725169c60d657d`. All 15 requested league calls succeeded; all 15 raw payload SHA-256 values independently verified against the retained probe report.

## Source-calendar record counts

- OpenFootball: 124
- football-data.org: 94
- Football Charts: 115

## Pairwise candidate reconciliation

| Pair | Candidate links | Unmatched left | Ambiguous left |
|---|---:|---:|---:|
| football-data.org vs OpenFootball | 66 | 28 | 0 |
| Football Charts vs OpenFootball | 15 | 100 | 0 |
| Football Charts vs football-data.org | 15 | 100 | 0 |

Matching uses competition crosswalk, source-reported date, ordered home/away names, Unicode normalization and removal of common club designators only. There is no fuzzy matching, team-order reversal or timezone conversion. Duplicate keys are held as ambiguous.

## Three-source intersection: 12 candidate links

| Competition | Links |
|---|---:|
| Premier League | 7 |
| Bundesliga | 2 |
| Championship | 1 |
| Ligue 1 | 1 |
| Serie A | 1 |

The 12 candidates are listed in the machine-readable report at `diagnostics/three_source_fixture_reconciliation_2026-11-29.json`.

## Kickoff and lifecycle observations

- football-data.org and Football Charts HH:MM clock strings are equal in 12/12 candidate rows.
- OpenFootball local clocks are present in 9/12 rows.
- OpenFootball explicit timezones are present in 0/12 rows.
- OpenFootball lifecycle is unknown in 12/12 rows.
- Clock-string equality is not independent proof of UTC correctness. Football Charts documents UTC semantics, but empirical timezone validation remains incomplete.
- OpenFootball local clocks were not converted because no timezone was supplied. Provider lifecycle values remain separate; no status was copied or inferred.
- Football Charts model_predictions fields were not read or used.

## Decision

**Layer 4 remains IN PROGRESS.** These are candidate links only, not canonical fixture identities or source-independence findings. Football Charts remains a candidate/quarantine source. The 90-unique-fixtures/day target, full 20-competition coverage, empirical timezone validation, lifecycle verification and official schedule reconciliation remain open. No source promotion, canonical writes, model feature activation, training or prediction occurred.

## Reproduction

```bash
python scripts/reconcile_three_source_fixture_artifacts.py \
  --openfootball-zip openfooty-csv-46219666784.zip \
  --football-data-zip football-data-org-seven-day-probe-46229697621.zip \
  --football-charts-zip football-charts-fixtures-46120703887.zip \
  --output-json diagnostics/three_source_fixture_reconciliation_2026-11-29.json \
  --output-md docs/THREE_SOURCE_FIXTURE_RECONCILIATION_2026-11-29.md
```
