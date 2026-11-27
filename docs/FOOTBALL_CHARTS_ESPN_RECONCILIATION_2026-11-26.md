# Football Charts–ESPN fixture reconciliation — 26 November 2026

**Generated:** 27 November 2026  
**Decision:** candidate comparison only; no canonical identity links or source promotion.

## Evidence inspected

- Football Charts natural workflow run [#45775326885](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45775326885), artifact [15095403765](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45775326885)
  - Artifact SHA-256: `19252430ec97b9e06c39265d87d19e040e9a4c79a5a3d333149183770a9df8f`
  - 15/15 no-key league requests succeeded.
- ESPN natural workflow run [#45704665610](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45704665610), artifact [15064821538](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45704665610)
  - Artifact SHA-256: `69ec322b1e59ec574d3d0428fc94433c74d2b76fddd0364d65869c408d0f4d1c`
  - Seven competitions, 49 requests, 72 unique event IDs.

## Football Charts feed results

| Check | Result |
|---|---:|
| Competition endpoints successful | 15/15 |
| Fixture rows | 221 |
| Unique source slugs | 221 |
| Duplicate source slugs | 0 |
| Scheduled rows | 221 |
| Rows with home/away names, source date and source time | 221/221 |
| Rows with verified UTC kickoff | **0/221** |
| Rows in 26 Nov–2 Dec seven-day window | 130 |
| Peak daily count | 57 |
| Days meeting 90-fixture daily target | **0/7** |
| Source slug date differs from `match_date` | 14 |

Daily source-date counts in the seven-day window:

| Date | Fixtures |
|---|---:|
| 26 Nov | 0 |
| 27 Nov | 13 |
| 28 Nov | 57 |
| 29 Nov | 36 |
| 30 Nov | 7 |
| 1 Dec | 1 |
| 2 Dec | 16 |

The seven-day pool exceeds 90, but this does **not** satisfy the requirement for at least 90 fixtures per day. The feed covers 15 domestic targets and does not list the five cup/international targets.

Fourteen rows have a mismatch between the date embedded in the source slug and the current `match_date`: six Segunda División rows and eight Saudi Pro League rows. These are unresolved metadata discrepancies; they may reflect an unchanged slug after a schedule update, but the evidence does not establish that. Neither field is treated as the authoritative kickoff date, and no lifecycle change is inferred.

The API response has source dates and clock strings but no verified timezone or `kickoff_utc`. No UTC values were derived. The 157 rows carrying provider model probabilities were excluded from this comparison and must never be imported as OpenFooty model features.

## Cross-source comparison with ESPN

The two artifacts share six domestic competitions: Premier League, Bundesliga, Segunda División, Serie B, Ligue 1 and Primeira Liga.

- **20** ordered team pairs matched using accent/case/punctuation normalization only.
- A separate, deliberately non-accepting name-similarity screen surfaced **47 candidate correspondences** (both home and away names had similarity ratios of at least 0.72 within the same competition, after removing generic tokens such as `FC`, `CF`, `City`, `United` and `Real`). This broad normalization is only a candidate generator, not identity evidence.
- The 47 candidates mapped to 47 distinct ESPN event IDs; no duplicate target assignment was observed.
- Of the 47 candidates, 42 have the same source calendar date as ESPN's UTC calendar date and five differ. All five date differences are Serie B:

| Fixture | Football Charts date | ESPN UTC date |
|---|---|---|
| Modena v Padova | 28 Nov | 29 Nov |
| Catanzaro v US Avellino | 28 Nov | 30 Nov |
| Sampdoria v Cremonese | 28 Nov | 29 Nov |
| Sudtirol v Mantova | 28 Nov | 29 Nov |
| Arezzo v Pisa | 28 Nov | 29 Nov |

These are **unresolved date discrepancies**, not confirmed kickoff conflicts: Football Charts timezone semantics are unknown. The candidate matches are not approved team aliases or fixture links. No Football Charts row in this comparison was independently validated against an official schedule. No canonical team IDs were assigned and no fuzzy links were created.

ESPN itself returned 59 scheduled, six completed, two live and five unknown-status fixtures. The five unknown lifecycle values still require post-fix natural-run confirmation. Neither source's upstream lineage has been proven independent by this comparison.

## Combined target inventory

The two artifacts represent 16 of the 20 target competition names (15 domestic competitions plus UEFA Champions League). UEFA Europa League, UEFA Conference League, FIFA World Cup and Africa Cup of Nations are not represented in these two artifacts. This is discovery coverage only, not validated competition coverage.

## Decision and next actions

1. Keep Football Charts and ESPN in quarantine; do not write these observations to canonical fixture/team tables.
2. Obtain an independently verified timezone/kickoff interpretation for Football Charts before any date/time comparison is accepted.
3. Manually adjudicate the 14 slug/date discrepancies and the five Serie B cross-source date differences using official schedules; preserve raw values.
4. Continue the next **naturally scheduled** Football Charts and ESPN runs; do not manually dispatch collectors as acceptance evidence.
5. Expand official fixture reconciliation beyond the existing bounded samples and establish source independence before counting two-source corroboration.
6. Keep the 90-fixtures-per-day and 20-target acceptance gates open. Do not use provider model probabilities.

Machine-readable evidence: `data/verification/football_charts_espn_candidate_reconciliation_2026-11-26.json`.

This report changes no source priority, canonical data, model weights, training, scoring or prediction behavior.
