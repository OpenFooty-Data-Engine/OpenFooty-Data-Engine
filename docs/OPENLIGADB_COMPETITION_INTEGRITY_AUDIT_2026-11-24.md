# OpenLigaDB live competition integrity audit — 24 November 2026

**Retrieved:** 2026-11-24 10:56:43 UTC  
**Scope:** 2026/27 OpenLigaDB season endpoints plus the completed 2026 World Cup endpoint  
**Machine-readable evidence:** [`openligadb_competition_reconciliation_2026-11-24.json`](openligadb_competition_reconciliation_2026-11-24.json)

## 1. Live endpoint inventory

| Competition | Shortcut | Rows | Finished | Not finished | Future date/time candidates | Missing timezone ID | Missing UTC kickoff |
|---|---|---:|---:|---:|---:|---:|---:|
| Premier League | `pl` | 380 | 100 | 280 | 270 | 71 | 0 |
| Bundesliga | `bl1` | 306 | 90 | 216 | 216 | 78 | 0 |
| 2. Bundesliga | `bl2` | 306 | 108 | 198 | 198 | 96 | 0 |
| Champions League | `ucl` | 144 | 72 | 72 | 72 | 72 | 0 |
| Europa League | `uel2026` | 144 | 72 | 72 | 72 | 72 | 0 |
| Conference League | `uecl2026` | 108 | 54 | 54 | 54 | 54 | 0 |
| World Cup 2026 | `wm26` | 104 | 104 | 0 | 0 | 99 | 0 |
| La Liga | `la1` | **0 live rows** | — | — | — | — | — |
| **Total non-empty endpoints** |  | **1,492** | **600** | **892** | **882** | **542** | **0** |

All non-empty endpoints returned unique provider event IDs and zero duplicate natural keys. All returned rows had an explicit UTC kickoff. Missing `timeZoneID` means the local timezone identifier is absent; it does not mean the UTC timestamp is absent.

The future-candidate column is only a timestamp heuristic. `matchIsFinished=false` is not equivalent to a confirmed scheduled status.

### La Liga live endpoint

The live `la1/2026` endpoint returned an empty array. The retained 380-row La Liga snapshot remains a separate historical evidence set: 240 ordered pairings match the official 2026/27 La Liga roster/calendar; 140 contain out-of-roster Dutch participants. Its fixture identity reconciliation is complete in [Issue #77](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/issues/77). The empty live response is not represented as a fresh 380-row capture.

## 2. Corrected Champions League endpoint

The correct shortcut is `ucl`, not `ucl2026`. The live `ucl/2026` endpoint returned 144 unique match IDs: 72 completed and 72 future candidates. This restores the complete 144-match league-phase catalogue; the previous 32-row `ucl2026` response was the wrong endpoint.

## 3. Model-feature corrections

The correction overlay contains 14 provider-identity-checked records:
- 11 Premier League rows: ten completed fixtures whose provider `matchIsFinished` flag remained false, plus the Bournemouth–Brentford score correction.
- Three UEFA match-specific result/halftime adjudications: UCL event 87412, UEL event 87778 and UECL event 88290.

The collector now writes a separate `model_feature_match_observations` dataset. Raw provider statuses, result arrays, duplicate rows and raw scores are retained unchanged. PR [#591](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/591) integrated the feature path. PR [#592](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/592) corrected the overlay to use exact provider-native ordered team names; its test workflow [#45379438402](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45379438402) passed.

The correction path is now implemented and tested. A post-merge live collection run is still required to confirm the 14 rows materialize in the persisted feature dataset.

## 4. Result-kind anomalies and World Cup semantics

The live result-kind counts show the known UEFA duplicate patterns:
- UCL: 73 halftime result rows for 72 completed fixtures (one extra duplicate).
- UEL: 75 halftime rows and 73 `After90Minutes` rows for 72 completed fixtures (three extra halftime rows and one extra full-time row).
- UECL: 55 halftime rows for 54 completed fixtures (one extra duplicate).

The three match-specific adjudications remain separate model features; no raw duplicate is deleted or silently selected.

World Cup 2026 has 104 completed matches and 104 raw `Unknown` result-kind rows; only nine have an explicit `After90Minutes` result. A strict ordered-pairing and explicit-offset comparison against the OpenFootball CC0 reference matched 104/104 fixtures and 104/104 kickoff instants and supplied a regulation-time `score.ft` for all 104. The raw `Unknown` values classify as 95 regulation, five after extra time and four after penalties; they are not promoted as regulation scores. The model-feature overlay now uses `score.ft` and stores extra-time/penalty values separately. Raw provider observations remain unchanged; post-merge persisted-output confirmation is pending. See [World Cup result-semantics report](OPENLIGADB_WORLDCUP_2026_RESULT_SEMANTICS_RECONCILIATION_2026-11-24.md).

## 5. Remaining kickoff work

### La Liga — Issue #88

The retained 240-row clean-pairing audit currently records:
- 77/240 kickoff instants verified against explicit official evidence;
- six additional rows with schedule-only evidence;
- 157 rows with no kickoff evidence in the reviewed batch.

Therefore 163/240 still lack an actual-kickoff verification. No UTC time or timezone is imputed. The current live `la1` endpoint is empty, so no new provider observation was available in this recheck.

### 2. Bundesliga — Issue #115

162/306 exact kickoff instants are verified; 144 remain without exact published kickoff times. The Bundesliga/DFL announcement says the next exact scheduling round will be no later than calendar week 52, beginning 21 December 2026, after the UEFA Conference League league phase. The 144 pending times therefore remain an external publication dependency, not a reason to infer times. [Official DFL/Bundesliga announcement](https://www.bundesliga.com/en/bundesliga/news/confirmed-kick-off-times-dates-2026-27-fixtures-23955).

## 6. Freshness interpretation

The report retains each competition's minimum and maximum `lastUpdateDateTime`. These are row-level record update timestamps, not a provider-wide heartbeat. A quiet competition can legitimately have no changed records between matchdays; the timestamp range alone is not treated as proof of a stale feed.

## 7. Priority 1 disposition

- **#77 La Liga fixture identity:** complete and closed.
- **#88 La Liga kickoff verification:** open; 163 rows still lack actual-kickoff verification.
- **#115 expanded competition reconciliation:** open; corrected UCL catalogue and model-feature anomalies are implemented, while the 2. Bundesliga's 144 exact times, World Cup regulation-score semantics and full 396-fixture UEFA reconciliation remain unresolved.

No model weights changed and no prediction was run. The data-quality classifications are record/feature-level; no source-wide permission hold or per-source operation allowlist was added.
