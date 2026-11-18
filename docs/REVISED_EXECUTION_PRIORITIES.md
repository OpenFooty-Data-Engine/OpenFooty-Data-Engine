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
