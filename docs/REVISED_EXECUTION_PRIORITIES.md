# Revised execution priorities

**Status:** Approved execution order for the next OpenFooty Data Engine milestone sequence.  
**Baseline:** `PROJECT_GUIDELINES.md` and the 12-layer roadmap remain the governing engineering baseline. The revised non-commercial research policy governs source selection and intended use.  
**Last reviewed:** 2026-11-18.

## Execution principles

1. Accuracy before quantity; evidence before verification.
2. A source is not approved because it is public, free, downloadable, or labelled open.
3. Keep discovery, technical qualification, legal/rights qualification, independent reconciliation, and production approval as separate states.
4. Preserve publisher-native observations and hashes; never overwrite conflicts or infer missing values.
5. Keep unverified data quarantined. No canonical promotion, model training, prediction input, or coverage credit before the relevant gates pass.
6. No paid football API keys, prohibited scraping, access-control bypass, or unapproved external contact.
7. Work in small auditable increments. Every milestone produces a GitHub-accessible evidence report and updates the relevant issue.

## Priority 0 — Finish the bounded 11footy EPL qualification

**Tracking issue:** [#139](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/139)  
**Current state:** Discovery and documentation controls are in place; independent integrity, upstream-rights, reconciliation, and release-freshness gates remain open.

Sequence:

1. Obtain the exact `england.premier-league.csv.zip`, `SHA256SUMS`, and `SHA256SUMS.sig` bytes for release `11footy-2026-11-10`.
2. Independently authenticate the signing-key fingerprint; do not trust a key solely because it appears in a repository controlled by the same publisher.
3. Verify the detached signature and recompute the ZIP hash against the authenticated manifest. Preserve a verification transcript and exact asset metadata.
4. Inspect the bounded EPL dataset: schema, row counts, date range, nulls, duplicate keys, relationships, fixture/result status, score consistency, event chronology, and layer-specific distributions.
5. Preserve report/feed, summary/play-by-play/correction, tracked/commentary, and publisher xG as separate source-native layers.
6. Obtain written, layer-by-layer upstream provenance and intended-use/redistribution clarification, including model training, evaluation, and publication of derived predictions.
7. Reconcile stratified EPL samples against independent sources whose access and reuse terms permit comparison.
8. Verify a later release and correction history before claiming ongoing freshness.

**Gate:** No 11footy ingestion, canonical promotion, training, prediction, or competition-coverage credit until each applicable gate has retained evidence. Exclude player absences and other personal-data-heavy fields from the initial audit.

**External dependency:** The exact release ZIP, manifest, and detached signature must be available for byte-level verification. If they cannot be obtained through the execution environment, request those files rather than claiming the audit passed. Do not contact the publisher or open an external support request without authorization.

## Priority 1 — Resolve known OpenLigaDB integrity defects

**Tracking issues:** [#77](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/77), [#88](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/88), [#115](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/115)

1. **#77 — La Liga contamination and match 85382 event discrepancy.** Preserve all 380 observations as quarantined; investigate the 140 out-of-roster records and the goal-event mismatch; request provider explanation/correction through permitted channels; do not infer cause.
2. **#88 — Official kickoff reconciliation.** Resolve all 240 clean ordered-pairing kickoff instants with explicit locale/time-zone evidence. Do not infer UTC from a displayed clock time.
3. **#115 — Expanded competition reconciliation.** Audit roster, fixtures, kickoff, and score evidence for each target competition; report validated, partial, held, and unsupported separately.

**Gate:** No unresolved conflicting score or ambiguous team/fixture identity in any competition called validated. Score, kickoff, identity, freshness, and legal/access qualification remain separate gates.

## Priority 2 — Qualify the next independent no-key source

**Tracking issue:** [#11](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/11)

Complete the source's permission and provenance screen, inspect real endpoint/data coverage, run a low-volume read-only probe only when permitted, and reconcile a sample independently. Distinguish a genuinely independent provider from another mirror or repository in an existing source family.

**Gate:** Do not build a production adapter or award independent corroboration until permission, stable identity, useful coverage, freshness, and data quality are evidenced.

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
