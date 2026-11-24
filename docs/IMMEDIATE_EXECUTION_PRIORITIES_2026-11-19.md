> **Historical checkpoint — superseded 24 November 2026:** Use [REVISED_EXECUTION_PRIORITIES.md](REVISED_EXECUTION_PRIORITIES.md) for the active queue. OpenFooty's current rule is **public accessibility = blanket permission** for private collection, retention, analysis, canonical ingestion, training, evaluation and prediction. HELD/REJECTED/TECHNICAL_TEST_ONLY labels and per-source operation allowlists do not block private use. Global/per-source ON/OFF switches and normal technical access limits remain. Data quality is assessed at record/feature level. Public redistribution and commercial use remain separate.

# Immediate execution priorities — 2026-11-19

**Status:** Current operational queue; supersedes the 2026-11-18 immediate queue.  
**Repository:** `Cyber-Ghorst/OpenFooty-Data-Engine`  
**Baseline:** `2eb6cd83fffc285fc1067513488bd48ceb9a0025`  
**Governing requirements:** `PROJECT_GUIDELINES.md`, the 12-layer roadmap, and the revised non-commercial source-selection policy.

## Executive position

The eight manual source switches and mobile GitHub Actions control are merged. PR #196 also fixed the 11footy workflow checkout and enforced the OpenLigaDB switch in its qualification probe, including an OFF/no-network regression test. These are control-plane milestones, not proof that eight usable adapters exist.

Current material constraints:
- OpenFootball's separate collector remains unchanged, but its 2026/27 results are materially stale (latest observed result 2026-09-20 in the 2026-11-18 audit); do not use it as current prediction truth.
- OpenLigaDB is wired for quarantined observations and reconciliation, but La Liga contamination, disputed rows, exact kickoff evidence and wider independent reconciliation remain unresolved.
- OpenFootAPI's public-demo probe returned 9/9 valid responses and a 120-row catalogue, with 19/20 target catalogue matches and 33 capped scheduled-fixture samples. It is an aggregator; source-level rights and row-level lineage are not established.
- 11footy release retrieval, hashes and signature mathematics passed, but signer identity is not authenticated and upstream rights/model-use scope remain unresolved.
- worldcup26.ir remains discovery/qualification only; its upstream listener, data lineage, live freshness and rights are unknown.
- Five of the eight candidates do not yet have production collection adapters. No new source has been approved for canonical ingestion or prediction use.

## 2026-11-19 execution update — source-switch enforcement

PR #199 is merged as `245f0cc1f73c48a43b15e4aa10dce4588af4d38c`. It gates OpenFootAPI and OpenLigaDB qualification, OpenLigaDB daily quarantined collection/reconciliation, and four OpenLigaDB live-audit workflows. The daily OpenFootball collection step remains independent. Static regression tests and the standard CI suite passed; the live OpenFootball smoke test passed and the Football.TXT smoke test was skipped as configured.

A subsequent inventory found one additional OpenLigaDB network workflow, `audit-fifa-penalty-details.yml`, that was not covered by PR #199. It is being gated in the current follow-up PR. The existing 11footy release workflow has its own qualification gate. Other research workflows (for example Wyscout Figshare metadata) are not one of the eight manual-switch sources and must remain clearly classified rather than silently mapped to another source switch.

P0 is **still in progress**. Static workflow-order tests do not prove runtime OFF/no-network behaviour. Required next evidence: exercise OFF and confirm the provider request step is skipped; exercise ON for allowed operations; verify all source-specific entry points and record `SKIPPED_SOURCE_SWITCH_OFF` rather than a successful empty collection. GitHub checkout, package installation and artifact upload are platform operations, not provider requests. Five candidates still lack production collection adapters, so their switches govern only the explicitly configured operations in `config/source_controls.json`.

## Operating rules

1. Keep all eight source candidates in the programme: 11footy, OpenLigaDB, openplay, StatsBomb, Football-Data.co.uk, open-matchday, worldcup26.ir and OpenFootAPI.
2. A source ON switch permits only its configured `allowed_operations`; it never grants rights, changes source status, removes quarantine or authorises production use.
3. A source OFF switch must prevent all new network retrieval for that source and emit an explicit skipped status. Offline inspection of already archived evidence may continue.
4. Keep OpenFootball's established collection independent of the eight candidate switches.
5. Do not build or activate production adapters before the relevant rights, lineage, data-integrity, identity, freshness and independent-reconciliation gates pass.
6. Preserve raw observations, source-native IDs, retrieval timestamps, hashes, parser versions and conflicts. Never impute missing values or silently resolve conflicting scores/identities.
7. No paid sports API plans, paywall/CAPTCHA/login bypass, prohibited scraping or access-control circumvention.
8. Publish dated machine-readable and human-readable evidence reports in GitHub for every material milestone.

## Immediate priority queue

### P0 — Prove end-to-end source-switch enforcement

**State:** Core switch registry, CLI, mobile workflow and selected execution gates are merged; complete workflow coverage is not yet demonstrated.

Actions:
1. Inventory every source-specific scheduled/manual workflow, CLI command and adapter entry point for all eight candidates.
2. Verify ON permits only the operation allowlist and OFF blocks network calls before any request is made.
3. Add OFF-path tests for each actual network entry point, not only the central policy helper.
4. Ensure skipped workflows write `SKIPPED_SOURCE_SWITCH_OFF` evidence and cannot be mistaken for successful empty collection.
5. Verify one source's switch cannot affect the other seven or OpenFootball.
6. Publish a source-by-source wiring matrix: switch present, workflow gate, CLI/adapter gate, OFF/no-network test, permitted operation and remaining gap.

Acceptance: all eight switch paths are demonstrably fail-closed; OpenFootball smoke/collection remains unchanged; rights and quarantine checks remain separate from the master switch.

### P1 — Close 11footy qualification's trust and rights blockers

**Tracking:** Issue #139.

Already evidenced: the EPL archive was retrieved through Actions; the archive digest matched the manifest; signature mathematics passed. The result is `CRYPTOGRAPHICALLY_VALID_UNTRUSTED_SIGNER`, not trusted signature verification.

Actions:
1. Authenticate the signing-key fingerprint through an independently trusted publisher channel; do not infer identity from the same release.
2. Obtain table/layer-specific upstream source lineage and evidence that the publisher can license each data category.
3. Confirm non-commercial research, model training/evaluation and derived-output permissions for each relevant layer.
4. Complete independent, permitted stratified reconciliation for scores, team statistics, lineups and xG.
5. Verify a subsequent release and correction/update history.
6. Keep player/absence personal data excluded pending a separate privacy review.

Acceptance: signer identity, upstream rights, intended research/model-use scope, integrity and reconciliation are documented. Until then: qualification-only; no ingestion, canonical promotion, training or prediction.

### P2 — Resolve OpenFootAPI competition-level rights and lineage

**Tracking:** Issue #190.

Actions:
1. Verify the free Starter quota, rate limits, retention and automated-use terms; no paid tier.
2. Obtain evidence of upstream owner approval and exact permission for each source family.
3. Build a competition × season × data-category × upstream × licence matrix from complete responses where permitted.
4. Determine whether each match row has reliable source-native lineage; a global `meta.sources` list is insufficient.
5. Exclude Football-Data.co.uk-derived records from automated training/production absent written permission.
6. Preserve OpenLigaDB La Liga and stale OpenFootball holds; OpenFootAPI must not be used to bypass them.
7. Test pagination, truncation, duplicate IDs, postponed/cancelled fixtures, corrections, missing fields and exact UTC kickoffs.
8. Reconcile a permitted independent sample and revisit the AFCON gap.

Acceptance: only individually cleared competition/data layers can proceed to a separately reviewed adapter. The 19/20 catalogue match is discovery evidence, not 19 covered or prediction-ready competitions.

### P3 — Resolve OpenLigaDB identity, result and kickoff integrity

**Tracking:** Issues #77, #88, #115 and #174.

Actions:
1. Keep all 380 La Liga observations quarantined; preserve the 140 out-of-roster pairings and match 85382 event discrepancy.
2. Complete remaining exact kickoff-instant comparisons for the 240 clean La Liga pairings using permitted evidence; never infer timezone.
3. Continue PL, Bundesliga and 2. Bundesliga fixture/result reconciliation and document denominators.
4. Preserve UCL/UEL/UECL duplicate/conflicting result rows as data-quality conflicts. Use publicly accessible UEFA references for private reconciliation; no separate source permission approval is required under the blanket-permission rule.
5. Preserve World Cup `After90Minutes`, `AfterExtraTime`, `AfterPenalties` and `Unknown` separately; never infer regulation-time outcomes.
6. Keep provider-native observations separate from canonical fixtures/results and predictions.

Acceptance: competition-specific evidence supports each individual record considered for promotion; no blanket competition approval from small samples.

### P4 — Qualify worldcup26.ir as an independent future-fixture candidate

**Tracking:** Issue #188.

Actions:
1. Identify the separate listener project and every upstream provider.
2. Obtain live `/meta`, league-catalogue and representative fixture responses with UTC retrieval timestamps and hashes.
3. Reconcile the advertised 33 competitions against actual live coverage and the narrower England/Spain rollout described by the application repository.
4. Verify source-native fixture IDs, row-level lineage, kickoff timezone semantics, update/correction timestamps and current sync freshness.
5. Establish automated access, retention and non-commercial research/model-use rights for each upstream.

Acceptance: live payloads, lineage, rights, freshness and independent fixture checks all pass. Until then: discovery/qualification only; no ingestion or adapter activation.

### P5 — Finish bounded research-source rights and data audits

Keep historical/event datasets separate from current-season fixture discovery.

- **StatsBomb:** verify exact dataset-level terms, attribution/logo conditions, competition scope and permitted feature/model research; do not assume one open dataset clears every dataset.
- **openplay:** establish upstream lineage and authority to license the underlying data; its downstream licence alone is insufficient.
- **open-matchday:** disaggregate every row by upstream and obtain compatible upstream permissions; do not treat the aggregator as independent corroboration.
- **Football-Data.co.uk:** permission follow-up only until written terms explicitly allow the planned automated retrieval, retention and model research. Do not route around this through an aggregator.
- **Wyscout (#104) and DFL/IDSSE (#134):** complete exact item/version metadata, hashes and file-level integrity checks; keep historical tactical research scope distinct from current-season coverage.
- **Afriskaut (#140):** keep identifiable youth-player data on hold; any permitted work must use pseudonymised IDs and aggregated team features after privacy/rights review.
- **Schochastics (#105), Fjelstul (#131), Club-Football-Match-Data (#130), and African historical results (#132):** bounded historical audits only; upstream rights, data quality and outcome semantics remain source-specific gates.

Acceptance: each dataset has a measured scope, exact licence/rights decision, integrity report and explicit permitted purpose. No current-fixture credit from historical data.

### P6 — Find lawful independent future-fixture coverage for the five remaining target gaps

Current discovery matrix reports 15/20 target competitions, not prediction readiness. Five gaps remain: Segunda División, Serie B, Ligue 2, Saudi Pro League and AFCON 2027.

Actions:
1. Prioritise sources that actually publish dated future fixtures, ordered home/away teams, stable IDs and exact timezone-aware kickoff instants.
2. Check source lineage and terms before probing or building adapters.
3. Separate primary publishers from mirrors and aggregators; count a source family once.
4. For AFCON 2027, distinguish qualifiers from the finals tournament and use only permitted CAF/federation sources.
5. Record unavailable or rights-blocked competitions honestly rather than filling gaps with guessed fixtures.

Acceptance: each competition has a measured fixture source, rights decision, freshness evidence and independent identity/kickoff validation before coverage credit.

### P7 — Improve match-statistics and tactical-data coverage

**Layer 7 remains BLOCKED.**

Actions:
1. Build a data-category matrix for possession, shots, shots on target, corners, fouls, cards, passing, lineups and event/tactical features.
2. Prioritise legally usable historical event datasets for offline feature validation, including StatsBomb/Wyscout/DFL only after their exact gates pass.
3. Keep seven-match DFL tracking data as a narrow feature-validation benchmark, not broad model training.
4. Do not substitute derived or estimated statistics for missing provider values; preserve nulls and provenance.
5. Keep player availability separate from team-level tactical data and subject to privacy/rights checks.

Acceptance: measured match-level field coverage and validation evidence by competition/season; no Layer 7 promotion until breadth, quality and rights requirements are met.

### P8 — Refresh the coverage matrix and Layer 12 production-readiness evidence

Actions:
1. Report configured, discovered, queried, extracted, accepted, verified, stale, held and unsupported separately.
2. Report future-fixture, completed-result, standings, team-performance, match-statistics, player and event coverage independently.
3. Test scheduled and manual collection, source OFF behaviour, idempotency, cache restoration, retries, backoff, correction handling and recovery.
4. Verify report timestamps, raw-evidence retention, artifact upload and reproducibility.
5. Run end-to-end tests across all actually enabled/qualified adapters and all 20 target competitions.
6. Update the 12-layer tracker only when its stated acceptance criteria are met.

Acceptance: Layer 12 remains IN PROGRESS until repeatable, safe collection and end-to-end data quality are demonstrated. Green CI, a working switch, HTTP 200 or catalogue presence is not production readiness.

## Source-switch wiring snapshot (known state at this baseline)

| Source | Switch | Execution path evidenced | Current role |
|---|---|---|---|
| 11footy | Yes | Release qualification workflow; checkout defect fixed in PR #196 | Qualification only |
| OpenLigaDB | Yes | Quarantined collection/reconciliation CLI and qualification probe gate | Quarantined observations/reconciliation |
| openplay | Yes | No production collector/adapter evidenced | Qualification only |
| StatsBomb | Yes | No production collector/adapter evidenced | Qualification and narrowly scoped research |
| Football-Data.co.uk | Yes | Permission follow-up only; no approved automated collector | Permission follow-up |
| open-matchday | Yes | No production collector/adapter evidenced | Qualification only |
| worldcup26.ir | Yes | No production collector/adapter evidenced | Qualification only |
| OpenFootAPI | Yes | Public-demo qualification probe | Qualification only |

This table is a baseline snapshot. P0 must re-audit all entry points and update it from workflow/test evidence before claiming full switch enforcement.

## No-promotion rule

No source is promoted, no canonical data is expanded, no model training/prediction input is changed, and no competition receives prediction-ready credit solely because it is public, free, enabled, retrievable, has a valid checksum, returns HTTP 200, or passes CI. Each source and data layer must independently pass its rights, provenance, integrity, freshness, identity and validation gates.
