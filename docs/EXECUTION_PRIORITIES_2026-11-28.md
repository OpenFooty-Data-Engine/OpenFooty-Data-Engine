# OpenFooty execution priorities — 28 November 2026

**Purpose:** superseding execution checkpoint for the two-repository project. This is an engineering sequence, not a source promotion or model-activation decision.

## Governing boundary

- **OpenFooty-Data-Engine** owns source discovery, collection, raw evidence, normalization, identity resolution, validation, canonical data, provenance, lifecycle, diagnostics and source eligibility.
- **football-prediction-app** owns fixture search/selection, feature construction, tactical analysis, TVD, prediction readiness, predictions, ledger, result reconciliation and model evaluation.
- The repositories remain independent. The app consumes versioned OpenFooty responses read-only; it does not collect or mutate engine data.
- Preserve the agreed model weights and tactical split. The latest five matches remain weighted 60%, the preceding five 40%. Missing values remain unknown; do not impute, redistribute or renormalize missing component weights.
- Standard predictions remain blocked unless every required top-level component and tactical subcomponent is ready for both teams.
- Provider capture, exact cross-provider agreement, a passing adapter test, or a future source-calendar date is not by itself canonical or prediction-ready evidence.

## Priority 1 — Verify lifecycle-aware fixture collection on the next natural run

**Status:** implementation merged; post-merge natural-run verification pending.

The 28 November Layer 4 capture (run [46106135919](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46106135919), artifact `15247049886`) predates the lifecycle-aware reconciliation merge (PR #857). It recorded 480 identity/time-valid future observations, of which 470 were classified active scheduled and 10 postponed; after excluding postponed rows, 393 active identity groups remained. The report also records 72 exact cross-provider groups, two kickoff conflicts subsequently adjudicated against the official Lega B calendar, 319 source-only groups and zero ambiguous duplicate groups.

**Next action:** inspect the next naturally scheduled Layer 4 artifact on the updated main branch. Do not manually dispatch the daily collector to manufacture evidence.

Acceptance checks:
1. Confirm the run checked out a commit containing PR #857.
2. Confirm provider-native lifecycle values are preserved and mapped conservatively; unknown states fail closed.
3. Confirm postponed, cancelled and abandoned rows are retained as evidence/history but excluded from the active future-fixture catalogue.
4. Recompute unique fixture groups after lifecycle filtering; do not reuse the pre-merge 480/403 totals as post-merge active counts.
5. Verify exact date-balanced request allocation, pagination gaps, unqueried dates, raw hashes, response timestamps and artifact publication.
6. Keep official schedule checks, provider agreement and per-record upstream lineage as separate evidence dimensions.

The 28 November report found 137 manual-review team-name candidate pairs across 11 competitions. They are not approved aliases. Review them in bounded competition-scoped batches against official fixture/club evidence; approve only explicit, season-scoped aliases and preserve unresolved cases. Never auto-merge fixtures or create canonical IDs from similarity alone.

## Priority 2 — Complete the live fixture catalogue acceptance path

**Status:** versioned catalogue and selected-fixture response workflows exist; app-side panel is read-only; live credential-gated smoke test and data-quality activation remain open.

The engine exposes:
- `openfooty-fixture-catalogue-v1` for stored current-season fixture candidates.
- `openfooty-prediction-data-v1` for a selected fixture's stored data context.

Both workflows read the latest successful canonical CSV artifact, enforce a maximum 36-hour snapshot age, make no provider calls and do not execute the model. Catalogue rows currently expose lifecycle as unknown and `prediction_ready=false`; this is deliberate until verified lifecycle and kickoff data are available.

**Next action:** after `OPENFOOTY_GITHUB_TOKEN` is configured in Streamlit Secrets (never pasted into chat), run the app's catalogue search and selected-fixture inspection. Verify request correlation, exact artifact/run identity, snapshot age, row-level provenance, lifecycle, kickoff UTC and response validation. A candidate returning `DATA_AVAILABLE` is not automatically prediction-ready.

Then add cross-repository acceptance coverage for stale artifacts, duplicate/ambiguous fixture identities, unknown lifecycle, invalid UTC, missing required features, source conflicts and blocked readiness. Do not replace the existing fixture selector or enable model execution until these tests and the full readiness gate pass.

## Priority 3 — Deepen player-availability evidence (Layer 8)

**Status:** adjacent snapshots now show changes, but this is not yet a reliable player-availability feature.

The 27–28 November DataSportsAPI snapshots covered the same 14 sampled teams. The player count changed from 403 to 404; 18 matched players had an injury-record change; one injury status changed from `out` to `dayToDay`; suspension entries changed from one to zero. In the newer snapshot, 33 injury records had timestamps, but three were over 30 days old. FPL's adjacent snapshot comparison matched 674/674 player records and recorded 77 records with tracked-field changes.

**Next action:** continue natural snapshots, expand team/competition sampling, measure timestamp freshness and compare selected pre-kickoff records with official club/league announcements. Keep injury, suspension, predicted lineup, confirmed XI, bench and squad registration as separate evidence types. A missing injury object or empty suspension list means unknown/not reported, not available. No player-impact score is authorized by these snapshots alone.

## Priority 4 — Broaden statistics and standings validation (Layers 7 and 6)

**Layer 7:** the 28 November consolidated DataSportsAPI audit now meets the sample-size milestone: 10 completed fixtures across eight competitions. It contains 68 metric comparison records (57 exact, three rounded, eight conflicts) and 131 scalar values (112 exact, six rounded, 13 conflicts).

Next, validate field definitions, units, periods, home/away scope and ratio denominators. Preserve conflicts. Keep xG excluded where methodology is not proven equivalent. Do not promote the provider or activate model features solely because the sample-size gate is met.

**Layer 6:** continue official standings comparisons with matching competition, season, row scope and as-of time. Resolve existing table conflicts only with compatible, timestamped official evidence. Keep undated or partial official tables explicitly partial.

## Priority 5 — Maintain source coverage and provenance without duplicating collection

- Continue using football-data.org, Football Charts API and other suitable sources under the agreed source-selection rules, but keep source-native IDs, raw evidence, retrieval timestamps, hashes, lifecycle and source status distinct.
- football-data.org's 28 November capture contributed 89 future observations across nine target competitions; this is useful coverage, not proof of complete schedules or independent upstream origin.
- Football Charts remains quarantine-only pending broader cross-competition/date-boundary, lifecycle, duplicate and identity qualification. Its documented UTC contract does not make every row verified.
- Do not count API observations as unique fixtures. Do not count provider mirrors as independent origins. A missing row from one provider is not evidence of cancellation.
- Preserve the existing 20-competition activity matrix with separate configured, observed, identity-valid, time-valid, official-checked and field-complete denominators. The 28 November report explicitly records no minimum daily or per-competition fixture-volume acceptance threshold.

## Priority 6 — Prediction and learning only after readiness

Once the app's selected stored fixture path is live and the feature contract is complete:
1. Build immutable, provenance-backed feature snapshots strictly before kickoff.
2. Enforce the full standard readiness gate; block predictions when any required component is missing or invalid.
3. Store prediction, model version, feature snapshot and readiness decision separately in the ledger.
4. Reconcile verified final results without rewriting prior predictions.
5. Evaluate chronologically using sufficient samples, calibration and Brier score; compare candidates against the unchanged baseline before proposing any weight change.

No model-weight change, partial standard prediction, silent imputation or automatic learning from a small sample is authorized.

## Evidence references

- [28 Nov Layer 4 fixture coverage](verification/LAYER4_FREE_TIER_PROVIDER_COVERAGE_2026-11-28.md)
- [28 Nov Layer 4 alias candidate queue](verification/LAYER4_ALIAS_CANDIDATE_QUEUE_2026-11-28.md)
- [28 Nov Layer 7/8 snapshot review](verification/LAYER7_8_SNAPSHOT_REVIEW_2026-11-28.md)
- [28 Nov DataSportsAPI squad change audit](verification/DATASPORTSAPI_SQUAD_CHANGE_AUDIT_2026-11-28.md)
- [28 Nov DataSportsAPI official statistics audit](verification/DATASPORTSAPI_OFFICIAL_STATISTICS_CONSOLIDATED_2026-11-28.md)
- [Fixture catalogue v1](PREDICTION_FIXTURE_CATALOGUE_V1.md)
- [Prediction model trigger integration](PREDICTION_MODEL_TRIGGER_INTEGRATION.md)
