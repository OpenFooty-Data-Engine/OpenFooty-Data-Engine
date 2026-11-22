# Full source-utilisation execution priorities — 2026-11-20

**Status:** Proposed execution order; supersedes the earlier immediate execution queue where priorities conflict.  
**Repository baseline:** `main` at `4b88187c9e6d77d2820c324248e421cbcb03f82a`.  
**Objective:** Make the eight selected sources genuinely useful across every data category and operation they can support, with independent manual ON/OFF controls and evidence-backed reporting.

## Latest verified baseline — 2026-11-20

- PR #210, PR #211, PR #212 and PR #214 are merged. Main is based on 4b88187c9e6d77d2820c324248e421cbcb03f82a. PR #212 completed the P1 evidence-reference review for all eight candidates. PR #214 added Draft 2020-12 schemas for the capability matrix and source controls plus strict duplicate-key rejection; main run 44736176336 passed 203 tests and Ruff.
- Main Actions run [44734680471](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44734680471) passed 200 tests, Ruff, OpenFootball smoke and all four candidate diagnostic jobs.
- The four candidate probes are not four qualified providers: StatsBomb and open-matchday returned bounded successful samples; openplay returned HTTP 404; WorldCup26 returned HTTP 500 on both endpoints. The latter two remain explicitly incomplete and non-promoting.
- 11footy forced-OFF behaviour was observed in Actions run [44734135636](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44734135636): provider_requests_sent=0; retrieval and signature steps skipped. Its upstream provenance and rights remain unresolved.
- OpenFootAPI official docs/terms/pricing were rechecked. Free Starter advertises 5,000 requests/month and 60/minute, but the provider requires account holders to be 18+, the public demo key is not for integration, and upstream licence restrictions remain binding. No account/key was created; no paid plan is allowed.
- No source has been promoted to canonical ingestion or model use. A green diagnostic workflow records execution health, not source qualification.

## Direction

The project owner has directed that all eight candidates be used to their fullest practical extent, rather than being left in qualification-only mode by default. Implementation should therefore actively pursue fixtures, results, historical records, standings, team statistics, match statistics, events, lineups and player/squad information where the source actually provides them.

The manual switch is a master operational control:
- **ON:** permit the adapter to attempt its configured and otherwise eligible operations.
- **OFF:** stop all source-specific provider requests before network activity and record `SKIPPED_SOURCE_SWITCH_OFF`.
- A switch must not silently turn an unsupported operation into an empty successful result.
- A source's switch must not affect another source or OpenFootball.

The switch is deliberately separate from source capability, access conditions, reuse permissions, privacy, data integrity, provenance, freshness and promotion policy. This separation is not a reason to leave a source unused: it identifies exactly what must be resolved to use each available capability safely. Do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, rate limits or other access restrictions. Where a source's terms prohibit a proposed operation, record that operation as blocked and pursue permission or an alternative source rather than disguising the same retrieval through an aggregator.

## Priority queue

### P0 — Prove the eight master switches work end to end

**Why first:** All further source expansion depends on reliable, independent controls.

1. Inventory every workflow, CLI command, adapter, scheduled task and manual task that can contact each of the eight sources.
2. Add a gate at each real network entry point, before constructing/sending the provider request.
3. Make OFF produce a structured `SKIPPED_SOURCE_SWITCH_OFF` outcome, a workflow summary and a machine-readable run record.
4. Test OFF with a mocked transport and assert zero provider calls for every entry point.
5. Test ON with a mocked eligible operation and assert that the expected request is attempted.
6. Test source isolation: toggling one source cannot affect the other seven.
7. Prove OpenFootball collection remains independent.
8. Audit all workflows again after PR #201; that PR added the FIFA penalty audit gate but does not establish complete runtime coverage.

**Acceptance evidence:** source-by-source entry-point inventory; OFF/no-call and ON/call tests; explicit skipped outcomes; workflow summaries; OpenFootball independence test. Static YAML ordering tests alone are insufficient.

### P1 — Build a machine-readable source capability and operation matrix

**Why second:** The project needs to know what each source can actually deliver, rather than treating each source as a single on/off feed.

For every source, record these independent dimensions:
- capability by data category: fixtures, results, historical matches, standings, team performance, match statistics, events, lineups, squads, player information and availability;
- operation: discovery, scheduled retrieval, manual retrieval, historical backfill, reconciliation, research/export;
- access mode and request constraints;
- source-native identifiers and row-level lineage availability;
- current adapter status: absent, prototype, implemented, tested, live-verified;
- permission/access state for that exact operation and data category;
- integrity/freshness state;
- storage destination: raw evidence, quarantine, verified canonical dataset, or research-only dataset;
- model-use eligibility, separately from collection eligibility.

Use explicit states such as `SUPPORTED`, `UNSUPPORTED`, `UNKNOWN`, `CONDITIONAL`, `BLOCKED`, `NOT_IMPLEMENTED`, `LIVE_VERIFIED` and `STALE`. Do not infer support from a marketing claim or a competition catalogue entry.

**Acceptance evidence:** validated JSON/YAML registry, schema tests, a generated human-readable matrix, and a report that distinguishes unsupported from not-yet-implemented.

### P2 — Turn on the highest-value existing source paths and expand usable adapters

Work source-by-source, but do not wait for every candidate to clear before improving the sources that already have useful, eligible paths.

| Source | Immediate engineering objective | Current known starting point |
|---|---|---|
| OpenFootAPI | Move beyond demo probing: implement a configurable free-tier adapter for permitted endpoints, pagination, fixtures/results/standings where exposed, row-level lineage capture and per-row source attribution. | Public demo probe recorded 9 successful responses, a 120-row catalogue and 33 capped fixture samples; production feed and upstream row-level lineage are not yet established. |
| OpenLigaDB | Expand the existing quarantined collection and reconciliation path across supported competitions; improve fixture/result coverage and conflict reports. | Existing switch-gated qualification, quarantined collection and reconciliation; La Liga and disputed records remain held. |
| StatsBomb Open Data | Build a dataset-aware downloader/parser for the open datasets that are eligible for the intended research purpose; preserve event, lineup and match identifiers and attribution metadata. | Narrow non-commercial research path exists in the allowlist; exact dataset scope and coverage need to be represented explicitly. |
| 11footy | Complete archive/table ingestion tooling in an isolated quarantine/research workspace, with per-table provenance, signature identity and independent reconciliation status retained. | EPL archive hashes and signature mathematics passed; signer identity is unauthenticated and upstream/data-layer rights remain unresolved. |
| Football-Data.co.uk | Complete a permission request and implement a low-frequency/manual path only within the actual permitted access and use scope. | Existing evidence describes a light-use limit and restrictions on heavy automated/AI training without written permission. |
| openplay | Implement a format parser and source-native archive capture in a non-promoting test harness; map upstream lineage for every dataset before broader use. | Downstream CC BY 4.0 declaration exists; upstream lineage and authority remain unclear. |
| open-matchday | Implement a parser and coverage/freshness auditor for its fixture/result exports; identify upstream source per row and preserve the CET-1 convention warning. | Sample exports exist, but source lineage, rights and summer kickoff semantics are unresolved. |
| worldcup26.ir | Build a read-only API client and live catalogue/fixture probe; measure actual coverage, freshness, IDs and upstream lineage before any data promotion. | Discovery only; advertised 33 competitions are not independently confirmed by live payload evidence. |

For every adapter, implement retries/backoff, caching, request pacing, pagination, deterministic parsing, raw response retention, hashes, timestamps, error classification and source-specific OFF handling. Do not silently switch to another provider when a source fails.

**Acceptance evidence:** adapter contract tests, mocked OFF/ON tests, a live smoke test only where permitted, raw sample evidence, parser coverage report and a source-specific operational runbook.

### P3 — Expand upcoming-fixture coverage across the 20 target competitions

1. Prioritise sources that actually expose future fixtures, not historical-only datasets.
2. Start with the 15/20 catalogue/discovery matches currently recorded, but remeasure actual fixture availability separately.
3. Target the five recorded gaps: Segunda División, Serie B, Ligue 2, Saudi Pro League and AFCON 2027.
4. For every fixture preserve provider ID, competition/season, home/away IDs, UTC kickoff or explicit unknown timezone, status, source URL and retrieval timestamp.
5. Detect postponements, cancellations, duplicate fixtures, changed kickoff times and stale schedules.
6. Distinguish AFCON qualifiers from the finals tournament.
7. Count source families rather than mirrors as independent corroboration.
8. Do not invent fixtures to meet a numeric coverage target.

**Acceptance evidence:** per-competition fixture coverage, upcoming horizon, freshness distribution, exact kickoff validation and source diversity report.

### P4 — Expand historical results, standings and team-performance datasets

1. Build repeatable historical backfill jobs for each source/data category that is eligible.
2. Preserve full-time, extra-time and penalty outcomes as distinct semantics.
3. Build standings snapshots with retrieval timestamps and explicit official/provisional status.
4. Derive team form, home/away records, goals for/against and other metrics only from verified underlying matches; label derived metrics and formulas.
5. Reconcile source observations without overwriting conflicting evidence.
6. Measure seasons and match counts by competition; report gaps and stale seasons.

**Acceptance evidence:** season-by-season completeness, result semantics tests, standings reconciliation, deterministic derived metrics and reproducible backfill reports.

### P5 — Improve match statistics, events and tactical-data coverage

1. Map actual availability for possession, shots, shots on target, corners, fouls, cards, passing, defensive actions, events and xG.
2. Prioritise match-linked datasets with stable IDs and consistent team attribution.
3. Use historical event datasets for offline feature research where their terms permit it.
4. Preserve missing fields as null; never estimate provider statistics to make a dataset look complete.
5. Keep narrow datasets (for example a small tracking-data sample) labelled as feature-validation samples, not broad competition coverage.
6. Report field-level coverage by competition, season, provider and match.

**Acceptance evidence:** field coverage matrix, event-to-match linkage tests, cross-source comparisons and explicit missingness report.

### P6 — Add squad and player information where genuinely available

1. Inventory player/squad endpoints and public datasets across all eight sources.
2. Separate stable sporting facts (player ID, team, position, appearances) from sensitive or time-critical availability data (injury, suspension, absence).
3. Store retrieval timestamps and source provenance for every changing player fact.
4. Use only the minimum personal information needed for football analysis; do not collect unrelated personal details.
5. Keep uncertain player/team identity links held.
6. Report coverage and update lag separately for squads, player statistics, injuries and suspensions.

**Acceptance evidence:** player identity resolution tests, provenance/freshness reports, field-level coverage and a documented data-handling review before any player data is used in a model.

### P7 — Strengthen identity resolution, validation and cross-source reconciliation

1. Resolve competition, season, team, fixture and player identities using explicit mappings and evidence.
2. Preserve ambiguous candidates; do not force a match based on name similarity alone.
3. Detect duplicate IDs, duplicate pairings, conflicting scores, event mismatches and impossible timestamps.
4. Keep source observations immutable; store reconciliation decisions as separate records.
5. Expand independent reconciliation where a genuinely independent and usable source exists.
6. Track reliability by source, competition, data category and field—not one overall source score.

**Acceptance evidence:** conflict/duplicate test suite, identity mapping audit, reproducible reconciliation reports and zero silent overwrites.

### P8 — Automate collection and make the controls operationally useful

1. Add per-source/per-operation schedules with source-specific intervals and quota awareness.
2. Keep manual collection available by source, competition, season, date range and data category.
3. Add dry-run/plan mode showing which sources will be contacted before execution.
4. Add per-source pause/resume, last-success state, retry/backoff and circuit-breaker behaviour.
5. Ensure OFF is honoured by scheduled jobs, manual jobs, CLI and all workflows.
6. Keep OpenFootball independent.
7. Store run state and raw evidence so failed runs can resume idempotently.

**Acceptance evidence:** scheduled/manual parity tests, idempotency and recovery tests, quota-safe runs, switch audit trail and reproducible job summaries.

### P9 — Publish complete diagnostics and coverage reporting

Generate timestamped machine-readable JSON and human-readable Markdown reports covering:
- source switch state and configured operations;
- source capabilities and adapter implementation state;
- requests attempted, skipped, succeeded and failed;
- records discovered, extracted, duplicated, conflicted, held, verified and stale;
- competition/season/data-category coverage;
- last observation and freshness age;
- source lineage and permission/access state;
- parser version, raw evidence hash and run ID;
- remaining blockers and next action.

Upload reports as GitHub Actions artifacts and retain durable summary reports in the repository. Never report an empty dataset as a successful collection when a source was switched off or unsupported.

**Acceptance evidence:** report schema tests, artifact upload verification, report reproducibility and no contradictory counts.

### P10 — Reassess the 12 layers and production readiness

Use the repository's 12-layer tracker and completion definitions. Current working assessment from the latest recorded evidence:

| Layer | Current state | Main remaining work |
|---|---|---|
| 1. Project foundation | IMPLEMENTED / maintain | Keep architecture, schemas and CI stable. |
| 2. Public-source extraction and adapters | IN PROGRESS | Complete source adapters and runtime switch gates. |
| 3. Competition discovery and coverage | IN PROGRESS | Validate real data-category coverage, not catalogue-only presence. |
| 4. Fixture collection | IN PROGRESS | Expand live upcoming fixtures and freshness. |
| 5. Historical results | IN PROGRESS | Backfill and reconcile season coverage. |
| 6. Standings and team performance | IN PROGRESS | Broaden verified snapshots and derived metrics. |
| 7. Match statistics | BLOCKED / IN PROGRESS | Establish usable match-level coverage and validation. |
| 8. Player information | NOT STARTED / limited evidence | Inventory and implement permitted, verifiable player datasets. |
| 9. Identity and data verification | IN PROGRESS | Resolve held identities, conflicts and independent reconciliation. |
| 10. Automated collection | IN PROGRESS | Prove schedules, manual runs, retries and source controls end to end. |
| 11. Diagnostics and reporting | IN PROGRESS | Complete coverage, freshness, lineage and artifact reports. |
| 12. Production readiness | IN PROGRESS | End-to-end evidence across enabled adapters, recovery and repeatability. |

This is a working status summary, not a substitute for refreshing `docs/PROGRESS_TRACKER.md` from current tests and reports. Do not mark a layer COMPLETE merely because code exists or CI is green.

**Acceptance evidence:** current tracker, full 20-competition coverage report, all enabled adapters tested, all source switches proven, scheduled/manual collection proven, no critical integrity defects and repeatable recovery.

## Delivery sequence and exit gates

1. **First PR:** P0 switch runtime coverage plus P1 capability registry/report. Do not widen source permissions by changing allowlists without operation-specific evidence.
2. **Second wave:** adapter work for OpenFootAPI and OpenLigaDB, followed by StatsBomb research datasets and the isolated 11footy archive path.
3. **Third wave:** implement parsers/auditors for openplay, open-matchday and worldcup26; complete Football-Data.co.uk permission workflow and permitted manual path.
4. **Fourth wave:** fixture coverage expansion, historical backfills, standings and team-performance data.
5. **Fifth wave:** match statistics/events/tactical data, then player/squad information.
6. **Final wave:** automation hardening, full diagnostics, 20-competition evaluation and layer completion review.

A source can be fully utilised in one data category while another category remains unsupported or blocked. Report that distinction precisely. A successful retrieval is not the same as a verified record; a verified record is not automatically eligible for every downstream purpose.

## Project-owner outcome

The intended result is not eight switches that merely leave sources idle. It is eight independently controllable, measurable source integrations, each used across its real capabilities, with transparent reporting of what was collected, what was unavailable, what failed and what still needs resolution. No paid sports API subscription is to be introduced.


## Additional free-tier detailed-statistics candidate — SportsAPI Pro (2026-11-20)

Official vendor documentation describes a $0 Free plan with 100 requests/day shared across sports APIs and no payment card. The vendor says the Free plan has the same football endpoints and competition coverage as paid tiers. Its documented match endpoints include team statistics (40+ metrics per period on top competitions), incidents, lineups with per-player statistics, shotmaps, player-season statistics and xG. The coverage page lists Premier League 2026/27 season ID 96668 and approximately 72 player-match fields, including player xG/xA, shot-level xG/xGOT and physical metrics.

This is the strongest newly discovered candidate for the match-statistics and player-information gaps, but it is **not live-qualified**: OpenFooty has not queried it, the account requires a user-owned API key, and row-level upstream lineage is not established by the reviewed docs. The vendor terms permit internal modelling and retention but prohibit public redistribution/bulk sharing of raw feed data. It is added as qualification-only in the source controls and matrix. No account/key or paid subscription was created.

References:
- https://docs.sportsapipro.com/api-reference/football-v2/coverage
- https://docs.sportsapipro.com/api-reference/football-v2/what-you-get
- https://docs.sportsapipro.com/rate-limits
- https://docs.sportsapipro.com/authentication
- https://sportsapipro.com/terms

**Next action:** obtain a user-owned free key, store it as a GitHub Actions secret, then run a bounded 2026/27 qualification under a hard 100-request/day budget before enabling collection.


## Live recheck after source-matrix expansion — 2026-11-20

Main run [44780602638](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44780602638) passed tests, Ruff and the live OpenFootball smoke. Its coverage artifact confirms 2,916 current-season fixtures but only 441 results; all eight competitions' latest completed result is 61 days old and 447 past-dated fixtures lack results. Therefore fixture collection exists but result freshness/completeness is a priority defect.

- StatsBomb: 80 catalogue rows fetched successfully, but still zero 2026/27 catalogue entries.
- Open-matchday: 280 current-season EPL fixture sample captured, but it remains a mixed-upstream aggregator with unresolved lineage/rights.
- openplay: two HTTP 404 responses.
- WorldCup26: fixtures and standings each returned HTTP 500.
- Football.TXT: live smoke skipped.
- OpenLigaDB: no new post-#235 full collection yet; supplemental backfill awaits the next scheduled run.

SportsAPI Pro remains the strongest new candidate for detailed current-season statistics and player data, but it requires a user-owned free key and is not yet live-qualified. Do not promote any candidate based on a successful workflow status alone; inspect its machine-readable qualification decision.
