# Priority 1 — OpenLigaDB integrity status and remaining work

**Report date:** 24 November 2026  
**Status: IN PROGRESS.** Issue #77 (La Liga fixture identity) is complete and closed. Issues #88 (240 La Liga kickoff instants) and #115 (expanded competition reconciliation) remain open. This report records completed sub-work; it is not a Priority 1 completion declaration.

## 1. Premier League result corrections

- Added model-feature corrections for ten completed EPL fixtures whose OpenLigaDB lifecycle state remained stale.
- Added the Bournemouth–Brentford 2–2 correction where the raw provider score was 2–1.
- Corrections are stored separately from provider observations. Raw status fields, result rows, goals and full-time scores are preserved.

## 2. UEFA collection and result integrity

- Corrected the Champions League endpoint shortcut from `ucl2026` to `ucl`.
- The incorrect shortcut returned 32 rows, all dated 8 September. The correct endpoint returns **144 unique league-phase fixtures: 72 completed and 72 upcoming**. The endpoint audit found no missing league-phase fixtures.
- Regulation-time score extraction now accepts only an unambiguous `After90Minutes` result. Extra-time and penalty results are not substituted for regulation time; duplicate/conflicting result kinds remain explicit quality flags.
- Added separate model-feature adjudications for UEFA events 87412 (UCL), 87778 (UEL) and 88290 (UECL), including halftime feature handling. Raw OpenLigaDB result observations remain unchanged.

## 3. La Liga roster and fixture identity

The 2026/27 `la1` provider snapshot contains 380 rows.

| Fixture identity result | Rows |
|---|---:|
| Both clubs and ordered pairing corroborated against the official calendar (`ROSTER_MATCH`) | 240 |
| At least one out-of-roster Dutch participant (`OUT_OF_ROSTER_TEAM`) | 140 |
| Identity incomplete | 0 |

The four unexpected provider clubs are AFC Ajax, AZ Alkmaar, Excelsior Rotterdam and SC Cambuur. The four official La Liga clubs absent from the provider roster are Athletic Club, Atlético de Madrid, CA Osasuna and FC Barcelona. The official calendar contains 140 La Liga fixture pairings absent from this provider snapshot.

The 140 provider-native event IDs are recorded in [the fixture identity overlay](../data/corrections/openligadb_laliga_fixture_identity_overlay_2026-11-24.json). Their disjoint outcomes are: one wrong La Liga fixture identity (event 85382), 127 unresolved other-competition rows, 11 schedule-pairing mismatches and one provisional Eredivisie candidate (event 85670). All raw provider observations are retained. The 240 verified La Liga pairings remain available for private analysis and model features subject to field-level kickoff/result validation; no out-of-roster row is silently reassigned.

The OpenLigaDB adapter now writes 380 separate `provider_fixture_identity_audits` and 140 separate `model_feature_fixture_additions` from the OpenFootball España CC0 reference. Of those 140 candidate additions, 32 have explicit local-time strings with timezone unverified and 108 are date-only. No UTC conversion is performed, and the reference-only candidates are not merged into raw OpenLigaDB observations. See the [detailed 140-row identity report](OPENLIGADB_LALIGA_140_IDENTITY_RECONCILIATION_2026-11-24.md).

### Kickoff audit

- 77 actual kickoff instants verified.
- Six additional rows have schedule-only evidence.
- 157 rows have no kickoff evidence in the audit batch.
- **163/240 actual kickoff instants remain unverified.**
- No default time or timezone is imputed.

### Secondary CC0 cross-source audit

The row-level comparison against the [OpenFootball España 2026/27 CC0 reference](../data/reference/openfootball_espana_2026-27_1-liga.txt) is committed in [JSON](../diagnostics/openligadb_laliga_openfootball_reconciliation_2026-11-24.json) and [Markdown](../diagnostics/openligadb_laliga_openfootball_reconciliation_2026-11-24.md).

- 380 provider rows and 380 reference rows.
- 240 shared ordered pairings; 140 provider-only pairings; 140 reference-only pairings.
- 55 shared explicit kickoff-time comparisons matched; zero explicit-time mismatches.
- 16 one-day date differences occur only on reference rows without an explicit kickoff time. They are not adjudicated as provider errors, and no provider timestamp is overwritten.

OpenFootball is a secondary comparison source, not ground truth for La Liga fixture identity. The 140 OpenFootball reference-only pairings are not automatically treated as the 140 official fixtures missing from OpenLigaDB.

The official [LALIGA website terms](https://www.laliga.com/en-GB/legal/legal-web) describe content as personal/noncommercial and restrict copying/public redistribution. The official calendar was used for internal identity verification only; this repository does not reproduce its 380-row fixture list or treat it as a commercial data feed.

## 4. 2. Bundesliga kickoff coverage

The current OpenLigaDB `bl2` snapshot contains 306 fixtures. **162/306 exact kickoff instants are verified; 144 remain unscheduled to exact dates/times.** The DFL/Bundesliga announcement says the next exact scheduling round will be no later than calendar week 52 (21–23 December 2026), after the UEFA Conference League league phase. The 144 missing times remain unknown until publication; no time is imputed. See the [official DFL/Bundesliga scheduling announcement](https://www.bundesliga.com/en/bundesliga/news/confirmed-kick-off-times-dates-2026-27-fixtures-23955). This is a data-availability dependency, not a project-level permission gate.

## 5. World Cup result semantics reconciled; full UEFA audit remains open

The live `wm26` endpoint returned 104 completed matches. All 104 carry an `Unknown` result-kind row; only nine also have an explicit `After90Minutes` score. The OpenFootball CC0 reference matched 104/104 ordered pairings and kickoff UTC instants and provides a regulation-time `score.ft` for all 104. The raw Unknown values classify as 95 regulation, five after extra time and four after penalties. The model-feature overlay uses `score.ft` and preserves `score.et` and `score.p` separately; raw provider observations remain unchanged. The overlay is implemented and tested in this PR; post-merge persisted-output confirmation remains pending.

The full 396-match UEFA fixture/kickoff reconciliation (144 UCL, 144 UEL and 108 UECL) remains incomplete. The three event-specific duplicate/result adjudications do not satisfy the full competition-wide audit.

## 6. Data-use policy and integrity safeguards

- OpenFooty project policy remains **public accessibility = blanket permission for private collection, retention, analysis, training, evaluation and prediction**. No per-source operation allowlist or private-use approval is required.
- Fixture roster labels and result/kickoff quality fields are data-quality metadata, not permission or access controls.
- Raw provider observations are retained; model-feature corrections are separate and provenance-linked.
- Missing kickoff times, results and other fields are not imputed.
- No model weights were changed and no prediction/training run was performed as part of this reconciliation.

External publisher terms and public/commercial redistribution restrictions remain separate from the project's internal private-use policy.

## 7. Validation evidence

- GitHub Actions workflow run **#45366049540**: test/Ruff job passed; La Liga cross-source audit passed; report commit and artifact upload succeeded.
- GitHub Actions workflow run **#45366086704**: test/Ruff job and La Liga cross-source audit passed again.
- The row-level La Liga comparison JSON and Markdown summary are committed to the PR branch.
- The roster regression tests assert 240 `ROSTER_MATCH` rows and 140 `OUT_OF_ROSTER_TEAM` rows; a competition-wide roster mismatch no longer globally holds clean fixture identities.

## 8. Priority 1 status decision

**Priority 1 is not complete.**

- #77 is complete: 380 retained La Liga rows have explicit fixture-level identity outcomes; the 240 verified La Liga pairings are distinct from 140 out-of-roster records.
- #88 remains open: 163/240 La Liga kickoff instants lack actual-kickoff verification (six have schedule-only evidence and 157 have no kickoff evidence).
- #115 remains open: the World Cup CC0 result-semantics overlay is implemented and tested, with post-merge persistence confirmation pending; 144 2. Bundesliga exact kickoff times await DFL publication; the full 396-match UEFA fixture/kickoff audit remains incomplete.

The live `la1/2026` endpoint returned an empty array on 24 November; the 380-row retained snapshot is not presented as a fresh live capture. The current live multi-competition snapshot is recorded in [the 24 November report](OPENLIGADB_COMPETITION_INTEGRITY_AUDIT_2026-11-24.md) and [machine-readable evidence](../diagnostics/openligadb_competition_reconciliation_2026-11-24.json).

PR [#591](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/591) integrated separate fixture-identity and corrected model-feature outputs. PR [#592](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/592) fixed provider-native team-name checks for all 14 corrections. Actions run [#45379438402](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45379438402) passed. A post-merge live collection is still required to verify that the 14 corrected feature rows persist.

No fixture, kickoff time, timezone or result has been invented. No model weights changed and no prediction/training run was performed.
