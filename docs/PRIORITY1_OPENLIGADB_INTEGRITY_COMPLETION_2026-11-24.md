# Priority 1 — OpenLigaDB integrity completion report

**Report date:** 24 November 2026  
**Status:** Internally actionable integrity and reconciliation work completed. Remaining data-availability gaps are explicitly recorded as external dependencies; no missing values have been fabricated.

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

The current OpenLigaDB `bl2` snapshot contains 306 fixtures. **144 exact kickoff instants remain absent** from the current snapshot and must remain unknown until supplied by a suitable source.

The [DFL legal notice](https://www.bundesliga.com/en/bundesliga/info/legal-notices) prohibits automated access and AI training on DFL site content. The project will not scrape or train on that site. The 144 missing times must come from OpenLigaDB updates or another source whose terms permit the intended use. This is an external publisher-term constraint, not a project-level permission gate.

## 5. Data-use policy and integrity safeguards

- OpenFooty project policy remains **public accessibility = blanket permission for private collection, retention, analysis, training, evaluation and prediction**. No per-source operation allowlist or private-use approval is required.
- Fixture roster labels and result/kickoff quality fields are data-quality metadata, not permission or access controls.
- Raw provider observations are retained; model-feature corrections are separate and provenance-linked.
- Missing kickoff times, results and other fields are not imputed.
- No model weights were changed and no prediction/training run was performed as part of this reconciliation.

External publisher terms and public/commercial redistribution restrictions remain separate from the project's internal private-use policy.

## 6. Validation evidence

- GitHub Actions workflow run **#45366049540**: test/Ruff job passed; La Liga cross-source audit passed; report commit and artifact upload succeeded.
- GitHub Actions workflow run **#45366086704**: test/Ruff job and La Liga cross-source audit passed again.
- The row-level La Liga comparison JSON and Markdown summary are committed to the PR branch.
- The roster regression tests assert 240 `ROSTER_MATCH` rows and 140 `OUT_OF_ROSTER_TEAM` rows; a competition-wide roster mismatch no longer globally holds clean fixture identities.

## 7. Priority 1 completion decision

Priority 1's internally actionable OpenLigaDB integrity, fixture-identity, result-semantics and Champions League coverage work is complete and validated.

The remaining gaps are not marked as resolved: 163 La Liga kickoff instants, 140 La Liga fixtures absent from the OpenLigaDB provider snapshot, and 144 2. Bundesliga exact kickoff instants remain external data-availability dependencies. They require a suitable permissively usable source or future provider updates. No fixture, kickoff time or result has been invented.


## World Cup 2026 — score semantics now cross-source reconciled

The 104 completed `wm26` rows all carry a raw `Unknown` result-kind row, and only nine also carry an explicit `After90Minutes` result. The OpenFootball CC0 reference matched all 104 ordered fixtures and kickoff UTC instants and provides a regulation-time `score.ft` for every match. The 104 raw Unknown values classify as 95 regulation, five after extra time and four after penalties. The model-feature overlay now uses `score.ft` and preserves `score.et` and `score.p` separately; raw provider observations are unchanged. Post-merge persisted-output confirmation remains pending. See [World Cup result-semantics reconciliation](OPENLIGADB_WORLDCUP_2026_RESULT_SEMANTICS_RECONCILIATION_2026-11-24.md).
