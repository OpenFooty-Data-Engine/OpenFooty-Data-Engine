# Priority 1 — OpenLigaDB integrity status and remaining work

**Report date:** 24 November 2026  
**Status: IN PROGRESS.** Issue #77 (La Liga fixture identity) is complete and closed. Issues #88 (La Liga kickoff verification) and #115 (expanded competition reconciliation) remain open. Issue #171 (OpenLigaDB team ID 356 clarification) remains open with affected records quarantined. This report records completed sub-work; it is not a Priority 1 completion declaration.

## 1. Premier League result corrections

- Added model-feature corrections for ten completed EPL fixtures whose OpenLigaDB lifecycle state remained stale.
- Added the Bournemouth–Brentford 2–2 correction where the raw provider score was 2–1.
- Corrections are stored separately from provider observations. Raw status fields, result rows, goals and full-time scores are preserved.
- Fourteen provider correction rows across the EPL and UEFA overlays are integrated in `model_feature_match_observations`. Natural scheduled-run persistence is still pending.

## 2. UEFA collection and result integrity

- Corrected the Champions League endpoint shortcut from `ucl2026` to `ucl`.
- The correct endpoint returns 144 unique UCL league-phase fixtures: 72 completed and 72 upcoming.
- Regulation-time score extraction accepts only an unambiguous `After90Minutes` result. Extra-time and penalty results are not substituted for regulation time; duplicate/conflicting result kinds remain explicit quality flags.
- Added separate model-feature adjudications for UEFA events 87412 (UCL), 87778 (UEL) and 88290 (UECL), including halftime feature handling. Raw OpenLigaDB result observations remain unchanged.
- **Full UEFA fixture reconciliation is complete:** 396/396 ordered pairings and lifecycle flags reconciled across 144 UCL, 144 UEL and 108 UECL fixtures; 395/396 raw kickoff instants matched. The one officially rescheduled UEL event (87865) is corrected only in model features. All 198 completed results were checked, and roster comparisons were completed for all three 36-club competitions.
- UEL and UECL rosters align 36/36. The UCL roster has one participant conflict: UEFA lists Barcelona while the OpenLigaDB roster lists Excelsior Rotterdam as team ID 356. The eight affected UCL match-detail rows remain identity-quarantined; see Issue #171 and the row-level [UEFA/Barcelona crosswalk report](OPENLIGADB_UEFA_TEAM356_BARCELONA_CROSSWALK_2026-11-24.md).

## 3. La Liga roster, fixture identity and kickoff verification

The retained 2026/27 `la1` provider snapshot contains 380 rows. The live endpoint returned an empty array in the 24 November recheck; the retained snapshot is not presented as a fresh live capture.

| Fixture identity result | Rows |
|---|---:|
| Verified La Liga ordered pairings | 240 |
| Out-of-roster / unresolved other-competition rows | 140 |
| Identity incomplete | 0 |

The 140 provider-native event IDs have disjoint outcomes: one wrong La Liga fixture identity (event 85382), 127 unresolved other-competition rows, 11 schedule-pairing mismatches and one provisional Eredivisie candidate (event 85670). All raw provider observations are retained. The 240 verified La Liga pairings remain distinct from the 140 out-of-roster rows. The production collector writes 380 separate `provider_fixture_identity_audits` and 140 separate `model_feature_fixture_additions`; the latter contain 32 explicit local-time strings with timezone unverified and 108 date-only rows. No UTC conversion is performed. See the [detailed 140-row identity report](OPENLIGADB_LALIGA_140_IDENTITY_RECONCILIATION_2026-11-24.md).

### Kickoff audit — Issue #88

For the 240 clean ordered-pairing observations:

- **83/240** raw provider kickoff instants exactly match explicit official evidence (77 previously verified plus six Matchday 13 rows rechecked after completion);
- **10** Matchday 14–15 rows have official scheduled kickoff instants that differ from the raw provider placeholder timestamps (six MD14, four MD15); corrections are represented separately in model features;
- **6** Matchday 16 rows have official LALIGA match-centre scheduled kickoff instants represented separately in model features;
- **1** advanced Matchday 23 clean-pairing row (event 85563, Real Sociedad–Real Madrid) has an official advanced kickoff represented separately in model features;
- **140** rows remain without exact official kickoff evidence as of 24 November.

The evidence split is 83 exact raw provider matches + 17 separate model-feature scheduled-time corrections (10 MD14–15, six MD16, one MD23) + 140 rows without exact kickoff evidence = 240. Thus 100/240 rows have an exact kickoff represented in raw data or the separate correction overlay; 140/240 remain unresolved. The six MD13 schedule-only rows are now completed and rechecked as exact provider matches. The ten MD14–15 raw timestamps and six MD16 raw timestamps remain unchanged.

PR [#606](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/606) fixed a persistence defect: the model-feature builder emitted `model_feature_kickoff_utc`, but the CSV schema did not declare it, so the CSV writer silently dropped the field. Schema version 6 now includes the column. The adapter reads the feature dataset back after upsert and fails collection if any expected feature field is missing or differs. PR [#611](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/611) adds a safe v5→v6 migration for any existing derived model-feature CSV, preserving existing fields and recomputing its record hash; raw provider datasets are untouched. Tests confirm both kickoff-field persistence and legacy-file migration. **The 17 scheduled-time corrections are not counted as persisted until the next natural scheduled artifact verifies them.**

The latest full LALIGA EA SPORTS matchday scheduling release found is Matchday 16, published 23 November. A separate official notice advances two Matchday 23 fixtures to 2 December: Real Sociedad–Real Madrid at 19:00 and Barcelona–Atlético de Madrid at 21:30. The official news index does not show a full Matchday 17 EA SPORTS scheduling announcement as of 24 November. The official LALIGA English-GB results pages for Matchdays 17–38 were fetched: 218/220 fixture rows display `DATETIME --:--`; only the two advanced Matchday 23 fixtures have exact times. Event 85563 is the clean Real Sociedad–Real Madrid pairing and is corrected to 18:00Z; event 85561 is identity-quarantined. The row-level page audit is in [the Matchday 17–38 publication report](OPENLIGADB_LALIGA_OFFICIAL_SCHEDULE_AUDIT_MATCHDAYS_17_38_2026-11-24.md). Date-only calendar entries are not exact kickoff evidence. Keep unknown values null; do not infer timezone or UTC from date-only/local-time strings. See the [Matchday 13 evidence](OPENLIGADB_LALIGA_KICKOFF_AUDIT_MATCHDAY_13_2026-11-24.md), [Matchdays 14–15 corrections](OPENLIGADB_LALIGA_KICKOFF_CORRECTIONS_MATCHDAYS_14_15_2026-11-24.md) and [Matchday 16 evidence](OPENLIGADB_LALIGA_KICKOFF_MATCHDAY_16_2026-11-24.md) and [advanced Matchday 23 evidence](OPENLIGADB_LALIGA_KICKOFF_ADVANCED_MATCHDAY_23_2026-11-24.md).

### Secondary CC0 cross-source audit

The row-level comparison against the [OpenFootball España 2026/27 CC0 reference](../data/reference/openfootball_espana_2026-27_1-liga.txt) is committed in [JSON](../diagnostics/openligadb_laliga_openfootball_reconciliation_2026-11-24.json) and [Markdown](../diagnostics/openligadb_laliga_openfootball_reconciliation_2026-11-24.md).

- 380 provider rows and 380 reference rows.
- 240 shared ordered pairings; 140 provider-only pairings; 140 reference-only pairings.
- 55 shared explicit kickoff-time comparisons matched; zero explicit-time mismatches.
- 16 one-day date differences occur only on reference rows without an explicit kickoff time. They are not adjudicated as provider errors, and no provider timestamp is overwritten.

OpenFootball is a secondary comparison source, not ground truth for La Liga fixture identity. The 140 OpenFootball reference-only pairings are not automatically treated as the 140 official fixtures missing from OpenLigaDB.

## 4. 2. Bundesliga kickoff coverage

The current OpenLigaDB `bl2` snapshot contains 306 fixtures. **171/306 exact kickoff instants are verified; 135 remain unscheduled.** The previous 162 verified fixtures cover Matchdays 1–18. A new row-level audit confirms that all nine Matchday 34 fixtures are also exact raw provider matches: the DFB Datencenter lists each at 15:30 Germany local time, its site note says DFB kickoff times use Germany's current CET/CEST time, and OpenLigaDB supplies `timeZoneID=W. Europe Standard Time`, `matchDateTime=15:30` and `matchDateTimeUTC=13:30Z` for all nine. On 23 May 2027, Germany is in CEST (UTC+2), so the values agree exactly. The nine matches require no correction. Matchdays 19–33 contain 135 fixtures; one official Bundesliga match-detail page per round currently states `Dieser Spieltag ist noch nicht fix terminiert.`, and all 15 corresponding DFB Datencenter pages also publish no exact kickoff time. The DFL/Bundesliga announcement dated 5 November says the next exact scheduling block will be no later than calendar week 52 (21–23 December 2026), after the UEFA Conference League league phase. The 135 missing times remain unknown; no time is imputed. This is a data-availability dependency, not a project-level permission gate.

Separately, 1. Bundesliga event 83298 (FC Schalke 04–SV Werder Bremen) had a one-day raw provider kickoff discrepancy. The official DFB Datencenter gives 14 January 2027 at 20:30 CET, or 19:30Z. PR [#619](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/619) corrects only `model_feature_kickoff_utc` to `2027-01-14T19:30:00Z`; raw provider `kickoff_utc=2027-01-13T19:30:00Z` remains unchanged. See [the event 83298 audit](OPENLIGADB_BUNDESLIGA_EVENT_83298_KICKOFF_AUDIT_2026-11-24.md). See the [Matchday 34 audit](OPENLIGADB_2BL_MATCHDAY_34_KICKOFF_AUDIT_2026-11-24.md), [official DFL/Bundesliga scheduling announcement](https://www.bundesliga.com/en/bundesliga/news/confirmed-kick-off-times-dates-2026-27-fixtures-23955) and the [official 2. Bundesliga Matchdays 14–18 PDF](https://media.bundesliga-gruppe.de/sites/2/2026/11/e9NRFLnE_BL2_Spieltage-14-18.pdf).

## 5. World Cup 2026 result semantics and persistence

The live `wm26` endpoint returned 104 completed matches. All 104 carry an `Unknown` result-kind row; only nine also have an explicit `After90Minutes` score. The OpenFootball CC0 reference matched 104/104 ordered pairings and kickoff UTC instants and provides a regulation-time `score.ft` for all 104. The raw Unknown values classify as 95 regulation, five after extra time and four after penalties. The model-feature overlay uses `score.ft` and preserves `score.et` and `score.p` separately; raw provider observations remain unchanged.

The overlay is implemented and tested. **Post-merge persisted-output confirmation remains pending** until a natural scheduled run verifies all 104 World Cup regulation-time feature rows in the persisted model-feature dataset.

## 6. OpenLigaDB team ID 356 — identity quarantine

Issue [#171](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/issues/171) remains open. Six La Liga rows and eight UCL match-detail rows carry team ID 356 / nested name Excelsior Rotterdam where official La Liga/UEFA schedules identify Barcelona fixtures.

The new [eight-row UEFA/Barcelona crosswalk report](OPENLIGADB_UEFA_TEAM356_BARCELONA_CROSSWALK_2026-11-24.md) shows that all eight UCL rows align with Barcelona's official fixture dates, opponents and home/away positions; the four completed scores also agree. This is fixture-level evidence only. The current provider UCL and Eredivisie catalogues still identify ID 356 as Excelsior Rotterdam, and no public provider-side change history explains the assignment. The project owner's clarification email to `info@openligadb.de` was sent on 18 November; no reply has been received as of the latest check.

Keep all 14 affected rows quarantined. Do not globally remap ID 356, rewrite provider records, promote a canonical identity or use these rows for production predictions without direct maintainer clarification or independently reproducible provider-side history. Public OpenLigaDB issue #54 documents a separate duplicate-league team-comparison problem, but does not explain ID 356's specific assignment.

## 7. Data-use policy and integrity safeguards

- OpenFooty project policy remains **public accessibility = blanket permission for private collection, retention, analysis, training, evaluation and prediction**. No per-source operation allowlist or private-use approval is required.
- Fixture roster labels and result/kickoff quality fields are data-quality metadata, not permission or access controls.
- Raw provider observations are retained; model-feature corrections are separate and provenance-linked.
- Missing kickoff times, results and other fields are not imputed.
- Public/commercial redistribution obligations remain separate from the project's internal private-use policy.

## 8. Natural post-merge persistence gate — Issue #115

Both collection workflows use cron `40 22 * * *` (22:40 UTC daily / 01:40 EAT the following day).

The previous natural full run [#45289548764](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45289548764) succeeded on 23 November at 23:31 UTC but checked out pre-merge SHA `7f6828d1ca1ebcf200b4bb3f23960f0461140c3c`. Its artifact did not contain `model_feature_match_observations.csv` and cannot prove post-merge persistence.

PR [#606](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/606) merged schema v6 and the disk read-back verification gate. The next natural run is expected on 24 November at 22:40 UTC (25 November 01:40 EAT), subject to queue delay. **Do not manually dispatch the collector to simulate this run.**

Verify the scheduled event, checked-out SHA, successful conclusion, artifact, and:
- `model_feature_persistence_verified=true`;
- all 14 provider correction rows persisted;
- all 104 World Cup regulation-time feature rows persisted;
- all 17 La Liga scheduled kickoff feature corrections persisted in `model_feature_kickoff_utc`;
- the Bundesliga event 83298 kickoff correction persisted in `model_feature_kickoff_utc`;
- raw provider observations remain unchanged.

## 9. Priority 1 status decision

**Priority 1 is not complete.**

- **#77 — COMPLETE:** 380 retained La Liga rows have explicit fixture-level identity outcomes; 240 verified La Liga pairings are distinct from 140 out-of-roster records.
- **#88 — OPEN:** 83 exact raw provider kickoff matches, 17 official scheduled-time corrections represented in model features, and 140 rows without exact official kickoff evidence. The 17 corrections still need natural-run persistence confirmation; the 140 rows require official publication before exact kickoff verification.
- **#115 — OPEN:** 14 provider correction rows, 104 World Cup regulation-time features, 17 La Liga kickoff overlays and the Bundesliga event 83298 kickoff correction require post-merge natural persistence verification; 171/306 2. Bundesliga exact kickoffs are now verified, with 135 Matchday 19–33 times awaiting DFL publication; the 396-match UEFA fixture/kickoff/lifecycle audit is complete.
- **#171 — OPEN:** six La Liga and eight UCL team-ID 356 records remain identity-quarantined pending maintainer clarification or independently reproducible provider-side history.

No model weights were changed and no prediction/training run was performed as part of this reconciliation. No fixture, kickoff time, timezone or result has been invented.
