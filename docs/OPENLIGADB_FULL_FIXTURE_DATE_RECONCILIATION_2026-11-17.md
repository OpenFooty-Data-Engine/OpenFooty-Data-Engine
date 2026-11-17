# OpenLigaDB full fixture-pairing and date reconciliation

**Reviewed:** 2026-11-17  
**OpenLigaDB collection:** GitHub Actions run `44079406971`, artifact `14327160033`  
**Comparison baseline:** OpenFootball combined CSVs from the same artifact  
**Scope:** Premier League and Bundesliga, 2026/27  
**Method:** Read-only, one-to-one ordered home/away team-pair comparison after conservative normalization of common club-name variants, followed by calendar-date comparison. No source records were modified, linked, or promoted.

## Results

| Competition | OpenLigaDB rows | OpenFootball fixtures | Ordered team pairs matched | Same calendar date | Calendar date differs |
|---|---:|---:|---:|---:|---:|
| Premier League | 380 | 380 | 380/380 | 348 | 32 |
| Bundesliga | 306 | 306 | 306/306 | 272 | 34 |
| **Total** | **686** | **686** | **686/686** | **620** | **66** |

Date-offset distribution, defined as OpenLigaDB UTC calendar date minus OpenFootball `kickoff_date`:

| Competition | -1 day | Same date | +1 day | +2 days |
|---|---:|---:|---:|---:|
| Premier League | 3 | 348 | 26 | 3 |
| Bundesliga | 19 | 272 | 15 | 0 |

All 686 OpenLigaDB rows have an explicit UTC kickoff timestamp. OpenFootball has a non-empty `kickoff_time_local` for all 380 Premier League fixtures and 108/306 Bundesliga fixtures. Its `kickoff_timezone` is empty for all 686 fixtures in these two competitions.

## Interpretation

- The full ordered home/away pairing sets align 380/380 for the Premier League and 306/306 for the Bundesliga after conservative normalization of common club-name variants. This is stronger than the previous partial fixture sample, but it is not an independent proof that either provider's schedule is correct.
- There are 66 calendar-date disagreements: 32 Premier League and 34 Bundesliga. The observed differences range from -1 to +2 days. These may reflect rescheduling, source update timing, or date/time-zone representation; this comparison alone cannot determine which source is authoritative.
- OpenLigaDB's UTC timestamp is explicit in its payload. OpenFootball's local time has no declared timezone in the collected rows. Therefore local wall-clock values must not be compared directly with UTC clock values, and no UTC conversion is justified.
- A date mismatch must remain an unresolved reconciliation finding until checked against an authoritative competition or club fixture announcement for that specific match.
- The result does not establish score accuracy, completeness beyond these two competitions, source freshness, correction latency, or general provider reliability.

## Required follow-up

1. Resolve the 66 date disagreements against official league/club fixture announcements, preserving a URL and retrieval date for each verified match.
2. Confirm any source rescheduling/correction history where available; do not silently overwrite prior observations.
3. Continue score discrepancy review, including the known AFC Bournemouth–Brentford 2026-09-12 conflict (OpenLigaDB 2-1 versus official 2-2).
4. Measure changes across later scheduled collections.
5. Keep OpenLigaDB at `probe_only`; retain every observation in quarantine. Do not create canonical fixture mappings, use the feed for predictions, or mark either competition prediction-ready from this comparison.

## Reproduction inputs

The comparison used the `provider_match_observations.csv`, `fixtures.csv`, and `teams.csv` files from artifact `openfooty-csv-44079406971`. Match identity was compared using ordered home/away team pairs after accent/punctuation normalization and common club-suffix/alias handling. Each comparison was validated as one-to-one. The date offset was calculated from the first ten characters of the OpenLigaDB `kickoff_utc` timestamp and OpenFootball `kickoff_date`.

This is a cross-source diagnostic, not a canonical reconciliation or a statement that OpenFootball is ground truth. OpenFootball remains `parser_tested` and has a documented historical-results freshness gap.
