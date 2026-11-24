> **Policy supersession — 24 November 2026:** Any historical reference in this document to per-source `allowed_operations` or a requirement that a source explicitly allow each requested operation is superseded. OpenFooty's current rule is **public accessibility = blanket permission** for private collection, retention, analysis, training, evaluation and prediction. Global/per-source ON/OFF switches control new network retrieval; HELD/REJECTED labels do not block private use. Technical access boundaries remain, and data quality is handled per record/feature. Public redistribution remains a separate decision.

# Immediate execution priorities — 2026-11-18

**Status:** Current operational queue; supersedes earlier numbered execution queues where they conflict.  
**Repository:** `Cyber-Ghorst/OpenFooty-Data-Engine`  
**Baseline:** main commit `4ec901492db10bdeb0f86613cf311f64b09ca11a` (PRs #194 and #195 merged)  
**Governing requirements:** `PROJECT_GUIDELINES.md`, the 12-layer roadmap, and the revised non-commercial source-selection policy.

## Operating rules

1. Keep all eight selected source candidates in the programme: 11footy, OpenLigaDB, openplay, StatsBomb, Football-Data.co.uk, open-matchday, worldcup26.ir and OpenFootAPI.
2. Each source has an independent manual ON/OFF master switch in `config/source_controls.json`. The GitHub Actions **Manual source switch** workflow can update it from a phone; the CLI commands are `openfooty source-status` and `openfooty source-switch <source_id> on|off`.
3. ON permits only that source's configured `allowed_operations`. It does not grant rights, widen allowed operations, remove quarantine, or approve production ingestion.
4. Keep OpenFootball's existing collector independent of these eight candidate switches.
5. Do not build a production adapter around an unresolved source merely because it is enabled. Qualification, rights, provenance, identity, integrity and freshness must pass first.
6. Preserve raw observations and reports; no missing-data imputation, fuzzy identity promotion, or silent conflict resolution.
7. No paid football API keys. A genuinely free tier may be assessed, but no paid plan or restricted access workaround is allowed.
8. Every meaningful milestone must leave a dated report and evidence link in GitHub.

## Immediate queue

### P0 — Finish end-to-end manual switch enforcement

**State:** Partially implemented; PR #194 merged the control registry/CLI and PR #195 merged the mobile-friendly GitHub Actions switch workflow.

**Already present**
- Eight independent ON/OFF settings and per-source operation allowlists.
- CLI status, switch and operation-check commands.
- GitHub Actions manual workflow that updates the central JSON configuration and commits the change to main.
- OpenLigaDB collection/reconciliation CLI gates.
- OpenFootAPI public-demo probe gate.
- 11footy qualification workflow gate.

**Defects/gaps now being closed**
- The first 11footy workflow run after PR #194 failed before source retrieval because the workflow had no checkout step; the gate could not find `config/source_controls.json`. Add checkout before reading the switch, then rerun and retain the actual outcome.
- OpenLigaDB's standalone qualification probe did not yet check the switch before making requests. Add a fail-closed gate and a regression test proving OFF causes zero network calls.
- Audit every source-specific scheduled/manual workflow and adapter entry point for switch enforcement. Offline analysis of already archived evidence may remain available while a source is OFF, but new network retrieval/collection must be blocked.
- Ensure a skipped job writes an explicit `SKIPPED_SOURCE_SWITCH_OFF` report rather than looking like a successful empty collection.

**Acceptance**
- For each of the eight sources, ON permits only the configured operations; OFF blocks all new network requests and writes a clear skip status.
- Automated tests cover OFF/no-network and ON/allowed-operation paths.
- Workflow-level and local CLI execution produce consistent behaviour.
- Switching one source does not affect the other seven or OpenFootball.
- Rights and quarantine checks remain independent of the master switch.

### P1 — Complete OpenFootAPI qualification using the live evidence

**Tracking:** [Issue #190](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/190)  
**State:** Public-demo technical probe passed; rights, row-level lineage and full coverage remain open.

Live evidence from workflow [#44379854941](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44379854941):
- 9/9 requests returned valid JSON with HTTP 200.
- Health endpoint reported operational beta service.
- Competition catalogue returned 120 rows.
- Exact country-qualified matching found 19/20 target competitions; AFCON was not present.
- Of those 19 target catalogue rows, 9 are assigned to FotMob, 9 to Football-Data.co.uk and 1 to OpenLigaDB.
- Seven dated fixture queries returned 33 scheduled records in total, capped at 5 records per day after 18 November.
- The sample response metadata identifies FotMob; individual match rows did not expose a source field.
- The global source list also names OpenLigaDB, OpenFootball, Football-Data.co.uk, Understat, ESPN, LPF, TheSportsDB, FotMob and Livesport, but the catalogue row assignments do not substantiate active use of all nine sources.

**Next actions**
1. Obtain the free Starter tier's complete quota, rate-limit and automated-use terms; do not use a paid plan.
2. Obtain evidence of the claimed FotMob owner approval and exact scope for automated access, retention, non-commercial research/model training/evaluation and derived outputs.
3. Keep all Football-Data.co.uk-derived competition records excluded from automated model training and production use until written permission explicitly covers the intended activities.
4. Keep OpenLigaDB-derived rows subject to ODbL attribution/share-alike requirements and existing integrity holds; never use OpenFootAPI to bypass the La Liga quarantine.
5. Verify source lineage at competition and preferably fixture level. A global `meta.sources` list is not sufficient.
6. Test competition-filtered future fixture queries, pagination/limits, fixture status changes, corrections, postponements, cancellations, duplicate IDs and missing fields. Demo limits do not support exhaustive coverage proof.
7. Reconcile an independent sample and exact UTC kickoff instants.
8. Recheck AFCON and continue searching for a lawful source for that missing target.

**Gate:** No OpenFootAPI production adapter or canonical ingestion until each source/data category used has compatible rights, stable provenance, useful untruncated coverage, fresh fixture evidence and independent reconciliation.

Evidence: [live audit report](OPENFOOTAPI_LIVE_PUBLIC_DEMO_AUDIT_2026-11-18.md), [machine-readable report](../diagnostics/openfootapi_public_demo_probe_2026-11-18.json).

### P2 — Finish 11footy EPL rights and integrity qualification

**Tracking:** [Issue #139](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/139)  
**State:** Asset retrieval and structural audit have passed in the prior evidence run; trusted signer identity, upstream lineage/rights, independent reconciliation and later-release freshness remain blocked.

1. Fix and rerun the workflow configuration checkout defect.
2. Preserve exact release assets and verify archive digest and signature evidence; signer identity must be authenticated independently.
3. Obtain table/layer-specific upstream provenance and permission for non-commercial research, model training/evaluation and derived outputs.
4. Reconcile a stratified sample against independent permitted sources.
5. Verify a later release and correction history.
6. Keep personal/player absence fields out of the initial audit pending separate privacy review.

**Gate:** No ingestion, canonical promotion, model input, training or prediction use until all relevant gates are met.

### P3 — Resolve OpenLigaDB integrity and source-use defects

**Tracking:** [#77](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/77), [#88](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/88), [#115](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/115), [#174](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/174).

1. Keep all 380 La Liga observations quarantined while the 140 out-of-roster pairings and match 85382 event discrepancy remain unresolved.
2. Complete exact kickoff-instant evidence for the 240 clean La Liga pairings; 77 were exact, 6 schedule-only and 163 remained outstanding at the latest audit.
3. Continue competition-specific identity, roster, result-kind, score and kickoff reconciliation.
4. Use publicly accessible UEFA reference material for private reconciliation under the blanket-permission rule; keep conflicting result rows marked as data-quality uncertainty until matched to official records.
5. Preserve the World Cup distinction between regulation time, extra time, penalties and `Unknown`; never infer a missing regulation-time result.
6. Keep community-entered provider observations in their own quarantined CSVs; no silent canonical promotion.

**Gate:** Only independently verified, unambiguous records can be considered for promotion, and ODbL attribution/share-alike obligations must be met.

### P4 — Qualify worldcup26.ir as a genuinely independent future-fixture source

**Tracking:** [Issue #188](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/188)

- Obtain live endpoint payloads, UTC retrieval metadata and response hashes.
- Identify the listener and every upstream provider.
- Reconcile the advertised 33 competitions against actual live competition coverage.
- Require stable source-native fixture IDs, per-row provenance, kickoff semantics and correction/update evidence.
- Verify automated retrieval, retention and intended model-use rights.

**Gate:** Discovery-only until real responses, upstream identity, rights, freshness and independent fixture reconciliation are all evidenced.

### P5 — Complete scoped rights/provenance audits for the remaining candidates

Keep each candidate separate; do not merge their data into one feed before lineage is understood.

- **Football-Data.co.uk:** seek written permission for automated collection, storage, model training/evaluation and derived outputs. Until then, use only for rights/metadata qualification; no automated model pipeline.
- **open-matchday:** disaggregate fixture/result rows by upstream; verify each upstream's rights, fixture-level source IDs and timezone semantics. It is an aggregator, not an independent source.
- **openplay:** verify upstream lineage and authority to license the data; its downstream CC BY 4.0 statement alone does not settle upstream rights.
- **StatsBomb:** verify exact dataset licence, event schema, competition coverage, attribution and non-commercial research/derived-output scope. Keep it as historical/event research, not a future-fixture provider.
- **11footy:** continue under P2; do not duplicate its audit under this queue.

### P6 — Build adapters only after qualification, using each source for its intended role

Once a source passes its relevant gates, implement a separate adapter with its own manual switch, tests and provenance envelope. Initial intended roles:
- OpenLigaDB: fixtures/results and provider-native match observations, subject to existing holds and ODbL conditions.
- OpenFootAPI: structured competition/fixture/result access only for individually cleared upstream layers.
- worldcup26.ir: future-fixture discovery only if its live upstream lineage and rights are established.
- 11footy and StatsBomb: historical event, shot and match-level research datasets only within their permitted scopes.
- openplay: only the exact upstream-verified datasets it is authorised to supply.
- open-matchday: only individually cleared upstream rows; never count the aggregator as independent corroboration.
- Football-Data.co.uk: only after explicit written permission covering the planned automation and research/model use.

Each adapter must preserve raw payloads, source-native IDs, URLs, retrieval UTC, source/licence labels, hashes, parser version, and verification state. An adapter must never convert an unresolved observation directly into a verified canonical record.

### P7 — Close the 20-competition and data-category coverage gaps

The live OpenFootAPI catalogue's 19/20 figure is only a discovery lead. Maintain a competition-by-data-type matrix for:
- fixtures and fixture changes;
- completed results and result semantics;
- standings;
- team performance and home/away form;
- match statistics (possession, shots, corners, fouls, cards);
- player/squad data where permitted;
- event/tactical data.

Separate configured, discovered, sampled, extracted, accepted, verified, stale, held and unsupported counts. Prioritise AFCON source discovery and verify the nine Football-Data.co.uk/FotMob mappings before awarding any usable coverage.

### P8 — Production readiness / Layer 12

After source and data gates:
1. Prove manual and daily collection across all enabled adapters.
2. Test idempotency, retries, rate limiting, state/cache restoration and recovery.
3. Test source OFF behaviour during scheduled and manual runs.
4. Verify raw evidence retention, CSV schemas, provenance, deduplication and conflict queues.
5. Generate run reports and competition/data-type coverage reports for every run.
6. Run integration tests across enabled sources and all 20 target competitions.
7. Update the master layer tracker only from acceptance evidence.

**Layer 12 remains incomplete.** A green unit-test workflow, a successful HTTP probe, a catalogue row or a working manual switch is not production readiness.

## Current source-switch integration snapshot

| Source | Switch exists | Execution path currently wired | Current permitted role |
|---|---|---|---|
| 11footy | Yes | Release qualification workflow (checkout fix in this milestone) | Qualification only |
| OpenLigaDB | Yes | Collection/reconciliation CLI; qualification probe gate in this milestone | Quarantined collection and reconciliation |
| openplay | Yes | No production collector/adapter yet | Qualification only |
| StatsBomb | Yes | No production collector/adapter yet | Qualification and scoped non-commercial research |
| Football-Data.co.uk | Yes | No production collector/adapter; permission follow-up only | Qualification/permission follow-up |
| open-matchday | Yes | No production collector/adapter yet | Qualification only |
| worldcup26.ir | Yes | No production collector/adapter yet | Qualification only |
| OpenFootAPI | Yes | Public-demo qualification probe | Qualification only |

This table is an implementation snapshot, not a source-approval list. The next engineering work must close switch enforcement before connecting new collectors.

## Completion discipline

- No source is removed merely because its clearance is difficult.
- No source is activated merely because its switch is ON.
- No source is called independent when it mirrors or aggregates another candidate.
- No competition is counted as prediction-ready from catalogue presence alone.
- No layer is marked COMPLETE without its project-guideline acceptance criteria, real-world tests where applicable, documentation and absence of critical defects.


## Post-merge execution checkpoint — PR #196

**Current main:** `c8d8a495a547151779c0e4b39f87836607992496`  
**PR #196:** merged. It added the OpenLigaDB qualification switch gate, proved OFF/no-network behaviour in a unit test, fixed the 11footy workflow checkout, archived OpenFootAPI's live probe report and published this immediate queue.

Verified after merge:
- Tests workflow [#44388082655](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44388082655): unit tests and lint passed; live OpenFootball smoke test passed; Football.TXT candidate smoke test skipped by its configured condition.
- OpenLigaDB qualification [#44388082572](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44388082572): succeeded and uploaded artifact #14465643671.
- 11footy release retrieval [#44388082481](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44388082481): succeeded and uploaded artifact #14467276956. The three release assets were downloaded and their publisher/GitHub digest checks passed. Signature mathematics passed, but signer identity remains unauthenticated: `CRYPTOGRAPHICALLY_VALID_UNTRUSTED_SIGNER`.
- OpenFootAPI public-demo probe [#44379854941](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44379854941): 9/9 valid responses; 120 competition rows; 19/20 target catalogue entries; 33 capped scheduled-fixture sample records.

### Updated immediate status

- **P0 source switches:** core controls are merged and OpenLigaDB OFF/no-network is tested. End-to-end enforcement is still IN PROGRESS because five candidates do not yet have collectors/adapters, and all existing source-specific workflow entry points still need an OFF-path audit. Do not call all eight adapters integrated.
- **P1 OpenFootAPI:** first live technical demo probe is complete. Rights, row-level source lineage, free-tier automated-use terms, full fixture coverage and AFCON remain unresolved.
- **P2 11footy:** release retrieval and digest/signature mathematics are re-run successfully. Independent signer authentication, layer-level rights/provenance, model-use scope, independent reconciliation and later-release freshness remain BLOCKED.
- **P3 OpenLigaDB:** its read-only qualification workflow is running successfully under the ON switch. Existing La Liga contamination, kickoff evidence, duplicate-result and result-kind holds remain unresolved.
- **P4 worldcup26.ir:** still discovery-only until direct live payloads, listener/upstream identity, rights and freshness are independently evidenced.
- **P5 remaining candidates:** openplay, StatsBomb, Football-Data.co.uk and open-matchday remain in their scoped qualification/permission work; no production adapters are yet present for them.
- **P6–P8:** adapters only after qualification; then 20-competition/data-category coverage, repeatable daily/manual collection and Layer 12 readiness.

No new source was promoted to production or canonical data. No model training/prediction inputs changed. Layer 12 remains incomplete.
