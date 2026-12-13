# OpenLigaDB UEFA reconciliation and result semantics — 24 November 2026

## Scope and current endpoint coverage

The prior scheduled artifact [14871689885](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45288984305) recorded 1,276 rows and the incorrect Champions League `ucl2026` response (32 rows, all dated 8 September, no future candidates). The live 24 November recheck now confirms the corrected `ucl` endpoint returns **144 unique match IDs: 72 completed and 72 upcoming**, with no duplicate IDs or natural keys.

Across the six current club-competition endpoints (PL, Bundesliga, 2. Bundesliga, UCL, UEL and UECL), the live snapshot returned 1,388 rows. The separate `wm26` endpoint returned 104 completed World Cup matches. The La Liga `la1` endpoint returned an empty array; its 380-row retained snapshot is audited separately. See the [live multi-competition audit](OPENLIGADB_COMPETITION_INTEGRITY_AUDIT_2026-11-24.md) and [machine-readable report](../diagnostics/openligadb_competition_reconciliation_2026-11-24.json).

The correction pipeline now writes 14 independently evidenced rows to the separate `model_feature_match_observations` dataset (11 Premier League and three UEFA). It preserves raw provider statuses, result arrays, duplicate rows and raw scores. PR [#591](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/591) integrated the feature output; PR [#592](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/592) aligned every correction to exact provider-native ordered team names. CI run [#45379438402](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45379438402) passed. A post-merge live collection is still required to verify persisted output.

## Match-specific result adjudications

| Event ID | Competition | Fixture | Raw OpenLigaDB anomaly | Model-feature handling |
|---:|---|---|---|---|
| 87412 | UCL | Viking vs FC Bayern München | Duplicate halftime rows conflict: 2–0 and 0–0; full time 3–3 | Independent DFB match centre confirms 3–3 (2–0 HT). Keep raw rows; attach 2–0 halftime feature. |
| 87778 | UEL | AZ Alkmaar vs Hapoel Beer-Sheva | Four duplicate 0–0 halftime rows; conflicting full-time rows 2–1 and 0–0 | UEFA fixtures/results publication and Matchday 2 round-up confirm 2–1. Keep raw rows; attach 2–1 full-time and 0–0 halftime model features. |
| 88290 | UECL | Brighton & Hove Albion vs Kauno Žalgiris | Duplicate halftime rows conflict: 2–0 and 0–0; full time 4–0 | UEFA confirms 4–0; Sky Sports match report confirms Brighton doubled the lead on the stroke of halftime. Keep raw rows; attach 2–0 halftime feature. |

Evidence:
- Viking 3–3 Bayern: [UEFA matchday results](https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--2026-27-uefa-champions-league-all-the-league-phase-fixtures-a/) and [DFB match data centre](https://datencenter.dfb.de/en/data-center/champions-league/2026-2027/2/2429676)
- AZ Alkmaar 2–1 Hapoel Beer-Sheva: [UEFA fixtures/results](https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-uefa-europa-league-all-the-league-phase-fixtures-and-results/) and [UEFA Matchday 2 round-up](https://www.uefa.com/uefaeuropaleague/news/02aa-21d5fae639b5-76054eaabd62-1000--europa-league-matchday-2-highlights-and-round-up-benfica-/)
- Brighton 4–0 Kauno Žalgiris: [UEFA Conference League results](https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--2026-27-conference-league-league-phase-fixtures/) and [Sky Sports match report](https://www.skysports.com/football/brighton-and-hove-albion-vs-kauno-zalgiris/7574650310034865232)

The corrections are stored in `data/corrections/openligadb_corrections_2026-11-24.json`. The collector now exposes duplicate/conflicting result-kind flags and separates `model_feature_score` from `model_feature_half_time_score`. A conflicting regulation-time result no longer silently selects one duplicate. A model-feature correction can adjudicate the affected score field while preserving the raw source values and the original `result_quality_flags`.

## Existing Premier League corrections retained

The same overlay retains ten stale-status completed-match results and the official Bournemouth–Brentford 2–2 correction. The provider's raw status, `matchIsFinished`, `match_results`, `full_time_score` and goal arrays are not rewritten.

## Other OpenLigaDB integrity gates still open

- **La Liga kickoff audit:** 77/240 kickoff instants are verified against explicit official evidence; six additional rows have schedule-only evidence; 157 have no kickoff evidence. Therefore 163/240 lack an actual-kickoff verification. The retained 380-row snapshot has 240 verified La Liga pairings and 140 out-of-roster rows with explicit fixture-level classifications; raw observations are preserved and derived identity features are separate. The live `la1` endpoint returned an empty array on 24 November.
- **La Liga identity:** the 140-row classification is recorded separately in `OPENLIGADB_LALIGA_140_IDENTITY_RECONCILIATION_2026-11-24.md`: 128 ordered pairings absent from the KNVB programme, 11 pairings dated outside their official windows, and one provisional date-window candidate. None is confirmed Eredivisie by that comparison.
- **2. Bundesliga kickoff audit:** 162/306 exact kickoff instants verified; the remaining 144 Matchdays 19–34 await DFL's published exact schedule, expected no later than the week beginning 21 December 2026.
- **UCL future fixtures:** resolved by correcting the shortcut to `ucl`; the endpoint returns 144 unique IDs (72 completed, 72 upcoming), with zero missing league-phase fixtures.
- **World Cup 2026:** 104/104 ordered fixtures and kickoff UTC instants match the OpenFootball CC0 reference. Its `score.ft` supplies the regulation-time feature for all 104; raw `Unknown`, `AfterExtraTime` and `AfterPenalties` observations remain unchanged. The 104 `Unknown` rows classify as 95 regulation, five after extra time and four after penalties. Post-merge persisted-output confirmation remains pending.

No raw provider payload is rewritten. No source-wide promotion, model-weight change, or prediction run is made by this reconciliation.
