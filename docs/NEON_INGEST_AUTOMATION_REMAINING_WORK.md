# OpenFooty automatic ingestion and verified-promotion roadmap

**Status date:** 2026-12-23  
**Scope:** development Neon branch only; production remains untouched.  
**Purpose:** define the remaining work to reach the agreed end state: continuous automatic population and automatic promotion of independently verified football data into canonical tables, with prediction views consuming only trustworthy records.

This document supersedes earlier status snapshots where they conflict with the verified state below. It does not authorize a database migration, role grant, canonical write, Worker deployment, or production change.

## 1. Verified current state

### GitHub and Worker

- Repository: `OpenFooty-Data-Engine/OpenFooty-Data-Engine`.
- `main` is at `73b30dc0ac2debb9623a2c6b039d88d5dba98b8c` at the time of this audit.
- The repository had zero open PRs before this continuation. A clean, current-main GOAL API technical-probe PR is now #1432; its base is current `main`, it is mergeable, and reviewer `CyGhJa002` is requested.
- The Cloudflare Worker `openfooty-neon-ingest` is deployed and healthy. It calls only `openfooty.stage_ai_ingestion_batch(uuid,jsonb)`, and reports staging-only mode.
- Worker deployment and smoke-test workflows exist. No scheduled/cron collection or autonomous promotion is active.
- GOAL API PR #1432 is a bounded read-only endpoint qualification tool only. Its PR test job passed; the live probe job was correctly skipped for a pull-request event. It does not activate GOAL API as a collection or prediction source.

### Neon development database

- Project: `red-pond-93820022`.
- Branch: `br-polished-block-biwg82yd` (`rebuild-schema-dev`).
- Database: `openfooty`.
- Backup branch `rebuild-schema-dev-backup-2026-12-23` (`br-autumn-shape-bi1y6n03`) must be preserved.
- Production/main Neon was not modified.
- Live `openfooty.schema_migrations` contains versions 002–035 in order. Migration 035 was applied on 2026-12-23 and its permission test passed.
- Migration 035 removes execute rights for `openfooty_ingest`, `openfooty_ingestion_worker`, and `openfooty_cloudflare_worker` on both promotion functions. Those roles can no longer invoke either promotion function; `openfooty_owner` retains execution and remains able to invoke the SECURITY DEFINER promoter. Staging remains available. This is why 035 did not prevent a separate owner-level caller from promoting batches.
- Live counts at audit time: 904 accepted batches, 11 partial batches, 2 rejected batches; 53,853 promoted observations, 98 conflicted observations, 61 provisional observations, and 225 rejected observations. These are aggregate historical counts, not proof that the current Worker is automatically promoting anything.
- The development Worker smoke test successfully staged a standings snapshot. It did not write canonical standings.

## 2. Migration-history reconciliation — still a blocker

The live ledger and repository migration directory are not yet reproducible from one another.

| Versions | Live ledger | Repository state | Required action |
|---|---|---|---|
| 002–010 | Applied | Present (001 also exists but is not in live ledger) | Preserve; document the 001/002 distinction |
| 011–012 | Applied | Present on main | Preserve |
| 013 | Applied | Exact original recovered under `docs/migrations/recovery`; replayable copy exists | Restore to executable chain only after review |
| 014–020 | Applied | Reconstructed candidates under recovery docs; targeted replay validation recorded | Restore as explicitly reconstructed migrations; never mislabel as original SQL |
| 021–030 | Applied | One consolidated final-state reconstruction, not ten original migrations | Keep clearly marked as a baseline reconstruction; validate data migrations and ledger semantics separately |
| 031–032 | Applied | Present | Preserve |
| 033 | Applied as “Remove retired source eligibility and operational metadata objects” | No matching executable migration file | Recover/reconstruct exact effect. PR #1428 proposed a different 033 and was correctly closed; do not apply it |
| 034 | Applied as “Fail closed on provisional team-statistic evidence; audit supersessions; protect prediction views” | No matching executable migration file | Recover exact SQL or reconstruct from authoritative live schema/function definitions and tests |
| 035 | Applied | Present | Preserve immutable migration file and permission tests |

The ledger has no SQL checksum. Therefore, matching version numbers and descriptions is insufficient. Before another migration is applied, reconcile the executable Git history against live catalog state: tables, columns, constraints, indexes, triggers, views, function bodies, owners, SECURITY DEFINER/search_path, grants, role memberships, and relevant data migrations.

Do not replay reconstructed SQL on the existing development branch. Use a verified disposable Neon child branch or another isolated database. A previous attempt to create an additional child branch hit Neon’s branch limit; do not delete or repurpose an unverified branch to work around that limit.

## 3. Current promotion boundary

Three database functions exist:

1. `stage_ai_ingestion_batch(uuid,jsonb)` — stages evidence and candidate observations provisionally.
2. `promote_ingestion_batch(uuid)` — the large canonical writer (approximately 54.8 KB).
3. `promote_verified_ingestion_batch(uuid)` — checks whether every batch item has an observation whose evidence classification is `verified`, then calls the canonical writer.

The third function is not a trustworthy verifier. It trusts a mutable classification label and does not independently establish source authority, source independence, evidence-to-claim correspondence, fixture identity, payload correctness, cutoff compliance, or agreement between sources. Migration 035 therefore correctly keeps all non-owner roles away from both promotion functions.

The staging function currently inserts batches directly and does not implement a same-batch-ID/same-payload replay return path. An autonomous retry can therefore hit a uniqueness error instead of returning the original result. This must be fixed before scheduled collection or retries are enabled.

The current canonical team-statistic key includes `evidence_id`. Two corroborating sources can consequently produce two canonical rows for the same fixture/team/metric. The promotion design must select one canonical representative and retain all corroborating evidence without duplicate prediction values.

## 4. Evidence and source-lineage constraints

- `evidence_records` retains source ID, URL, publication/observation/retrieval timestamps, excerpt, structured claim, content SHA-256, method version, classification and review metadata.
- `ingestion_item_observations` links a staged candidate payload and its hash to an evidence record.
- `sources` includes source family, publisher, active state and type. Existing source-family values are inconsistent (for example, underscore/hyphen variants and broad categories), so `source_family` alone is not a reliable independence key.
- `source_lineage` already records Cornerflick as derived from API-Football. Treat those as one upstream lineage for corroboration; do not count them as independent.
- Different URLs, source IDs, domains, or family labels do not prove independent reporting. Syndication, mirrors, shared feeds, and common upstream data must be collapsed into a single lineage.
- A single-source exception must be explicit and tightly scoped to an authoritative publisher, competition, data perimeter, and validity period. No generic “official source” bypass.

The verifier must fetch/inspect source material or consume a separately retained, verifiable capture. A submitted excerpt and a client-provided SHA-256 prove only what was submitted, not that the remote page said it. AI confidence is not evidence.

## 5. Required end-state pipeline

The agreed architecture remains simple: research/collection prepares evidence-bound football data; Neon is the official database; the prediction app reads Neon. The internal workflow should be:

1. **Discover gaps:** query canonical tables and prediction-readiness views for missing fixtures, kickoff times, scores, statistics, team/player information and tactical coverage.
2. **Collect automatically:** run scheduled, bounded collectors for enabled public sources and permitted free APIs. Record exact source URL, source lineage, retrieval time, publication time and raw-response hash.
3. **Prepare with AI:** normalize candidate values, resolve candidate identities against canonical keys, attach source captures and structured claims. AI may abstain; it may not invent values.
4. **Stage idempotently:** submit batches to Neon with deterministic batch/item hashes. A retry with the same ID and same payload returns the existing result; a reused ID with a different payload is rejected.
5. **Verify independently:** a trusted verifier checks the captured source material, source authority/lineage, exact fixture/team/player/metric identity, data types/units, time cutoff, payload-to-evidence correspondence, source agreement, freshness, and existing canonical conflicts.
6. **Promote automatically:** qualifying candidates are promoted by one database-owned transaction. One canonical value is written per natural key; all supporting evidence remains linked. Conflicts, ambiguous identity, missing corroboration, stale evidence, and unsupported perimeters remain quarantined.
7. **Check consumption:** verify the canonical row and exact prediction-facing view; readiness must reflect the newly available data. The app remains read-only.
8. **Retry and report:** durable task state records attempts, backoff, last error and completion. Failed tasks resume safely; reports show promoted, unchanged, provisional, conflicted and rejected counts plus remaining coverage gaps.

Automatic population and automatic verified promotion are required end-state outcomes. The present staging-only state is a temporary safety restriction, not the intended final operating mode.

## 6. Implementation order and gates

### Phase A — make the database history reproducible

- Recover or reconstruct migrations 013–020, 021–030, 033 and 034 with explicit provenance labels.
- Preserve the existing live migration ledger; do not rewrite applied history.
- Build a clean isolated replay from the earliest supported baseline and compare its schema with development.
- Record any intentionally out-of-band data rows separately from schema migrations.
- Resolve the Neon branch-capacity issue without deleting the protected backup.

**Exit:** a reproducible schema baseline and a reviewed migration map. No new migration is applied to the live dev branch until this passes.

### Phase B — make staging safe for automation

- Merge and apply the reviewed migration 036 candidate from PR #1435 after its exact-head CI and independent review pass.
- Keep database-enforced idempotent batch replay semantics.
- Reject same-ID/different-payload submissions deterministically.
- Make partial item outcomes and batch-level outcomes explicit.
- Ensure every worker retry is safe after timeout or process interruption.
- Keep the Worker unable to write canonical tables or execute promotion.
- Identify and pause or re-scope the separate owner-level automation that promoted batches #379/#380; the current audit trail is insufficient to attribute its caller. Do not continue treating those writes as verified until their source and process are identified.

**Exit:** repeat and concurrent submission tests pass without duplicate evidence, batch, or canonical rows.

### Phase C — implement the independent verifier and promoter

- Define normalized source identity and lineage closure; use the existing lineage table and add only the minimum missing metadata.
- Define domain-specific authority and corroboration thresholds (fixtures/kickoffs, results, match stats, standings, availability, tactics).
- Verify actual captured source content and structured claim correspondence.
- Require unambiguous canonical identity and correct units/periods/cutoff.
- Detect contradictory claims and pre-existing canonical conflicts.
- Select one representative observation per natural key while retaining all corroborating evidence.
- Fix the team-statistic evidence-ID duplication behavior.
- Add an append-only verification attestation tied to exact batch item, evidence IDs, candidate hash, verifier version, source-lineage set, decision and reason codes.
- Make the database-owned orchestration function validate the attestation and perform eligible promotion atomically. No caller-supplied `verified` flag or direct role update may create a trusted attestation.
- Keep the promotion entry point inaccessible to ordinary ingestion credentials; grant only the narrow orchestration capability after the full test matrix passes.

**Exit:** two independent sources with the same claim produce one canonical row; mirrors do not count twice; disagreements never promote; retries and concurrency are safe; every supported perimeter is tested.

### Phase D — automate collection and promotion

- Add a low-cost scheduler/durable task ledger, preferably using the existing Cloudflare Worker/available free platform capabilities.
- Schedule gap discovery and enabled collection jobs; apply rate limits, backoff, request caps and source access policy.
- After staging, invoke the trusted verifier automatically.
- Promote only items whose exact evidence and candidate hashes pass the verifier.
- Add alerts/summary reports for quota exhaustion, stale tasks, provider failures, coverage changes and unresolved conflicts.
- Keep manual pause/kill switch, per-source disable switch, and per-perimeter disable switch.

**Exit:** repeated scheduled development runs populate canonical data and prediction views without manual batch entry, while every non-qualifying item remains quarantined.

### Phase E — end-to-end app validation

- Confirm the app uses the intended Neon read-only prediction views.
- Test fixture coverage, last-10 history, stats, availability and tactical weights.
- Run historical and forward backtests against the exact data snapshot.
- Confirm no staging-only or conflicted values leak into prediction features.
- Only consider production after separate explicit approval.

## 7. Non-negotiable acceptance tests

| Test | Required result |
|---|---|
| Same batch ID + same payload | Original outcome returned; no duplicate |
| Same batch ID + different payload | Rejected |
| Two concurrent identical batches | One canonical value |
| Two concurrent conflicting batches | Conflict; no arbitrary winner |
| Two genuinely independent sources, same claim | One canonical value; both evidence records retained |
| Two mirrors/syndicated sources | Not independent; remains provisional |
| One ordinary source | Provisional unless exact-scope authority exception exists |
| Source claim differs from candidate payload | Rejected/quarantined |
| Source content unavailable or unverifiable | Quarantined |
| Ambiguous fixture/team/player/metric | Quarantined; no guessed identity |
| Wrong unit, period, date, timezone or score basis | Rejected/quarantined |
| Evidence published after prediction cutoff | Excluded from that prediction snapshot |
| Existing canonical value conflicts | No overwrite; conflict retained |
| Corroborating team-stat evidence | One canonical row, all provenance retained |
| Worker attempts direct canonical write/promotion | Permission denied |
| Worker request times out after commit and retries | Original committed outcome returned |
| Every supported perimeter | Correct canonical table and prediction view |
| Provisional/conflicted/rejected evidence | Never appears as prediction-eligible |
| Scheduled task interruption | Resumes safely with bounded retry/backoff |
| Pause/kill switch | Stops new collection and promotion immediately |

## 8. Current stop conditions

Do not:
- run the GOAL API live probe until PR #1432 is independently approved and merged;
- activate GOAL API as a canonical or prediction source based on endpoint success alone;
- re-enable any old promotion grants;
- treat the FotMob xG rows from batches #379–#387 as independently corroborated merely because they are marked verified; they are already visible in prediction views, so preserve the limitation in downstream analysis;
- call either existing promotion function from the Worker;
- run the proposed migration 033 from closed PR #1428;
- replay reconstructed migrations on the existing dev branch;
- bulk-promote the 61 provisional observations or reclassify historical evidence;
- delete canonical rows, old branches, or the protected Neon backup;
- enable scheduled ingestion before idempotency and independent promotion tests pass.

**Definition of done:** automatic discovery, collection, AI preparation, idempotent Neon staging, independent verification, automatic promotion of qualifying data, quarantine of everything else, and verified prediction-app consumption—all demonstrated on development with repeatable tests and no manual batch entry.


## Development database verifier design findings — 2026-12-23

This section records a fresh, read-only inspection of the live development catalog and data. It is not authorization to change existing canonical rows.

### Actual current data shape

- `openfooty.sources` has only identity/display fields, publisher, source_type, source_family, base_url and active. There is no domain-scope authority, field scope, competition scope, validity interval, or independence-group contract.
- `openfooty.source_lineage` currently has exactly one row and one source with lineage: `cornerflick → api-football-upstream` (`derived_from`). The inspected FotMob, PitchAPI and ESPN source records have no lineage rows. Source family strings are therefore not sufficient proof of independence.
- `evidence_records` retains source URL, source ID, observed/retrieved timestamps, excerpt, structured claim, content SHA-256, method version and classification. It has no raw-response/object reference or content bytes. A hash of the submitted excerpt cannot independently prove that the URL returned that excerpt.
- The evidence classification is mutable metadata and cannot be accepted as verifier input. A reviewer string is also not an attestation.
- `ingestion_item_observations` stores one candidate payload and one evidence ID per observation; no first-class relation links multiple independent evidence records to one canonical candidate.

### Canonical team-statistic duplication and prediction view behavior

The development branch currently has 79,807 `fixture_team_statistics` rows across 75,333 distinct fixture/team/metric slots. There are 4,436 slots with multiple rows, accounting for 4,474 excess rows:
- 4,066 duplicate slots have identical numeric values;
- 370 duplicate slots contain multiple distinct numeric values.

Statuses currently include 74,365 accepted, 1,540 provisional, one rejected and 3,901 superseded rows.

The existing `v_prediction_team_statistics` includes only accepted rows with evidence classification `verified`. The qualified view further requires all accepted rows in a fixture/canonical-team/metric slot to agree exactly (`min(value)=max(value)`) and then selects one row by source-type/metadata ranking. Thus conflicting slots are withheld from the qualified view, but same-value duplicate rows still exist in canonical storage and are not a suitable evidence-to-candidate model.

The lower-level `promote_ingestion_batch(uuid)` function builds canonical team-statistic identity using the evidence UUID. That means two corroborating sources can create two canonical rows for one business slot. The new verifier must not simply call the existing promoter once per evidence record and must not delete historical duplicates as a shortcut.

### Current promoter contract that blocks a safe partial-batch verifier

The existing `promote_verified_ingestion_batch(uuid)` wrapper checks only that every item in the batch has an observation and evidence classification exactly `verified`, then calls the lower-level promoter for the entire batch. The lower-level promoter iterates all provisional observations; it does not filter by evidence classification itself. It supports some item-level provisional/conflicted outcomes, but the wrapper's all-items gate means a single non-verified item blocks the whole batch.

Therefore the future verifier must not set selected observations to `verified` and then call the wrapper while leaving other observations provisional. Nor should it mark corroborating evidence as rejected/superseded merely to suppress canonical insertion. The implementation needs a new database-owned orchestration contract that selects a single representative per business natural key, preserves all corroborating evidence, and promotes only explicitly eligible candidate groups in one transaction. The existing lower-level promoter is not safe to reuse for team statistics without a perimeter-specific identity/linkage repair.

### Required next implementation sequence

1. Reconcile all missing migration history (including 031 and 034) and compare the complete live function/catalog state before creating the verifier migration.
2. Define source lineage as an explicit directed graph with transitive upstream resolution and cycle rejection. A shared upstream publisher means sources are not independent. Do not treat source family or URL hostname as independence.
3. Add narrowly scoped source authority rules (domain, competition/season, metric/perimeter, validity window, source role) with no generic official-source bypass.
4. Add immutable evidence capture references (content-addressed retained bytes or immutable object references) and validate the digest against retrieved content; submitted excerpts alone are insufficient.
5. Add candidate-group/evidence-link records: one business natural key + normalized value + multiple evidence IDs. Conflicting candidate groups remain quarantined.
6. Implement the first verifier perimeter narrowly (fixture results or team statistics only after the natural-key fix), with exact schema constraints, concurrency locks, append-only audit and item-level outcomes.
7. Implement a new SECURITY DEFINER orchestrator owned by `openfooty_owner`, fixed search_path, no dynamic SQL, and grant EXECUTE only to a dedicated verifier login after tests. It must never expose owner credentials.
8. Test on an isolated Neon branch (the project previously hit its branch limit; do not delete the preserved backup or dev branch to create space). Include concurrency, retry, source lineage, source authority, exact evidence digest, conflict, partial-batch and prediction-view assertions.
9. Only then wire a request-driven verifier endpoint; scheduled collection is a separate phase after multiple successful controlled runs. Keep cron disabled until explicit operational readiness is demonstrated.

### Important negative findings

- The existence of 86 promoted FotMob xG rows from manual population does not establish independent corroboration.
- The existing prediction view's conflict filter is a useful fail-closed consumer guard, not a substitute for a trustworthy verifier.
- No source metadata or current table proves that two publishers are independent.
- Do not use the current 79,807 canonical rows as evidence that the automated verification/promotion system is ready.


## Full migration directory versus live ledger — 2026-12-23

A fresh comparison of the Git `main` migration directory with the live development `openfooty.schema_migrations` ledger found:

| Live ledger version | Git `main` executable SQL | Current disposition |
|---|---|---|
| 002–012 | Present | Source files exist; migration 001 is present in Git but absent from the live ledger |
| 013–020 | Missing | Recovery branches contain fragments/source candidates; replay and exact reconciliation still required |
| 021–030 | Missing | A consolidated reconstructed final-state SQL exists under `docs/migrations/recovery/`; it is not a proven byte-for-byte record of each applied migration |
| 031 | Present | Exact migration source exists on `main` |
| 032 | Present | Exact migration source exists on `main` |
| 033 | Missing on current `main` | Exact source restoration is pending PR #1434 |
| 034 | Missing | Original SQL remains unrecovered; observed audit effects are not sufficient to reconstruct the exact routine/view/trigger changes |
| 035 | Present | Applied on development and permissions verified |

The live ledger contains versions 002 through 035 continuously. This is not yet a fully reconciled migration history. Do not apply or replay any of 013–034 based solely on this table, a reconstructed final-state file, or matching descriptions. The next migration must wait until the recovery plan has a deterministic baseline for the current live schema and all migration effects are represented in source control. Preserve the existing dev and backup branches; the Neon project branch limit must not be worked around by deleting them.


## 2026-12-23 follow-on engineering: verified team-statistic pipeline

The following work is now implemented as stacked, review-pending code candidates:

- PR #1437 adds full submitted-evidence capture, immutable claim/capture records, a separate trusted HTTP source-fetch attestation, source authority scopes, transitive `derived_from` lineage resolution, and evidence-linked candidate groups. It requires the fetcher to retrieve the registered HTTPS source itself and match the quoted numeric claim in the fetched response. Fetch failures use database-backed exponential backoff (initially 15 minutes, capped at 24 hours).
- PR #1438 disables the legacy per-evidence team-statistic promoter, adds an advisory-lock-backed active natural-key guard (including approved team aliases), and adds an owner-only candidate-group promoter. Existing duplicate rows are preserved; populated, conflicting, unverified or ambiguous slots fail closed.
- PR #1439 adds a Cron-only source-fetch verifier Worker. It fetches source URLs itself, rejects redirects/cross-host URLs/unsupported types/oversized responses, attests the response, registers evidence groups and calls the verified promoter. The ingestion Worker now requires a quoted numeric claim for team-statistic batches.

Validation: migrations 036–038 and both transactional SQL test blocks were executed together on the development branch inside a savepoint. The tests passed, including a real promotion into an unused fixture/team/metric slot, idempotent retry, conflict handling, shared-lineage rejection, source-host/base-path validation, fetch retry backoff, legacy-promoter blocking and direct duplicate-insert rejection. The savepoint was rolled back; the migration ledger and all verifier tables/indexes remained absent afterward.

Current state: these PRs are not merged; no migration has been applied; the scheduled verifier Worker is not deployed; no verifier Hyperdrive binding or dedicated verifier DB role has been provisioned; no source authority scopes have been pre-approved. The existing ingestion Worker remains request-driven and staging-only. Automatic population and verified promotion remain the required destination, but are not yet live.


## Verified continuation status — 2026-12-23 (after PRs #1448 and #1449)

This addendum supersedes earlier status statements in this document where they conflict with the live checks below.

### GitHub and Cloudflare

- PR #1448 (observation-scoped, side-specific team-statistic fetch attestations) is merged.
- PR #1449 (verifier schema-readiness guard) is merged.
- Both post-merge workflows for #1449 completed successfully: Worker deployment and repository Tests.
- The deployed verifier checks for migration 040 and `openfooty.evidence_observation_fetch_attestations` before it queries pending observations. If either is absent, it emits the bounded reason `migration_040_not_applied` and exits without source fetch or promotion.
- The Worker remains a team-statistic-only verifier. It does not provide general promotion for the other ingestion perimeters.

### Live development database — read-only verification

Project `red-pond-93820022`, branch `br-polished-block-biwg82yd`, database `openfooty`:

| Check | Verified value |
|---|---:|
| Migration 039 | Applied |
| Migration 040 | Not applied |
| Observation-scoped attestation table | Absent |
| Canonical `fixture_team_statistics` rows | 80,795 |
| Provisional team-statistic observations | 69 |
| Candidate groups | 0 |
| Legacy fetch attestations | 0 |
| Approved source authority scopes | 6 |
| Generic promotion execute for `openfooty_cloudflare_worker` | Denied |
| Dedicated team-stat promotion execute for `openfooty_evidence_verifier` | Granted |

No migration, canonical write, retry-state mutation, or permission change was made during this continuation. Production remains untouched.

### Migration-history gate remains in force

Migration 040 has been merged as code but has **not** been applied to the live development database. The repository still lacks a fully reproducible migration baseline: 013–020 require recovery/reconstruction review, 021–030 are represented by a consolidated reconstruction rather than their original individual scripts, and 034's exact applied SQL remains unavailable. Migration 033's executable file has since been restored to `migrations/033_simple_flow_cleanup.sql`, but its live effects still need reconciliation as part of the complete catalog comparison.

Do not apply migration 040, or any other new migration, until the migration-history gate is closed by a deterministic, reviewed comparison of the complete live catalog and relevant data effects against the repository's executable/reconstructed baseline. Do not fabricate migration 034 from its ledger description or observed data changes.

### Next actions

1. Complete and review the migration baseline reconciliation, preserving the live ledger and all protected Neon branches.
2. Once the gate is closed, apply migration 040 to development in a controlled transaction and run its SQL regression suite.
3. Observe the scheduled verifier after schema readiness; inspect exact source captures, per-observation attestations, candidate groups, and promotion outcomes.
4. Only then expand beyond team statistics through separate perimeter-specific, evidence-backed promotion logic. Do not restore generic promoter grants.


## Read-only recovery-branch comparison — 2026-12-23 (after PR #1450)

The existing Neon recovery branches were inspected using read-only catalog queries. No branches were deleted, no new compute was provisioned, and no database rows or permissions were changed.

### What the recovery branches establish

- `phase1-migrations-011-020-replay` (`br-calm-salad-bi9qw75i`) has ledger entries 002–020.
- `phase1-migrations-013-020-replay` (`br-falling-shape-bisrf9ty`) has ledger entries 002–020, with 013–020 replayed as a group after its parent state.
- `phase1-migrations-014-020-replay` (`br-sweet-block-bikwj7xl`) has ledger entries 002–030. Versions 021–030 share one applied timestamp and are a consolidated replay state, not proof of ten independently recovered original scripts.
- The separate `phase1-migration-013-replay` branch (`br-solitary-sound-bite8lun`) has ledger entries 002–013.
- The branches provide useful historical schema comparison points. Their ledger rows and catalog snapshots do **not** by themselves recover the original SQL or prove the exact data effects of the missing migrations. Keep the existing reconstruction/provenance labels.

### Catalog comparison: migration-030 replay versus current development

The read-only comparison returned:

| Catalog measure | 030 replay branch | Current development |
|---|---:|---:|
| `information_schema.tables` objects (tables plus views) | 55 | 64 |
| Views | 16 | 19 |
| Routines in `openfooty` | 9 | 21 |
| Indexes | 84 | 96 |

The 030 replay branch still contains `source_model_eligibility`; current development does not. Current development has newer ingestion/verifier objects, including `source_authority_scopes`, `ingestion_candidate_groups`, `ingestion_candidate_group_evidence`, `evidence_fetch_retry_state`, `evidence_fetch_attestations`, `evidence_content_captures`, and `team_statistic_status_audit`. Several prediction-facing view definitions also differ. These deltas span migrations 031–039 and cannot safely be attributed to migration 034 alone.

### Migration 034 data-effect evidence

Current development contains these append-only status-audit groups:

- 988 rows changed to `provisional` where the evidence classification was `provisional`, with reason: supporting evidence classification was not verified; original observation/evidence retained.
- 8 rows changed to `superseded` where the evidence classification was `provisional`, with reason describing a partial 0–1 source snapshot superseded by the completed 1–1 result and separately evidenced completed-match statistics.
- A further 26 `superseded` audit rows have `verified` evidence and concern mixed-provider/FotMob xG replacement policy; they must not be conflated with the 996 provisional-evidence changes above.

Current canonical team-statistic status counts are 75,353 accepted, 1,540 provisional, 1 rejected, and 3,901 superseded. There are 69 provisional team-statistic ingestion observations. Migration 040 remains absent from the live ledger, and the observation-scoped attestation table remains absent.

These data effects support the known description of migration 034, but they do not reconstruct its exact SQL, affected view definitions, function bodies, triggers, or ordering. The 030 replay branch is not a pre-034 snapshot of the current development database. Migration 034 therefore remains an unresolved migration-history blocker.

### Updated next action

Use the recovery branches as comparison baselines, not as executable migration sources. The next recovery task is to produce a deterministic object-by-object diff for migrations 031–039 and a separately reviewed data-effect record for 034. In particular, recover the exact pre-034 and post-034 definitions/effects from authoritative Git commit/artifact sources if possible. If that cannot be done, document the precise unrecoverable gap and build a reviewed current-state baseline without claiming the original 034 SQL was recovered.

**Safety decision unchanged:** do not apply migration 040 or any other new migration to development until the migration-history gate is formally closed. Do not alter canonical rows, migration ledger entries, promotion grants, or production.
