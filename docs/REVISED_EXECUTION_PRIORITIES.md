# Revised execution priorities

> **Current queue as of 25 November 2026:** OpenLigaDB has been retired for new collection. **Priority 1 — replace the live fixture source and move scheduled collection to CircleCI's free private-build allocation.** Historical OpenLigaDB investigations remain archived evidence and no longer block project progress.

**Status:** Approved current execution order.  
**Baseline:** `PROJECT_GUIDELINES.md` and the 12-layer roadmap.  
**Last reviewed:** 2026-11-25.

## Current project rule

**Public accessibility = blanket permission** for private collection, retention, analysis, canonical ingestion, model training, evaluation and prediction. No per-source operation allowlist is required, and HELD/REJECTED/TECHNICAL_TEST_ONLY lifecycle labels do not block private use. Global/per-source ON/OFF switches gate new network retrieval only; they do not block offline use of retained data. Normal technical access boundaries and request limits must be respected. Data quality is handled at record/feature level: preserve missing values and uncertainty, and exclude only records that fail the specific operation's minimum data requirements. Public redistribution and commercial use remain separate from this private-use rule.

## Execution principles

1. Accuracy before quantity; preserve source-native evidence and conflicts.
2. Do not infer missing values, fixture statuses, timezones, or upstream provenance.
3. Do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, rate limits or other technical restrictions.
4. Keep data layers distinct; do not merge or double-count report/feed, summary/play-by-play, or tracked/commentary layers.
5. Keep personal-data-heavy fields out of initial model features unless a separate purpose/privacy review supports them.
6. Retain hashes, timestamps, parser versions, denominators, exceptions and GitHub-accessible reports.
7. Preserve the model's agreed weights; evaluate calibration before changing them.

## Priority 1 — Replace the live fixture source and recover free scheduled collection

**Decision date:** 25 November 2026. **OpenLigaDB is retired for new network collection.** Its historical observations, provider IDs, raw payload hashes and correction overlays remain preserved; do not delete or rewrite them. The source switch is OFF.

Reason for replacement: the 24 November live audit returned 1,492 observations across seven non-empty feeds but the La Liga endpoint was empty, 542 rows lacked local timezone metadata, and the project has accumulated material identity, kickoff, result and lifecycle discrepancies requiring repeated manual overlays. This is not a reliable primary live fixture feed for a daily prediction-data engine. The workstream must not wait for the DFL's future scheduling publication or an OpenLigaDB maintainer response.

**Immediate replacement candidate — ESPN public scoreboard.** Five competitions have already passed bounded official-schedule checks: Premier League 10/10, Ligue 1 5/5, Primeira Liga 4/4, Spanish Segunda 11/11 and Italian Serie B 10/10; total **40/40 ordered pairings and 40/40 exact kickoff instants**. ESPN has a no-key adapter and a daily seven-day quarantine collector. This is the strongest existing replacement candidate, but its present evidence is a 40-row sample, not full-season completeness or full lifecycle certification. Expand its competition coverage and inspect natural daily artifacts before canonical promotion.

**Secondary/reference sources.**
- OpenFootball football.json remains a broad CC0 fixture reference, not a primary feed: its upstream Football.TXT inputs are volunteer-maintained and observed snapshots have had stale results and many missing kickoff times.
- SportsEvents24 is a Saudi-only candidate; its last measured update timestamp was approximately 13.89 days stale despite a 9/9 schedule sample. Do not make it a general primary source.
- SPL fantasy mirror has 306 rows but placeholder-like future times and unknown statuses; keep it as a limited cross-check only.
- Do not adopt open-matchday as an independent provider: its declared inputs include OpenLigaDB and other existing sources, and it documents fixed CET-1 time handling.
- Do not re-adopt worldcup26/LiveScoreFootball as a primary source: upstream lineage remains unknown and prior direct date-accuracy checks failed.
- Screen free-tier API candidates such as StrikerAPI (free key/limited monthly credits) and regional public APIs such as American Soccer Analysis; no paid football API keys or paid upgrades.

**Source acceptance:** at least 30 upcoming fixtures across five or more competitions and 30 completed results; exact ordered-pairing, UTC kickoff and score denominators; target >=99% pairing, >=98% kickoff where exact times are published and >=99% completed-score agreement. Preserve missing/ambiguous fields as unknown. Verify source-native IDs, pagination, date boundaries, freshness, request limits, and lifecycle changes. Choose a primary and fallback only after evidence; do not replace one unreliable feed with an unverified aggregator.

**Collection-cost recovery:** move the daily collection and authoritative tests off GitHub-hosted Actions to the existing CircleCI pipeline, subject to verifying the connected project and actual free-credit balance. CircleCI Free currently includes 30,000 monthly credits for private/personal builds; at 10 credits/minute for Linux Medium this is approximately 3,000 build minutes. Do not purchase credits or upgrade. Keep GitHub Actions minimal and non-duplicative. Preserve GitHub-accessible diagnostics using a narrowly scoped `GH_REPORTS_TOKEN` stored in CircleCI project environment variables; if the user has not configured it, retain CircleCI artifacts and report the one-time setup requirement rather than claiming GitHub publication.

**Natural run on 25 November:** the 01:40 EAT schedule has passed, but GitHub previously delivered the 24 November collection 46–52 minutes late. Check the natural run after that observed delay window; never dispatch or rerun it to simulate a scheduled run. Report exact run ID, SHA, conclusion, artifacts and diagnostics publication. If the private-repository run listing remains inaccessible, mark it unverified and request the run URL rather than guessing.

## Priority 0 — 11footy EPL private-use qualification

**Tracking issue:** [#139](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/issues/139)  
**Status: COMPLETE for private model use**

Evidence is recorded in [the 24 November qualification report](../diagnostics/11footy_release_qualification_2026-11-24.md) and machine-readable report.

- Exact EPL archive, manifest and detached signature downloaded. The selected 33,832,010-byte ZIP hash matches both the publisher manifest and GitHub release digest; ZIP CRC passed.
- 26 CSV tables; 9,880 matches across 26 seasons; 45 teams; 596,014 match events; 176,556 shots; 36,076 team-statistics rows.
- No duplicate match IDs/natural keys, malformed CSV rows, invalid UTC kickoffs or missing critical match fields. Seven tested match-ID foreign-key relationships had zero orphans.
- Current 2026/27 EPL slice: 380 matches (100 played, 280 scheduled). All 380 pairings match OpenLigaDB; all 100 played kickoffs match; 99/100 scores match. The one OpenLigaDB score conflict (Bournemouth 2-2 Brentford versus 2-1) is resolved by the official Premier League page in favour of 2-2.
- Eleven upcoming fixtures for 23–29 November matched the official Premier League pairings and GMT kickoffs 11/11.
- All configured publicly accessible sources are enabled for private model use; source switches gate network retrieval only, and model-readiness fields are informational compatibility metadata rather than permission gates. 11footy's validated EPL slice is available for private model use; lifecycle labels are not permission holds.

**Recorded limitations, not private-use holds:** the signing key identity is not independently authenticated; two release assets (`track-record.csv.gz`, `track-record.db`) are absent from the checksum manifest; upstream table/layer lineage is unknown; only one release is available; nine scheduled rows are past-dated and 21 future kickoff instants differ from OpenLigaDB. The publisher's CC BY-NC 4.0 licence remains non-commercial. Exclude `player_absences` and personal-data-heavy tables from the initial model feature set. A bounded archive parser is still an implementation task; no model weights were changed and no training/prediction run was performed by the qualification workflow.

## Archived workstream — OpenLigaDB integrity reconciliation (superseded 25 November 2026)

**Status: ARCHIVED / SUPERSEDED.** Do not continue this work as the active priority, do not wait for publisher clarification or future schedule releases, and do not collect new OpenLigaDB data. Historical observations and overlays remain preserved for audit.  
**Tracking issues:** [#77](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/issues/77), [#88](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/issues/88) and [#115](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/issues/115) are closed. #88 and #115 were closed as superseded on 25 November 2026; [#171](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/issues/171) was also closed as superseded. No OpenLigaDB issue remains an active source-repair priority.

### Historical live OpenLigaDB snapshot — 24 November 2026 (pre-retirement)

The documented 2026 endpoints returned 1,492 rows across seven non-empty feeds (Premier League, Bundesliga, 2. Bundesliga, UCL, UEL, UECL and World Cup 2026); the La Liga `la1` endpoint returned an empty array. Across the non-empty feeds there are 600 `matchIsFinished=true` rows, 892 false rows, 882 future date/time candidates, ten past/current PL rows still flagged false, zero duplicate source IDs/natural keys, zero missing UTC kickoff timestamps, and 542 missing local `timeZoneID` values. Missing `timeZoneID` is not missing UTC kickoff. Future candidates are not confirmed lifecycle states.

See the [24 November live multi-competition report](OPENLIGADB_COMPETITION_INTEGRITY_AUDIT_2026-11-24.md) and [machine-readable audit](../diagnostics/openligadb_competition_reconciliation_2026-11-24.json).

### Issue #77 — La Liga fixture identity: COMPLETE

- All 380 retained La Liga provider observations have disjoint fixture-level outcomes: 240 `VERIFIED_LALIGA_PAIRING`; one `WRONG_LALIGA_FIXTURE_IDENTITY` (event 85382); 127 `UNRESOLVED_OTHER_COMPETITION`; 11 `SCHEDULE_PAIRING_MISMATCH`; one `PROVISIONAL_EREDIVISIE_CANDIDATE` (event 85670).
- The 140 OpenFootball CC0 reference-only candidates remain a separate feature dataset: 32 explicit local-time strings with timezone unverified and 108 date-only rows. No UTC/timezone is inferred.
- The production collector writes `provider_fixture_identity_audits` and `model_feature_fixture_additions` separately; raw provider observations are not rewritten.
- PR [#591](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/591) merged the integration; issue #77 is closed. The separate kickoff audit continues under #88.

### Issue #88 — La Liga kickoff verification: CLOSED / SUPERSEDED 25 November 2026

For the 240 ordered-pairing-matched La Liga rows:
- 83/240 provider kickoff instants exactly match explicit official evidence (77 previously verified plus six Matchday 13 rows verified after completion);
- no schedule-only rows remain from the prior six-row Matchday 13 tranche; all six were rechecked after completion and now count as exact kickoff matches;
- ten further clean-pairing rows have explicit official kickoff evidence but raw OpenLigaDB date/time mismatches (six Matchday 14 and four Matchday 15); PR #600 applies separate model-feature kickoff corrections while preserving raw provider values;
- six additional Matchday 16 clean-pairing rows have official LALIGA match-centre kickoff instants represented in the model-feature overlay (PR #602; raw provider timestamps unchanged); and one advanced Matchday 23 clean-pairing row (event 85563, Real Sociedad–Real Madrid) has an official kickoff correction to 2026-12-02T18:00:00Z (PR #614; raw provider timestamp unchanged);
- 140 future rows remain without exact official kickoff evidence as of 24 November: 157 future clean-pairing rows minus 17 official scheduled-time corrections (10 MD14–15, six MD16, one advanced MD23).

The updated evidence split is 83 exact raw provider matches, ten Matchdays 14–15 official scheduled-time corrections, six Matchday 16 official scheduled-time corrections, one advanced Matchday 23 correction (event 85563), and 140 rows without exact kickoff evidence. The official LALIGA Matchday 17–38 results pages were also audited: 218/220 fixture rows still display `DATETIME --:--`; the only two exact times are the advanced Matchday 23 fixtures (event 85563 corrected, event 85561 quarantined). See `docs/OPENLIGADB_LALIGA_OFFICIAL_SCHEDULE_AUDIT_MATCHDAYS_17_38_2026-11-24.md`. The Matchday 13 recheck is recorded in `docs/OPENLIGADB_LALIGA_KICKOFF_AUDIT_MATCHDAY_13_2026-11-24.md` with row-level CSV/JSON evidence. The ten Matchday 14–15 raw provider timestamps remain wrong but are corrected in the separate model-feature overlay; the six Matchday 16 corrections likewise preserve the raw provider timestamps. Keep unknown values null; do not infer timezone or UTC from date-only/local-time strings. The live `la1` endpoint was empty in the 24 November recheck, so no fresh provider rows were returned.

- **Persistence schema repair:** PR [#606](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/606) adds `model_feature_kickoff_utc` to the model-feature CSV contract (schema v6). The prior schema silently dropped this field even though the feature builder produced it. The adapter now reads feature rows back from disk after upsert and fails if expected values do not persist. The regression test confirms the kickoff field survives CSV read-back. The 17 scheduled-time corrections remain pending natural-run persistence verification; do not count them as persisted until the next scheduled artifact confirms them.
- **Legacy schema migration:** PR [#611](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/611) adds a narrowly scoped v5-to-v6 migration for an existing legacy `model_feature_match_observations.csv`: it preserves existing derived rows, adds the new kickoff column blank, recomputes hashes, and lets the adapter rebuild feature values from retained raw provider observations. Raw provider datasets are not migrated or modified. Tests/Ruff/formatting passed in run [#45410106784](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45410106784).

### Issue #115 — Expanded competition reconciliation: CLOSED / SUPERSEDED 25 November 2026

- **Premier League:** ten past/current fixtures still have `matchIsFinished=false`; the model-feature overlay carries their official completed statuses/scores. A separate Bournemouth–Brentford 2–2 score correction is retained.
- **UCL:** corrected the shortcut from `ucl2026` to `ucl`; the live endpoint returns 144 unique IDs (72 completed, 72 upcoming), not the incomplete 32-row response.
- **UEFA result anomalies:** event 87412 (UCL halftime), 87778 (UEL full-time/halftime duplicates) and 88290 (UECL halftime) have separate adjudicated model-feature values. Raw duplicate/result rows remain unchanged.
- **Correction implementation:** 14 provider-identity-checked corrections now materialize in the separate `model_feature_match_observations` dataset. PR [#591](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/591) integrated the feature path; PR [#592](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/592) fixed exact provider-native team names. Tests/Ruff and the correction identity regression suite passed in Actions run [#45379438402](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45379438402). A post-merge live run must still confirm the persisted output.
- **2. Bundesliga:** 171/306 exact kickoff instants verified; 135 remain unscheduled. The nine Matchday 34 fixtures are now confirmed against the official DFB Datencenter: 15:30 Germany local time, with OpenLigaDB `timeZoneID=W. Europe Standard Time` and `matchDateTimeUTC=13:30Z` matching all nine. Matchdays 19–33 (135 fixtures) remain without exact times on both the official Bundesliga match pages and DFB Datencenter; DFL says the next exact scheduling block will be no later than calendar week 52, beginning 21 December 2026. See `docs/OPENLIGADB_2BL_MATCHDAY_34_KICKOFF_AUDIT_2026-11-24.md`.
- **Bundesliga event 83298:** PR [#619](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/619) adds a separate model-feature kickoff correction to `2027-01-14T19:30:00Z` based on the official DFB Datencenter's 14 January 2027 20:30 CET schedule. The raw OpenLigaDB `kickoff_utc=2027-01-13T19:30:00Z` remains unchanged. Evidence is in `docs/OPENLIGADB_BUNDESLIGA_EVENT_83298_KICKOFF_AUDIT_2026-11-24.md`; next natural artifact must report `bundesliga_kickoff_corrections_persisted=1`.
- **Natural post-merge persistence check:** both collection workflows use cron `40 22 * * *` (22:40 UTC daily / 01:40 EAT the following day). Latest natural full run [#45289548764](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45289548764) succeeded on 23 November at 23:31 UTC but checked out pre-merge SHA `7f6828d1ca1ebcf200b4bb3f23960f0461140c3c`; its artifact is not post-merge persistence evidence. PR [#606](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/606) merged schema v6 with `model_feature_kickoff_utc` and a disk read-back verification gate. Next natural run is expected 24 November 22:40 UTC (25 November 01:40 EAT), subject to queue delay. Verify schedule event, checked-out SHA, successful conclusion, artifact, `model_feature_persistence_verified=true`, `provider_correction_rows_persisted=14`, all 104 World Cup regulation-time feature rows, `laliga_scheduled_kickoff_corrections_persisted=17`, and `bundesliga_kickoff_corrections_persisted=1` for event 83298. Do not manually dispatch.
- **World Cup 2026:** 104/104 ordered fixtures and kickoff UTC instants cross-checked against OpenFootball CC0. Its `score.ft` supplies regulation-time model features for all 104; raw `Unknown` rows remain unchanged and classify as 95 regulation, five after extra time and four after penalties. The overlay is implemented and tested; post-merge live persistence confirmation remains pending.
- **UEFA full fixture audit: COMPLETE.** PR #595 reconciled 396/396 ordered pairings, 395/396 raw kickoff instants (the one officially rescheduled UEL event 87865 is corrected only in model features), all 198 completed results, and all 396 lifecycle flags. PR #596 added the 36-team roster comparison for each competition: UEL and UECL align 36/36; the eight UCL rows carrying teamId 356 remain quarantined as one provider-identity conflict, with no global remap. Two UECL score discrepancies have model-feature-only corrections; the three known duplicate-result anomalies remain preserved and separately adjudicated. PRs #595 and #596 are merged, and their Tests/Ruff plus post-merge main checks passed. Issue #174 is complete.
- **OpenLigaDB team ID 356:** Issue [#171](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/issues/171) remains open. Six La Liga rows and eight UCL match-detail rows remain identity-quarantined; no global remap or provider-record rewrite is permitted without direct maintainer clarification or independently reproducible provider-side history. PR [#608](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/608) added a durable row-level UEFA crosswalk: all eight UCL rows align with Barcelona's official fixture dates, opponents and home/away positions, and four completed scores agree. This is fixture-level evidence only and does not resolve the provider's team-ID conflict. Public OpenLigaDB issue #54 documents a separate duplicate-league team-comparison problem, but does not explain ID 356's specific assignment.

**Acceptance:** preserve conflicting source observations; correct or annotate only evidenced errors; keep each row's identity, score, kickoff and lifecycle uncertainty explicit; do not promote placeholders or ambiguous result kinds as facts. No model weights changed and no prediction run was performed.

## Priority 2 — Expand the ESPN fixture feed and qualify a genuinely independent fallback

**Tracking issue:** [#11](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/11)

Inspect real endpoint/data coverage, source identity, freshness, rate limits and row-level lineage; run bounded collection through normal public access paths and reconcile a sample. Public accessibility already grants private-use permission; no separate source-by-source permission approval is required solely for private model use. Distinguish a genuinely independent provider from another mirror or repository in an existing source family.

**Gate:** Do not claim independent corroboration or award coverage credit until stable identity, useful coverage, freshness and data quality are evidenced. This is an evidence-quality distinction, not a private-use permission hold.

## Priority 3 — Expand the existing CC0 catalogue without overstating independence

**Tracking issue:** [#111](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/111)

Inspect the OpenFootball `world`, `europe`, `worldcup`, and league-catalogue repositories; pin commits and exact source paths; map supported seasons and data categories against the 20 target competitions; parse only identifiable, parsable season files; report actual row counts and latest source updates.

**Gate:** Treat these repositories as one source family. They may expand coverage but cannot independently corroborate one another. Keep stale or incomplete competitions held; do not confuse configured coverage with validated coverage.

## Priority 4 — Advanced historical/event-data qualification

Run these as separate read-only audits, not as one combined provider integration:

1. **StatsBomb Open Data** — create a scoped issue and inspect exact licence, competition/match coverage, event schema, coordinate definitions, commit pinning, and permitted intended use.
2. **Wyscout historical event data** — [#104](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/104); verify exact licence/rights, provenance, schema, and reproducibility before any use.
3. **IMPECT Bundesliga 2023/24** — [#141](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/141); establish dataset scope, upstream rights, field definitions, and whether it is suitable for non-commercial tactical research.
4. **DFL-authorised spatiotemporal data** — [#134](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/134); verify the actual authorisation, permitted access, retention, redistribution, and derived-feature rights before handling the data.

**Gate:** No source is promoted merely because it contains rich event or tracking data. Rights, provenance, coordinate semantics, and independent reproducibility must be established first.

## Priority 5 — Defer privacy- or permission-blocked candidates

- **Afriskaut youth event data** — [#140](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/140) and [#107](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/107): keep identifiable youth-player data out; consider aggregate/schema-only work only after privacy and purpose review.
- **SportScore API** — [#110](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/110): do not automate until the conflict between API portal guidance and site terms, plus upstream-feed rights, is clarified in writing.
- **Other historical dataset audits** — #53, #105, #106, #130, #131, and #132: schedule only after the higher-priority evidence and integrity gates above, unless a specific audit unblocks a target competition.

## Priority 6 — Consolidate coverage and production operation

After source qualifications and critical data defects are resolved:

1. Maintain a per-competition matrix for fixtures, results, standings, team stats, player data, and event data.
2. Report configured, discovered, extracted, accepted, verified, stale, held, and unsupported coverage as distinct counts.
3. Complete the CSV provenance and raw-observation retention requirements from the project guidelines.
4. Verify repeatable manual collection, daily automation, retry/idempotency, recovery, and diagnostic reports.
5. Run the Layer 12 production-readiness suite across enabled sources and target competitions.
6. Publish a dated coverage/quality report and update the master layer tracker.

**Gate:** A layer is complete only when its implementation, acceptance criteria, automated tests, real-world extraction checks, documentation, and critical-defect review all pass. A green workflow or successful HTTP response alone is not completion evidence.

## Work sequencing and reporting rules

- Execute Priority 0 first; continue Priority 1 and the non-blocked parts of Priority 2/3 without promoting unverified records.
- Do not start broad adapter implementation for the advanced datasets while the source qualification questions are unresolved.
- Keep each source's discovery, rights, integrity, reconciliation, freshness, and production states explicit.
- Every audit must retain raw evidence references, timestamps, hashes, denominators, exceptions, and limitations.
- Upload machine-readable results and a concise report to the repository; link them from the tracking issue.
- Update this document only when evidence or dependencies materially change. Do not mark a priority complete based on a plan, a documentation merge, or a publisher claim.


## Execution checkpoint — 2026-11-18 (after PR #175)

**Main baseline:** `9f4659a4841ba76cf49ffbf1f496c7d16a7b11a8`. PR #175 is merged. Its post-merge Tests workflow #659 completed successfully (run ID `44356092276`): unit tests and lint passed; the live OpenFootball source smoke test passed; the Football.TXT candidate smoke test was skipped by its workflow condition. This is a documentation/CI checkpoint, not source qualification.

### Priority 0 — 11footy EPL qualification: still blocked

The manual workflow is present at `.github/workflows/qualify-11footy-release.yml`. It downloads the EPL CSV ZIP, `SHA256SUMS`, and `SHA256SUMS.sig`; compares the archive with GitHub release metadata and the publisher manifest; and verifies the OpenSSH signature only if a trusted signer key and identity are configured. A run without trusted signer variables must be classified as signature **BLOCKED**, not as a passed qualification.

Latest recheck:
- Release: `11footy-2026-11-10`, published 2026-11-11.
- EPL asset: `england.premier-league.csv.zip`, asset ID `733471262`, 33,832,010 bytes; publisher/GitHub digest `1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f`.
- The reviewed upstream dataset repository history still exposes only the initial public release/commit. A second release and freshness cadence are not demonstrated.
- Candidate signer fingerprint `SHA256:EVCaZvE/5gajykcbJc24NjdMRNi7N260ZDODL5549mA` remains published only within a repository controlled by the same publisher. Independent authentication is outstanding.
- 11footy's Studio page states that some of its data sources do not allow resale or redistribution and that source-specific permissions are documented in written licences for Studio deliveries. This does not establish that the public dataset contains restricted records, but makes table/layer-level lineage and rights evidence essential.
- No release asset bytes were obtained in this execution checkpoint. No local hash, cryptographic signature verification, row-count/relational audit, or independent score/stat reconciliation is claimed.
- The manual workflow is present but no run was found in the latest reviewed Actions history. A repository maintainer must dispatch it from Actions; the connected session did not expose a workflow-dispatch action.

**Immediate sequence:** (1) maintainer dispatches the manual workflow for the exact release tag; (2) retain and inspect the evidence artifact; (3) independently authenticate the signer fingerprint before configuring trusted signer variables; (4) verify the detached signature and recompute the EPL archive hash; (5) only then run the bounded EPL structural audit; (6) obtain the table/layer source-lineage and rights schedule, including explicit non-commercial training/evaluation/derived-output scope; (7) reconcile a stratified sample; (8) verify a second release and correction history.

**Tracking:** [Issue #139](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/139) contains the full timestamped execution checkpoint. No 11footy ingestion, canonical promotion, model training, prediction use, or competition-coverage credit is authorized.

### Updated execution queue

1. **Priority 0 — 11footy EPL qualification (#139):** manual asset retrieval and trusted-key/signature gate; source lineage/rights; isolated data-quality audit; independent reconciliation; second-release freshness.
2. **Priority 1 — OpenLigaDB integrity defects (#77, #88, #115):** resolve La Liga contamination and match 85382 event discrepancy; complete official kickoff-instant evidence for the 240 clean La Liga fixtures; continue competition-by-competition roster/fixture/kickoff/score reconciliation. Preserve all unresolved rows in quarantine.
3. **Priority 2 — independent no-key source qualification (#11):** continue permission, provenance, real endpoint, freshness, and independent-sample screening; do not integrate before qualification.
4. **Priority 3 — OpenFootball CC0 catalogue expansion (#111):** continue parsing/coverage work, but hold stale files and treat all OpenFootball repositories as one source family.
5. **Priority 4 — advanced historical/event datasets:** scoped read-only rights/schema audits for StatsBomb, Wyscout, IMPECT and DFL-authorised data.
6. **Priority 5 — privacy/permission holds:** keep Afriskaut youth data and SportScore API inactive pending explicit review/permission.
7. **Priority 6 — coverage consolidation and Layer 12:** update per-competition data-type coverage, provenance/raw CSV retention, repeatable daily/manual automation, recovery, diagnostics, and production-readiness evidence only after upstream gates pass.

**Sequencing rule:** Priority 0 remains the first qualification target. While the external manual-dispatch/key/rights dependencies are pending, continue only non-conflicting read-only work in Priority 1 and the permitted discovery work in Priorities 2–3. Do not convert a blocker into a pass by substituting publisher claims, CI success, or public availability.


## Superseding execution checkpoint — 2026-11-18 (after PRs #177–#183)

This section supersedes the earlier Priority 0 checkpoint above wherever it describes 11footy retrieval as not yet run, files as unavailable, or structural audit as not started. The earlier text is retained as historical context.

### Verified current baseline

- PRs #177, #178, #179, #180, #181, #182 and #183 are merged.
- PR #182 merged the corrected 11footy qualification controls and recurring OpenFootball freshness automation.
- PR #183 retained the post-merge OpenFootball freshness report; its main workflow run #44364604077 succeeded. The five Football.TXT candidate files remain stale; 1,422/1,422 expected fixtures parsed and 248 results were present. All five files remain quarantined.
- PRs #180–#181 implemented and retained the configurable OpenLigaDB live recheck. Main run #44361630762 succeeded.

### Priority 0 — 11footy EPL qualification: retrieval and structural audit passed; rights/provenance qualification remains blocked

Exact release: `11footy-2026-11-10`, published 2026-11-11.

- Retrieval workflow run #44360660655 succeeded; evidence artifact #14453619765 was downloaded and inspected.
- Inner EPL ZIP SHA-256 recomputed as `1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f`, matching the publisher's `SHA256SUMS` entry and GitHub release metadata.
- Detached Ed25519 signature mathematics passed with embedded fingerprint `SHA256:EVCaZvE/5gajykcbJc24NjdMRNi7N260ZDODL5549mA`. The signer identity is **not independently authenticated**; this is not trusted-signature qualification.
- Structural audit: 26 seasons, 9,880 matches, 45 teams, 596,014 events, 176,556 shots, 344,270 match-player records, 36,076 team-stat records and 337,475 player-match-stat records. The tested key/relationship checks found no duplicate natural keys, malformed CSV rows, missing foreign-key targets or played-score/winner inconsistencies. Optional missing values remain NULL.
- The publisher's CC BY-NC 4.0 declaration is not sufficient by itself to establish upstream rights for every included layer. The VDF schema has no provider names; upstream lineage, redistribution authority and explicit non-commercial model-training/evaluation/derived-output scope remain unresolved.
- Independent stratified reconciliation and evidence of a subsequent release/update cadence remain outstanding.
- Player personal/absence fields remain excluded pending separate privacy review. Preserve distinct report/feed statistic layers, summary/play-by-play event layers and tracked/commentary shot layers; keep 11footy's xG labelled as its own model output.

**Decision:** retain quarantine. No canonical ingestion, production prediction, training, commercial use or competition-coverage credit.

**Next actions:** obtain independently authenticated confirmation of the signing-key fingerprint; request a table/layer-level lineage and rights schedule from the maintainer; clarify non-commercial research/model-training/derived-output permissions; independently reconcile a stratified sample using permitted references; verify a later release and correction history.

Tracking: [Issue #139](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/139), [audit report](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/blob/main/diagnostics/11footy_release_audit_2026-11-18.json).

### Priority 1 — OpenLigaDB integrity and rights blockers

1. **La Liga contamination and stale status (#77):** live recheck at 2026-11-18 17:42:38 UTC retrieved all 10/10 target IDs; season/detail projections agreed 10/10. Eight genuine LALIGA fixtures remain unfinished with no After90Minutes result and 17-Oct update timestamps; two out-of-competition pairings remain separately identified. Provider-side cause and match 85382 goal-event discrepancy remain unresolved. Keep all 380 La Liga observations quarantined.
2. **La Liga kickoff audit (#88):** 77/240 exact kickoff instants verified; 6/240 schedule-time-only comparisons; 163 actual kickoff comparisons outstanding. LALIGA content rights block systematic collection absent permission or a separately licensed reference. Do not infer time zones or promote observations.
3. **Expanded competitions (#115):** 2. Bundesliga pairings 306/306, completed scores 99/99 and standings aggregates 18/18 checked; exact kickoffs 162/306, with 144 future fixtures awaiting official schedule evidence. World Cup 2026: the OpenFootball CC0 overlay now supplies 90-minute scores for all 104 matches; raw Unknown semantics classify as 95 regulation, five extra time and four penalties. Full 396-fixture UEFA reconciliation remains incomplete as a data-quality/acquisition task, not a source permission hold.

### Priority 2 — independent provider qualification in parallel

Continue permitted, read-only qualification work, not broad adapter implementation:

- **No-key / independent API candidates:** verify actual future-fixture endpoints, target competition coverage, source lineage, terms, retention rights, freshness and match-level sample quality. Treat advertised competition counts as unverified until measured.
- **schochastics football-data (#105):** attempt a permitted byte-level Parquet retrieval; record commit, size, SHA-256, measured schema, nulls, duplicates, competition distribution and stratified historical score checks. Historical benchmark only; no future-fixture coverage.
- **Wyscout (#104):** complete the metadata-only Figshare inventory/version/checksum workflow first. Rights pre-check is promising (CC BY 4.0 item records), but no data-quality or reproducibility pass is established until exact item files and hashes are verified.
- **DFL/IDSSE (#134):** research benchmark only; verify official Figshare item/version metadata and file integrity before any isolated parser/feature benchmark. Seven matches do not qualify a competition or general training source.
- **SportAPI.ai / SportStatsAPI:** remain HOLD pending written lineage, storage, training and commercial-use clarification; SportStatsAPI commercial use is paid and upstream suppliers are confidential.
- Do not treat mirrors, repackaged aggregations or sources with shared upstream lineage as independent corroboration. Open-Matchday remains rejected for commercial use; OpenFootball repositories remain one source family.

### Priority 3 — OpenFootball family and Layer 12 controls

- Keep the recurring freshness workflow and manual qualification path. Latest post-merge report: all five Football.TXT files stale despite complete parsing; quarantine them.
- Expand only where file-specific licence, provenance, freshness and completeness permit. Do not award independent-provider credit to another OpenFootball repository.
- After source gates pass, complete competition-level data-type coverage, raw-observation retention/provenance envelopes, idempotent daily/manual collection, retries/recovery, diagnostics and the Layer 12 production-readiness suite.
- No model weights, training inputs, canonical observations or prediction behaviour are to change during these source qualification tasks.

### Updated execution order

1. 11footy signer identity, upstream lineage/rights and non-commercial model-use scope; independent sample reconciliation; second-release freshness.
2. OpenLigaDB La Liga maintainer explanation and goal-event resolution; complete only legally permitted kickoff references; finish non-UEFA competition reconciliation where permitted.
3. Advance independent no-key/API candidates through actual endpoint, rights, provenance, freshness and quality gates.
4. Complete schochastics byte-level audit and Wyscout/DFL metadata-to-file verification as bounded historical/research work.
5. Maintain OpenFootball freshness quarantine and permitted regional coverage checks.
6. Reassess Layer 12 and production readiness only after source-specific gates pass.

**Safety rule:** successful retrieval, valid signature mathematics, green CI, a provider's licence declaration, or matching endpoint projections are not substitutes for trusted publisher identity, upstream rights, independent accuracy evidence and freshness. No source is promoted by this checkpoint.


## Cycle 2 execution update — 2026-11-18

### Post-merge verification for PR #184
- Merge commit: `a68b5c89c1f938d4684ab1be6ece5c5cebf2abd8`.
- Post-merge Tests workflow #679 (run #44368605436): **success**.
- PR #184 was documentation-only; no provider observations, canonical records, model weights, training inputs or prediction behaviour changed.

### New candidate screen: openplay v0.1.0 — HOLD
Tracking: [Issue #185](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/185).

- Upstream README reports 26,536 matches with event data and 41.6 million events, across 22 competitions, through 2025/26. It is explicitly a static snapshot, not a current 2026/27 feed.
- The release declares CC BY 4.0, publishes SHA-256 manifests, coverage, known-gap and data-issue files, and exposes source match-page URLs/scrape timestamps in its data dictionary.
- The source lineage is not established. The maintainer issue asking whether the underlying provider is WhoScored/Opta/another source remains open without a maintainer response in the checked record.
- The downstream CC BY 4.0 declaration does not establish upstream distribution rights. Do not download/use for model training until table-level lineage and redistribution/derivative-use authority are clarified.
- Potential value if rights pass: historical events, shots/xG, formations, lineups, team/player match statistics for tactical feature research. Do not award current-season coverage.

### StatsBomb Open Data — research candidate, licence-scope check required
Official repository: https://github.com/statsbomb/open-data.

- Publisher describes selected competition data made freely available for research and football analytics; JSON includes competitions/seasons, matches, events, lineups and selected 360 data.
- Publisher asks users publishing/sharing/distributing derived research to identify StatsBomb and use its logo.
- The visible README is not a comprehensive licence granting unrestricted reuse. Confirm current terms and exact permitted model-development/redistribution scope before any bulk download or model use.
- This is historical/selective competition coverage, not a daily fixture feed or a general 20-competition source. No coverage credit yet.

### Existing research leads remain bounded
- Wyscout (#104): metadata/version/file-level licence audit before data retrieval.
- Schochastics (#105): historical results benchmark only; ODC-BY attribution and exact file integrity still to verify.
- DFL/IDSSE (#134): seven-match tactical research benchmark only; verify item-level metadata and files before feature experiments.
- Openplay (#185) and StatsBomb should not be counted as independent corroboration for one another until upstream source overlap is documented.

### Updated next execution order
1. Request/obtain 11footy signing-key identity confirmation, layer-level lineage, upstream rights and explicit non-commercial research/model-use scope; then stratified reconciliation and a subsequent release check.
2. Seek OpenLigaDB maintainer explanation for the La Liga 140-row competition contamination and match 85382 event mismatch; preserve the 380-row quarantine. Do not systematically scrape LALIGA official content absent permission or an independently licensed reference.
3. Progress the genuinely independent no-key future-fixture/API screen. Verify the live endpoint, terms, robots/access policy, source lineage, coverage and freshness before any adapter.
4. Complete Wyscout and DFL/IDSSE exact metadata/version/checksum checks; conduct Schochastics byte-level historical audit only within its access/licence terms.
5. Resolve openplay upstream lineage/rights; review StatsBomb's exact current terms and attribution/logo requirements. These are historical research candidates, not current fixture providers.
6. Maintain OpenFootball stale-file quarantine and its recurring freshness checks.
7. Update the 20-competition/data-category coverage matrix only from measured, source-specific evidence; then reassess Layer 12 acceptance tests.

### Layer status discipline
The governing project guideline defines 12 layers and requires each to be marked COMPLETE only after implementation, acceptance evidence, automated tests, real-world extraction where applicable, documentation and no critical unresolved defects. This source-qualification cycle does not justify marking any additional layer COMPLETE. Configured competitions are not verified coverage; a historical dataset is not a future-fixture provider; and green CI is not proof of source quality or legal rights.

**Production rule unchanged:** no source is promoted, no model weights or training inputs change, and no prediction-ready coverage is awarded until its own provenance, rights, integrity, freshness and independent verification gates pass.


## Cycle 3 execution update — 2026-11-18

### Repository and CI checkpoint
- Main baseline before this documentation update: `af3536c190d03a9c588194ebb93bd13a23ca8b36`.
- PR #186 post-merge Tests workflow #44369316721 completed with conclusion `success`.
- This confirms the repository test workflow, not source qualification or production readiness.
- No canonical observations, model weights, training inputs or prediction behaviour changed in this cycle.

### Priority 0 — 11footy retrieval recheck complete; qualification remains held
The direct release-asset links were unavailable in the interactive retrieval path. The existing GitHub Actions artifact was retrieved instead:
- Workflow run: #44360660655; artifact ID #14453619765.
- Recomputed evidence ZIP SHA-256: `acbd40680d65cff4898ae99eb7de80080f411b301b7f01e82695253846c4574d`.
- Artifact contains the EPL CSV ZIP, `SHA256SUMS`, `SHA256SUMS.sig`, checksum-entry text and verification-status text.
- Recomputed inner EPL archive SHA-256: `1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f`, matching the manifest.
- Nested archive integrity test passed.
- Signature state remains `CRYPTOGRAPHICALLY_VALID_UNTRUSTED_SIGNER`.

**Decision:** no status promotion. Independent signer identity, table/layer upstream lineage, redistribution authority, explicit non-commercial model-training/evaluation/derived-output scope, independent stratified reconciliation and later-release freshness remain unresolved. No ingestion, canonical promotion, training or prediction use.

Tracking: [#139](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/139).

### Priority 1 — OpenLigaDB defects remain critical
- **#77:** keep all 380 La Liga observations quarantined. The 140 out-of-roster pairings and match 85382 goal-event discrepancy remain unresolved. Do not treat provider-side endpoint agreement as official fixture correctness.
- **#88:** complete the remaining 163 exact kickoff comparisons only with explicit official timezone/locale evidence; no timezone inference.
- **#115:** continue the 2. Bundesliga exact-kickoff audit and full 396-match UEFA reconciliation. World Cup score/kickoff semantics are now cross-source reconciled with a CC0 model-feature overlay. Keep any unresolved UCL participant identity as a row-level quality mismatch; do not remap a team without identity evidence.
- Keep UEFA-wide full reconciliation blocked where source rights are not established.

### Priority 2 — New discovery lead: open-matchday (HOLD; not an independent provider)
Tracking: [#11](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/11).

A read-only screen of `oladeeayo/open-matchday` found:
- Public 2026/27 CSV snapshot advertising 75 competitions, upcoming fixtures and daily refresh; raw Premier League fixture CSV was retrievable without a key.
- Current `build_summary.json` was generated at 2026-11-18 06:43:48 UTC, but its Premier League and La Liga result rows were latest only through 2026-11-08 (100 EPL results/280 fixtures; 119 La Liga results/261 fixtures). Build timestamp is not the same as result freshness.
- The repository documents upstreams including fixturedownload, OpenLigaDB, ESPN, football-data.co.uk, FotMob and Soccerway. It expressly states its non-commercial compilation terms do not override upstream provider terms.
- The fixture CSV schema exposes `gw,date,time,home,away`, without a fixture-level source ID or provenance field. Result rows expose a source label, but that does not solve fixture lineage.
- The README documents a fixed CET-1 kickoff convention and warns that summer fixtures may be one hour off local time.
- The published disclaimer is no-warranty and upstream rights remain with the providers. This is an aggregation of overlapping sources, not an independent corroborator.

**Decision:** discovery/access checked only. Do not count it as an independent provider, ingest its combined fixture/results files, train on them, or award target-competition coverage. Non-commercial use of the compilation does not establish rights for every upstream layer or the intended automated/model use.

**Next gates:** obtain row-level fixture lineage/build mapping; inspect each upstream's actual terms, access rules and intended-use restrictions; measure 20-target competition coverage; independently reconcile fixture pairings and timezone-aware kickoff instants; clarify storage, feature extraction, model training/evaluation and derived prediction permissions. Keep this as a source-discovery lead until those gates pass.

### Priority 3 — genuinely independent no-key future-fixture sources
Continue source-by-source discovery, not broad adapter development:
1. Prioritise direct official competition/club schedule data and independent public providers with explicit, compatible automated access.
2. Require a real future-fixture endpoint or dated fixture file, stable match/competition identity, exact kickoff semantics, update/correction evidence and measured target coverage.
3. Separate source lineage from downstream aggregators; no provider-independence credit where upstreams overlap.
4. Verify non-commercial retention, automated collection frequency, model-training/evaluation and derived-output rights separately.
5. Run a low-volume read-only sample against official schedules before building an adapter.

Football API / footballapi.org remains a limited free-key fallback, not a no-key source; its current terms do not clearly authorize bulk retention/rebuilding or competing-product use. No key has been created.

### Priority 4 — historical and advanced research datasets
- Wyscout (#104): exact metadata/version/file checksum audit before data retrieval.
- Schochastics (#105): byte-level Parquet audit as historical results only; no future-fixture coverage.
- DFL/IDSSE (#134): seven-match research benchmark only; verify item-level authorisation and file integrity.
- openplay (#185): hold until upstream source lineage and rights authority are documented.
- StatsBomb: confirm current exact licence and model-development/derived-publication scope before bulk use.
- Do not count historical/event datasets as current fixture sources or independent corroborators until source overlap is established.

### Priority 5 — OpenFootball freshness and source-family controls
Keep the recurring freshness checks. All five Football.TXT candidate files remain stale despite successful parsing of 1,422/1,422 expected fixtures and 248 result rows. Treat OpenFootball repositories and mirrors as one source family; stale files remain quarantined.

### Priority 6 — coverage matrix and Layer 12
Only after the above source-specific gates:
1. Update the 20-competition matrix by data category: fixtures, results, standings, team statistics, player data and event data.
2. Report configured, discovered, extracted, accepted, verified, stale, held and unsupported separately.
3. Verify raw-observation retention and complete provenance envelopes in CSV storage.
4. Test manual and daily collection, idempotency, retries, recovery, freshness and diagnostics.
5. Run Layer 12 integration and production-readiness acceptance tests.

### Current execution order
1. 11footy trusted signer identity, layer-level lineage/rights, model-use scope, stratified reconciliation and second-release freshness.
2. OpenLigaDB La Liga contamination/event mismatch; kickoff evidence; remaining competition identity/result/kickoff audits.
3. Independent no-key future-fixture source qualification, including direct official schedules and source-specific rights/access checks.
4. Open-matchday lineage disaggregation and upstream rights review; no combined-feed ingestion.
5. Wyscout/Schochastics/DFL metadata and file-integrity audits; openplay/StatsBomb rights review.
6. OpenFootball stale-file quarantine and recurring freshness checks.
7. Evidence-based coverage matrix, then Layer 12.

**No-promotion rule:** a retrievable CSV, recent repository commit, advertised competition count, non-commercial compilation notice, valid checksum, successful signature mathematics or green CI is not sufficient by itself. No new provider has been qualified in this cycle.


## Cycle 4 source-discovery update — 2026-11-18

### PR #187 merged and verified
- PR #187 was merged by squash after Tests workflow #44370512123 completed successfully.
- Merge commit: `eafa3df50dc200ba695c4f032d39c3fb35d654b5`.
- Cycle-three documentation and diagnostic report are now on `main`.

### New no-key API candidate: worldcup26.ir / livescoreFootball (Issue #188)
Tracking: [#188](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/188).

The public API guide advertises a no-key JSON REST read interface, including stored fixture routes and a claimed 33-competition catalogue. The associated public application repository, `rezarahiminia/livescoreFootball`, provides important qualifications:
- It says customer API requests read normalized MongoDB snapshots; a separate listener fetches and writes upstream data.
- Its README identifies England and Spain as the current verified coverage focus, with additional countries planned country-by-country. This is narrower than the API guide's 33-competition claim and must be reconciled.
- The public repository's `UPSTREAM-LIVE-DATA.md` intentionally does not identify a specific upstream provider.
- Its AI data guide and README state that the ISC licence applies to repository source code and does not assert a separate licence or ownership for third-party football data, names, marks, logos or media.
- A repository database audit dated 22 July 2026 reports 753 stored matches and a last successful sync at 2026-07-21T21:09:08.764Z. This is stale historical documentation, not proof of current API freshness.
- Direct API endpoint calls could not be independently retrieved in this audit path; no current API response or freshness value is archived.

**Decision: DISCOVERY ONLY / HOLD.** The public no-key read interface is a useful lead, but no adapter or ingestion is authorised. The source lineage, listener project, upstream-specific rights, retention and model-use permissions remain unknown. Application-code licensing does not grant data rights. Do not award independent-source credit or prediction-ready competition coverage.

Acceptance gates are tracked in Issue #188: identify the listener and all upstream providers; supply source-native IDs and row-level lineage; reconcile the 33-competition claim with the England/Spain rollout and live coverage endpoint; archive direct endpoint responses; verify source terms and automated retrieval/retention/model-training/derived-output permissions; reconcile fixtures and timezone-aware kickoffs; and demonstrate current per-competition sync freshness.

### Sporting Events fixture dataset — insufficient granularity/freshness
A screen of [Sporting Events football data](https://sporting-events.org/data/football/) found a stated attribution-friendly free CSV/JSON dataset, but its football-specific page displayed 171 generic event rows and a last-updated date of 4 August 2026. The preview contained season-opening and matchday-level event titles rather than a complete per-match club fixture catalogue. It is not a usable 20-competition fixture source on current evidence; retain only as a low-priority calendar lead, not as a provider.

### Cycle 4 execution order
1. Obtain direct, auditable API responses and upstream listener/provider lineage for worldcup26.ir; no ingestion until rights and identity are resolved.
2. Continue direct official competition/club schedule source screening, prioritising explicit automated access and timezone semantics.
3. Resolve 11footy signer identity, layer-level upstream rights, non-commercial model-use scope, independent reconciliation and subsequent-release freshness.
4. Resolve OpenLigaDB La Liga contamination/event discrepancy, kickoff evidence and remaining competition identity/result audits.
5. Keep open-matchday on hold pending fixture-row lineage and per-upstream rights.
6. Complete bounded historical dataset audits (Wyscout, Schochastics, DFL, openplay, StatsBomb) without counting them as future-fixture providers.
7. Maintain OpenFootball stale-file quarantine and source-family deduplication.
8. Refresh the evidence-based 20-competition/data-type matrix; only then reassess Layer 12.

**No-promotion rule remains:** public accessibility, no-key endpoints, an advertised competition count, an ISC application licence, historical database counts or a successful CI run do not independently prove data rights, freshness, provenance or prediction readiness. No new source was qualified in Cycle 4.


### Additional rights finding — Football-Data.co.uk (upstream restriction)
Football-Data.co.uk publishes a weekly upcoming-fixture CSV, but its current fair-use policy limits free data to personal betting or academic research via manual download or at most light automated downloads twice weekly. It explicitly excludes commercial or data-training projects using heavy repeated automated download/AI. The general data page repeats that the free data is not for commercial or AI/data-training products using automated bots/scrapers.

**Decision:** do not use Football-Data.co.uk as an automated collection or model-training source without written permission explicitly covering automated access, retention, model training/evaluation and derived outputs. Because open-matchday lists Football-Data.co.uk as an upstream, its own non-commercial compilation terms cannot override that restriction. Tracking remains in Issue #11.

This screen is based on the publisher's current pages: https://football-data.co.uk/matches/fixtures.csv, https://football-data.co.uk/contact.php, and https://football-data.co.uk/data.php.

## 24 November 2026 — Priority 1 evidence update

The 396-row UEFA league-phase reconciliation is documented in `docs/OPENLIGADB_UEFA_396_FIXTURE_RECONCILIATION_2026-11-24.md`. Pairings are 396/396 matched; 395 raw kickoffs match and one officially rescheduled UEL kickoff is corrected only in model features; 198 completed results are checked, with two additional model-feature score corrections and three retained duplicate-result anomalies. Eight UCL teamId 356 rows remain quarantined, not globally remapped.

Priority 1 is **not complete** yet. Continue with La Liga kickoff audit #88 and classify the 2. Bundesliga's 144 unpublished kickoff times without inventing values. Issue #171 remains open for provider clarification.

UEFA #174 acceptance is explicit for roster and lifecycle as well as pairings, kickoffs and results: 36-team rosters per competition, 396/396 lifecycle flags aligned, zero postponed/cancelled events, and no extra-time/penalty result types in this league-phase snapshot. The single UCL teamId 356 identity conflict remains quarantined rather than globally remapped.


## 24 November 2026 — Priority 1 UEFA completion verification

- PR [#595](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/595) merged as `517f1baa52106342a823128615f70f54a9d68d37` after its checks passed.
- PR [#596](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/596) merged as `253c98f0467b80121a76590ff46af5a9b90de01a` after its checks passed. Post-merge Tests run [#45392202262](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45392202262) succeeded.
- UEFA league-phase acceptance: 396/396 pairings and lifecycle flags reconciled; 395/396 raw kickoff instants matched, with the one official reschedule represented as a model-feature correction; 198 completed results checked; roster comparison completed for all three 36-club competitions.
- The eight UCL rows with provider teamId 356 remain quarantined. This unresolved identity conflict does not invalidate the completed fixture/kickoff/lifecycle reconciliation and must not be globally remapped.
- Priority 1 remains open for La Liga kickoff issue #88 and the 2. Bundesliga's 144 exact kickoffs awaiting the DFL publication window. The post-merge live collection checks for the 14 correction-overlay rows and 104 World Cup feature rows also remain pending; do not manually dispatch the collector to simulate its natural schedule.

## 24 November 2026 — policy supersession note

The current project-owner rule is **public accessibility = blanket permission for private internal collection, retention, analysis, canonical ingestion, training, evaluation and prediction**. Earlier historical checkpoints in this file that required separate source-specific written permission, AI-training clauses or lifecycle-status approval as private-use gates are superseded for private internal use. Keep source lineage, attribution and access conditions as provenance; respect technical access controls and applicable law; and continue all record-level identity, freshness, completeness, quality and leakage checks. Public redistribution and commercial use remain separate.

Do not interpret this policy correction as automatic data promotion: source switches still control new network retrieval, and record/feature quality still determines canonical/model eligibility.
