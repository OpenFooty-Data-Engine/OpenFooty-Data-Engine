# Live Neon ingestion reconciliation — verified findings

**Date:** 2026-12-23  
**Target inspected:** Neon project `red-pond-93820022`, branch `br-polished-block-biwg82yd`, database `openfooty`  
**Access mode:** SQL transaction explicitly set to READ ONLY.  
**Scope:** findings that must be resolved before any canonical-promotion implementation.

## 1. Migration history mismatch is larger than first suspected

The live `openfooty.schema_migrations` table contains versions 002 through 034 inclusive.

The GitHub `main` branch `migrations/` directory currently contains:
- 001 through 010;
- 031 and 032.

It does not contain the live-applied migration files 011 through 030, 033 or 034. Migration 001 exists in GitHub but is not listed in the live `schema_migrations` table. This may be intentional for 001; confirm its exact semantics.

Descriptions recorded in Neon for 011–030 are:
- 011 Count cross-season history and require three stat-bearing matches
- 012 Add reversible team identity aliases for cross-season readiness
- 013 Compare fixture identity independently of mutable schedule and lifecycle fields
- 014 Add evidence-backed controlled supersession for incorrect accepted fixture results
- 015 Add controlled evidence-backed fixture result conflict resolution
- 016 Add evidence-backed quarantine for unscored Serie B placeholder results
- 017 Add controlled evidence-backed fixture lifecycle updates
- 018 Ignore provider-specific round labels when matching existing league fixture identity
- 019 Auditable approved duplicate fixture reconciliation
- 020 Add auditable registration for pre-existing fixtures without canonical keys
- 021 Phase 1 identity evidence, canonical prediction IDs and review manifests
- 022 Phase 1 identity review prioritization with provider alias crosswalk metadata
- 023 Fail closed on pending team identity mappings and distinguish date-only schedule placeholders
- 024 Require approved identity merges across prediction and reconciliation views
- 025 Include fixtures with no current schedule observation in Phase 1 schedule gap review
- 026 Align statistics readiness with four available core match metrics; keep xG optional
- 027 Allow current-season tactical profiles across competitions for cross-competition fixtures
- 028 Expose season scope for team-season tactical assessments in prediction view
- 029 Expose season labels for cross-competition team tactical assessments and exclude test assessment
- 030 Fail-closed source-scoped prediction eligibility for team statistics
- 031 Remove provider approval gate from prediction team statistics
- 032 Allow team-statistic promotion through approved team identity merges
- 033 Remove retired source eligibility and operational metadata objects
- 034 Fail closed on provisional team-statistic evidence; audit supersessions; protect prediction views

**Consequence:** the migration history cannot currently be reproduced from the repository. No new migration should be applied until the exact SQL and effects for 011–030 and 033–034 are recovered from authoritative commit/artifact sources or reconstructed from a complete, reviewed schema diff. Do not fabricate migration files from descriptions.

## 2. Current function security metadata

Read-only catalog inspection returned:

| Function | Owner | SECURITY DEFINER | search_path | Definition length |
|---|---|---:|---|---:|
| `stage_ai_ingestion_batch(uuid,jsonb)` | openfooty_owner | yes | `pg_catalog, openfooty, public` | 4,251 chars |
| `promote_verified_ingestion_batch(uuid)` | openfooty_owner | yes | `pg_catalog, openfooty` | 1,205 chars |
| `promote_ingestion_batch(uuid)` | openfooty_owner | yes | `pg_catalog, openfooty` | 54,832 chars |

The staging function's SECURITY DEFINER search path includes `public`, unlike the other two functions. This must be reviewed. Any new SECURITY DEFINER function must use a fixed, trusted search_path and schema-qualified references. Do not change the existing function until all dependencies and compatibility effects are understood.

## 3. Existing execute grants

The live routine-privilege catalog shows:
- `openfooty_cloudflare_worker` can execute `stage_ai_ingestion_batch` and `promote_verified_ingestion_batch`;
- `openfooty_ingest` can execute `promote_verified_ingestion_batch`;
- `openfooty_ingestion_worker` can execute `promote_verified_ingestion_batch`;
- `openfooty_owner` can execute all three functions.

The Worker source currently calls only the staging function. The verified wrapper's execute grant means the Worker role has the capability to invoke the SECURITY DEFINER verified-promotion wrapper directly. The wrapper currently requires every batch item to have an observation and an evidence record classified exactly `verified`, otherwise it returns no promotion rows. The Worker role's effective privileges, membership and visibility must be audited as a security boundary; do not assume that "no direct canonical table write" alone means there is no privileged promotion capability.

## 4. Verified verified-promotion wrapper behaviour

The exact live definition of `promote_verified_ingestion_batch(uuid)`:
- checks that the batch contains at least one item;
- left joins every item to its observation and evidence;
- requires every item to have both and evidence classification exactly `verified`;
- only if the entire batch passes, calls `promote_ingestion_batch(batch_id)`;
- otherwise returns zero rows.

It does not itself verify independent sources, source authority, evidence URL/content correspondence, fixture identity, payload correctness, or source agreement. It is an evidence-classification gate, not an independent verifier.

## 5. Staging function details

The exact live staging function:
- computes a SHA-256 batch payload hash;
- inserts a batch with `atomic_mode=true`;
- loops through items;
- checks supported perimeter, non-empty object natural key/payload/evidence, active source, HTTPS-prefixed URL, 20+ character content and method version;
- inserts evidence with classification hardcoded to `provisional`;
- inserts batch item and observation with promotion status `provisional`;
- sets batch status to `partial`;
- has no visible idempotent retry branch: it inserts the batch row and will encounter a uniqueness/constraint error on a repeated batch ID rather than return the original outcome.

Worker validation is stricter than the database in some fields, but the database function remains the authoritative boundary. The database URL check only verifies a string prefix `https://`; it does not parse the URL or prove the captured content belongs to it.

## 6. Prediction-facing team-statistic view behaviour

The exact live `v_prediction_team_statistics` view:
- selects only canonical team-statistic rows with status `accepted`;
- joins evidence;
- requires evidence classification exactly `verified`;
- maps approved team identity merges to canonical team IDs.

The `v_prediction_qualified_team_statistics` view:
- groups by fixture, canonical team and metric;
- computes minimum and maximum accepted values;
- only returns a slot when minimum equals maximum;
- chooses one representative row using evidence classification, source type, confidence and timestamps.

This is a useful fail-closed conflict guard. Preserve it. Do not replace it with "latest row wins" or an averaging rule.

## 7. Canonical and ingestion objects confirmed

The live schema includes canonical tables for fixtures, results, schedules, team/player statistics, standings, tactical assessments/profiles, availability, teams, players and venues. It also includes ingestion batches/items/observations, evidence records, ingestion conflicts, canonical change log, team statistic status audit, source lineage and prediction-facing views.

Relevant tables and columns observed:
- `evidence_records`: source_id, source_url, source_native_id, published_at, observed_at, retrieved_at, excerpt, structured_claim, content_sha256, method_version, classification, confidence, reviewer, reviewed_at.
- `ingestion_batches`: batch_id, contract_version, payload_sha256, submitted_by, submitted_at, status, atomic_mode, item_count, metadata.
- `ingestion_batch_items`: batch_item_id, batch_id, item_key, perimeter, natural_key, item_sha256, status, outcome_code, outcome_detail.
- `ingestion_item_observations`: observation_id, batch_item_id, evidence_id, perimeter, natural_key, candidate_payload, payload_sha256, promotion_status, reviewed_at, reviewed_by, review_note.
- `ingestion_conflicts`: batch_item_id, perimeter, natural_key, existing_value, candidate_value, reason_code, status, resolution_note, resolved_by, resolved_at.
- `fixture_team_statistics`: fixture_id, team_id, statistic_id, evidence_id, numeric_value, recorded_at, valid_at, status.

## 8. Neon isolated-branch blocker

A new child branch with `no_compute=true` was requested from the inspected development branch. Neon rejected creation with HTTP 422: `branches limit exceeded`. No branch was deleted, no existing branch was repurposed, and no test migration was run.

Before isolated tests, identify an explicitly disposable branch with a verified parent and snapshot or obtain a branch slot. Do not choose a branch based on its name alone.

## 9. Immediate next actions

1. Recover the missing SQL files 011–030 and 033–034 from authoritative sources; if not recoverable, produce a carefully reviewed baseline reconstruction with explicit acknowledgement that it is not the original migration history.
2. Compare the complete live schema/function/view/trigger/constraint/grant state against repository state.
3. Inspect the full 54 KB promoter function branch by branch and map each perimeter's canonical keys and state transitions.
4. Audit Worker role memberships and every EXECUTE grant, especially the currently granted SECURITY DEFINER promotion wrapper.
5. Audit source lineage and source registry before defining independence or authority exceptions.
6. Resolve the Neon branch-limit blocker without deleting an unverified branch.
7. Only then author SQL/Worker changes and tests.

**No data mutation was performed during this inspection.**


## 10. Further security and source-lineage findings

### Public schema and SECURITY DEFINER search path
The `public` schema is owned by `pg_database_owner`; its ACL does not grant CREATE to PUBLIC. The inspected `openfooty_cloudflare_worker` and `openfooty_ingestion_worker` roles also do not have CREATE on `public` or `openfooty`. This reduces the immediate schema-object injection risk from the staging function's `public` search-path entry, but the entry is still unnecessary ambient resolution and should be removed in a reviewed change by explicitly qualifying extension functions (the live `digest` function is in `public`). Do not change the function until its exact dependencies are accounted for.

### Distinguish the Worker role from a legacy ingestion login
The inspected roles are distinct login roles with no inherited role membership rows:
- `openfooty_cloudflare_worker`: no direct canonical-table INSERT/UPDATE/DELETE grants in the inspected grant listing; SELECT on canonical/ingestion tables and EXECUTE on staging plus verified-promotion functions.
- `openfooty_ingestion_worker`: a separate login role with direct INSERT on evidence/batch/item tables and direct write privileges on `fixture_reconciliation_audit`, `team_identity_merges`, `team_statistic_status_audit`, and multiple views. It has DELETE on at least `fixture_reconciliation_audit`, `team_identity_merges` and `team_statistic_status_audit`.
- `openfooty_ingest`: NOLOGIN role with staging-oriented grants, including INSERT on `sources`.

The legacy `openfooty_ingestion_worker` permissions are materially broader than the Cloudflare Worker role and must be treated as a separate security review. Do not revoke or alter them until the actual consumers and their purpose are identified. They are not evidence that the Cloudflare Worker itself has those privileges.

### Source lineage is present and already useful
The live `source_lineage` table has an explicit Cornerflick `derived_from` API-Football relationship. The notes identify the archived raw-data metadata supporting this relationship and explicitly require treating Cornerflick and API-Football as one lineage for independence checks. API-Football's source record is inactive. This is a concrete existing model to preserve and extend, not a reason to invent a parallel lineage system.

The source registry also contains broad and inconsistent `source_family` values (including `official-league-results`, `official_league_results`, `official-club-match-reports`, `sports_results`, `match_statistics`, `fbref`, and `openfootball`). Therefore, `source_family` is not sufficiently normalized or authoritative to serve alone as an independence key.

### Batch retry behaviour
The exact staging function inserts `ingestion_batches` directly using the supplied `batch_id`, computes a payload SHA-256, and has no existing-duplicate lookup/return path. A repeated batch ID therefore does not currently behave as an idempotent replay; it will hit a database uniqueness/constraint failure. The planned implementation must preserve the payload hash and distinguish exact replay from ID reuse with different content.

### Current source registry model limitation
The existing lineage relation stores `source_id`, `upstream_source_id`, `relationship` and notes. This is sufficient to represent known derivation edges such as Cornerflick → API-Football, but independence resolution must traverse transitive lineage and handle multiple upstreams/cycles safely. A single direct-edge lookup is insufficient.

**All additional queries in this section were read-only. No grants, function definitions, source rows or canonical records were changed.**


## 11. Correction after inspecting the repository's migration-recovery artifacts

The earlier finding that all migrations 011–030 were simply missing needs precision.

The repository already contains a recovery ledger and reconstruction artifacts under `docs/migrations/recovery/`, discoverable on the `simple-flow-cleanup` branch associated with open PR #1423:
- `NEON_MIGRATION_LEDGER_002_TO_030.md` documents the recovery history and exact limits of what is known.
- Migration 013 has an original SQL artifact recovered from orphaned commit `8abeacff3917d0a9ee94422a9fce32da896e9d2b`, plus a replayable copy.
- 011–012 and 014–020 have reconstructed candidate SQL, explicitly not original sources.
- 021–030 have a consolidated reconstructed final-state SQL candidate, not the original individual migration sequence.
- The ledger says the consolidated 021–030 candidate was replayed and schema-compared to the development branch with only documented exceptions. This is useful validation, but it does not establish the original migration sequence or reproduce data migrations/rows.
- The ledger also records a recovery snapshot and test branches, including `recovery-pre-delete-2026-12-21T1100Z`, `phase1-migration-010-baseline-recovery`, `phase1-migrations-011-012-replay`, `phase1-migration-013-replay`, `phase1-migrations-014-020-replay-v2` and `phase1-migrations-014-020-replay`. Their existence does not by itself make any one branch disposable or safe to repurpose.

Migration 033 is also recoverable as an exact SQL candidate from the open PR #1423 branch:
`migrations/033_simple_flow_cleanup.sql`.
It drops `openfooty.source_model_eligibility` and the three retired public operational metadata tables, then records migration 033. The PR is still open; do not merge it automatically as part of this repair. The live DB ledger records 033, so verify that the SQL actually applied to the live branch matches this candidate before relying on it.

Migration 034 remains the unresolved file: its live ledger description is known, but no matching migration file was found in the current main migrations directory or the inspected PR #1423 changes. Recover its exact SQL from the operator execution record, relevant Neon query history, deployment artifact or authoritative commit before attempting a replay. Do not reconstruct 034 solely from its description.

### Revised migration-recovery status

| Versions | Evidence | Status |
|---|---|---|
| 011–012 | Reconstructed SQL candidates; replayed from 010 baseline with documented schema validation | Reconstructed, not original |
| 013 | Original SQL recovered from orphaned commit; replayable copy tested | Original recovered |
| 014–020 | Reconstructed individual candidates with targeted function/schema validation | Reconstructed, not original |
| 021–030 | Consolidated final-state reconstruction, replayed/schema-compared with documented exceptions | Reconstructed final state, not original sequence |
| 033 | Exact candidate exists on open PR #1423 branch | Recoverable; verify applied bytes before use |
| 034 | Only live ledger description confirmed so far | Unresolved |

Do not claim that the database is unrecoverable: substantial recovery work already exists. Equally, do not treat reconstructed candidates as original migration files or replay them against the live branch without a deliberate baseline comparison and independent review.


## 12. Follow-up verification: role scope, view grants and migration 034 effects

### Migration 034's observed data effects

The live audit table contains 996 rows, all recorded at `2026-12-22 17:26:56.942+00` by actor `openfooty-evidence-integrity-repair`:
- 988 rows changed from `accepted` to `provisional`, with evidence classification `provisional`;
- 8 rows changed from `accepted` to `superseded`, with evidence classification `provisional`.

This is strong evidence of the data-repair operation associated with migration 034's description, but it is not the migration's original SQL. Preserve this distinction. Current team-statistic rows include accepted/verified, provisional/provisional, provisional/verified, and superseded rows across verified, provisional and unknown evidence classifications. The prediction views' filters remain important.

### Role attributes and effective grants

Catalog checks confirm:
- `openfooty_cloudflare_worker` is a LOGIN role, not a member of another role in the inspected membership catalog; it is not superuser, does not create roles/databases, and does not bypass RLS.
- `openfooty_ingestion_worker` is a separate LOGIN role with the same non-superuser/non-bypass attributes, and no inspected inherited membership.
- `openfooty_ingest` is NOLOGIN.
- All three SECURITY DEFINER routines are owned by `openfooty_owner`.
- The Cloudflare Worker role has EXECUTE on `stage_ai_ingestion_batch` and `promote_verified_ingestion_batch`, but not on `promote_ingestion_batch`.
- The legacy `openfooty_ingestion_worker` also has EXECUTE on `promote_verified_ingestion_batch`, but not the underlying promoter directly.

The Cloudflare Worker role has SELECT grants on many canonical and ingestion tables, including source lineage, evidence, statistics, audit and prediction views. The inspected grant listing shows no direct INSERT/UPDATE/DELETE grants on canonical domain tables for this role.

The legacy role has 14 non-SELECT privilege entries on base objects: INSERT on evidence/batch/item/source tables; INSERT/UPDATE/DELETE on `fixture_reconciliation_audit`, `team_identity_merges` and `team_statistic_status_audit`. It also has DML grants on a set of views, but the inspected views report `is_updatable=NO` and `is_insertable_into=NO`; those view grants do not make those particular views writable. The legacy base-table grants remain significant and must not be revoked until their consumers are identified.

### Source lineage and registry observations

The current lineage graph has one recorded edge: Cornerflick `derived_from` API-Football. The source registry includes many active records with inconsistent `source_family` labels and mixed source types (official, league, club, statistics, media, research and other). Some active records are general AI-research discovery hosts rather than validated statistical publishers. Therefore:
- an active source record is not, by itself, proof of authority for every perimeter/metric;
- source family is not a reliable independence key;
- the verifier needs perimeter-scoped source eligibility and transitive lineage traversal;
- no broad source-family shortcut should allow an otherwise unqualified source to promote canonical facts.

### Promotion and idempotency implications

The full promoter's team-statistic branch and the table constraint were inspected. The unique key includes `evidence_id`, so multiple evidence rows for the same fixture/team/statistic/value are permitted. A future verifier must select exactly one canonical representative for each natural-key claim and retain corroborating evidence without passing every corroborator through the current promoter as a separate canonical write. The qualified prediction view can detect value disagreement, but it is not a substitute for preventing duplicate canonical writes.

**This section is based on read-only catalog and SELECT queries. No database object, grant, role, evidence classification or canonical row was changed.**


## 13. Additional recovery and consumer-tracing pass (2026-12-23)

### Legacy-role consumer search

A GitHub code search for `openfooty_ingestion_worker` across the visible OpenFooty-Data-Engine organization returned only four matches, all in migration-recovery documentation or schema-diff/reconstruction artifacts. No executable source file, workflow, deployment manifest or application consumer was returned. A second search for the migration description and the actor marker did not locate an authoritative migration file or implementation.

This narrows the public-repository search but does **not** prove that the legacy LOGIN role has no consumers: GitHub code search cannot establish whether private/external repositories, manually configured clients, environment secrets, or operator scripts use its credentials. Do not revoke its grants or reset its password on this evidence alone. The next authoritative consumer check must inspect connection-secret *names and references* in all connected deployments/workflows and operator-managed clients without exposing secret values.

### Neon query-history availability

The Neon branch query-log endpoint returned no PostgreSQL endpoint log records for the seven-day lookback when filtered for `team_statistic_status_audit`. The inspected database also does not have `pg_stat_statements` or `pgaudit` installed, and no query/history/audit table was found in the checked application schemas. Therefore the original 034 statement was not recoverable through the available query-history surface in this pass. This is an observability limitation, not evidence that the migration was never run.

### Current branch inventory and isolation constraint

A fresh inventory returned ten branches: the default `main`, the active `rebuild-schema-dev` branch, a pre-delete recovery snapshot, the 010 baseline, and six migration replay/backup branches. Their parent relationships and recent update timestamps confirm that these are working or recovery artifacts, not obviously disposable scratch branches. The previous attempt to create an isolated no-compute branch was rejected by Neon because the project branch limit was reached. No branch was deleted, reset, repurposed or otherwise modified.

### Resulting gate

The exact 034 SQL and legacy-role consumer identity remain unresolved. The public code search and available Neon query telemetry do not close either gap. Continue to keep PR #1431 as a draft and the Worker in staging-only mode; do not widen the promotion path, revoke legacy grants, or consume a recovery branch as a test environment without a verified recovery point and explicit owner decision.

**This follow-up was read-only apart from this documentation update. No database records, roles, grants, branches, Worker code, or deployments were changed.**


## 14. Promoter perimeter and key mapping pass

The live `promote_ingestion_batch(uuid)` definition was re-read from the development database and its `CASE v_item.perimeter` branches were enumerated. The function currently has explicit branches for:

| Perimeter | Internal lookup / key shape | Canonical write path |
|---|---|---|
| `competition` | `competition_key` | `competitions`, `canonical_entity_keys` |
| `season` | `season_key`, depends on competition | `competition_seasons`, `canonical_entity_keys` |
| `team` | `team_key` | `teams`, `canonical_entity_keys` |
| `venue` | `venue_key` | `venues`, `canonical_entity_keys` |
| `player` | `player_key` | `players`, `canonical_entity_keys` |
| `fixture` | `fixture_key`; season/home/away dependencies and fixture identity checks | `fixtures`, team-season memberships, optional external IDs, `canonical_entity_keys` |
| `fixture_schedule` | `fixture_key + evidence_id` | `fixture_schedule_observations` |
| `result` | `fixture_key + result_basis + evidence_id` | `fixture_results` |
| `team_key_link` | `team_key` | Adds/validates a canonical team entity-key link; requires verified evidence |
| `fixture_key_link` | `fixture_key` | Adds/validates a canonical fixture entity-key link; requires verified evidence and identity/dependency checks |
| `team_alias` | `team_key + lower(alias)` | `team_aliases`, `canonical_entity_keys` |
| `player_team_spell` | `player_key + team_key` | `player_team_spells`, `canonical_entity_keys` |
| `team_statistic` | `fixture_key + team_key + metric_key + evidence_id` | `fixture_team_statistics`, statistic definition, `canonical_entity_keys` |
| `player_statistic` | `fixture_key + player_key + metric_key + evidence_id` | `fixture_player_statistics`, statistic definition, `canonical_entity_keys` |
| `standing_snapshot` | `season_key + as_of_at + snapshot_kind` | `standings_snapshots`, child `standing_rows`, `canonical_entity_keys` |
| `tactical_assessment` | `team_key + dimension_key + optional fixture_key` | `tactical_dimensions`, `tactical_assessments`, `canonical_entity_keys` |
| `tactical_profile` | `team_key + optional season_key + profile_version` | `team_tactical_profiles`, `canonical_entity_keys` |
| `availability` | `player_key + event_type` | `availability_events`, `canonical_entity_keys` |

Important implications from the live code:
- Schedule and result keys explicitly include `evidence_id`; statistic keys include it too. Those are evidence-row identity keys, not safe business natural keys for corroboration. A verifier must separately group on the true perimeter natural key and normalized candidate value.
- The schedule/result branches compare candidate evidence against existing canonical facts and can return `conflicted`; they must not be treated as a generic upsert.
- Team/player statistics create statistic definitions if absent (with `ON CONFLICT DO NOTHING`) and then write one row per evidence ID. Team statistics derive accepted/provisional/rejected row status from the evidence classification at promotion time. This makes classification and evidence validation prerequisites, not optional metadata.
- Standing snapshots create a parent snapshot and child rows. Validation must be batch-atomic across the entire snapshot; partial child-row promotion would create an incomplete canonical table.
- Tactical assessment/profile and availability branches have distinct dependency checks and natural keys; a generic cross-perimeter hash comparison is insufficient.
- `team_key_link` and `fixture_key_link` are special identity-link operations, not ordinary facts. Both require verified evidence and perform explicit existing-identity checks.
- The function has a default branch that leaves unknown/unimplemented perimeters provisional with `AUTO_PROMOTION_NOT_YET_IMPLEMENTED_FOR_PERIMETER`. Therefore, staging support must never be mistaken for canonical promotion support.

This is a mapping of the current implementation, not approval to invoke it. The verifier must validate each perimeter against its actual canonical semantics, and tests must prove one canonical representative with retained corroborating evidence. The function definition was inspected read-only; no data or database object was changed.


## 15. Critical correction: the legacy Python CLI path and actual runtime role

A deeper source-to-permission trace found a second ingestion implementation that was not captured by the earlier Worker-only review:

- `src/openfooty/neon_ingestion.py` defines `NeonIngestionService.submit()`. It validates a packet, creates/reuses source attribution, inserts evidence and batch/observation rows, then directly executes `openfooty.promote_ingestion_batch(uuid)` inside the same transaction.
- `src/openfooty/cli.py` exposes this through `openfooty neon-submit`; `neon-verify` reads the resulting batch. `docs/CHATGPT_DATABASE_INTEGRATION.md`, README and AGENTS describe this older path as the normal ingestion route and claim structural/relational validation with automatic promotion.
- The Python packet contract permits evidence classifications including `verified`; the submit method writes the supplied classification into `evidence_records`. The service's own documentation says this is not independent fact-checking or source approval.
- The database role inventory shows a live LOGIN role `openfooty_ingest_runtime` that inherits `openfooty_ingest`. This is distinct from the historical `openfooty_ingestion_worker` role. Neither has an active session in the inspected development database at query time.
- Effective privilege checks show `openfooty_ingest_runtime` can INSERT the staging/evidence records through its inherited group role and can EXECUTE `promote_verified_ingestion_batch(uuid)`, but **cannot EXECUTE `promote_ingestion_batch(uuid)` directly**. The same is true for `openfooty_ingestion_worker` and `openfooty_cloudflare_worker`. The old Python CLI's direct promotion call should therefore fail with permission denied when run under the intended least-privilege runtime login. This is a useful DB-side boundary, but it also means the documented CLI path is inconsistent with the live grants.
- The verified-promotion wrapper is executable by all three non-owner ingestion logins. It checks only that every item in the batch has an observation and evidence classification exactly `verified`, then calls the underlying promoter as its SECURITY DEFINER owner. It does not establish independent sources, source authority, content-to-URL correspondence, identity certainty or cutoff compliance. Because the Python service accepts caller-supplied `verified` classification and can insert evidence rows, this wrapper's current gate is not a trustworthy independent-verification boundary.
- The Cloudflare Worker source still calls only `stage_ai_ingestion_batch`; it does not call the wrapper. Its current behaviour remains staging-only. However, its database role has the capability to execute the wrapper if future code or an alternate caller invokes it.
- The historical `openfooty_ingestion_worker` role is not a member of `openfooty_ingest`; it has separate legacy DML grants on audit/identity tables and EXECUTE on the verified wrapper. The active intended Python runtime is instead `openfooty_ingest_runtime` (member of `openfooty_ingest`). A public code search did not find a connection configuration explicitly naming the historical role. The runtime URL is read from `OPENFOOTY_CANONICAL_DATABASE_URL`; repository searches found no checked-in workflow that configures that secret, but GitHub secret values/references in external deployments cannot be inspected through public code search.
- The `openfooty_owner` role inherits multiple application and ingestion roles, including `openfooty_ingest_runtime` and `openfooty_ingestion_worker`, and has direct execute permission on the underlying promoter. It must never be used as an externally reachable service credential.

### Immediate consequence and safety gate

The canonical-promotion risk is not that the ordinary least-privilege Python runtime can directly execute the promoter; it cannot. The risk is that the SECURITY DEFINER verified-promotion wrapper is broadly executable and trusts a mutable/caller-provided `verified` classification. Until that boundary is repaired, the wrapper must not be called by the Worker, Python CLI, or any external integration. The existing Python CLI is not a safe workaround: it attempts a direct call that its intended runtime role is not permitted to make, and its documentation overstates the validation guarantees.

Do not change grants or credentials in this documentation pass. Before any permission repair, inventory all configured uses of `OPENFOOTY_CANONICAL_DATABASE_URL`, identify whether any operator intentionally uses the owner login, test the replacement orchestrator in an isolated branch, and then remove wrapper EXECUTE from non-owner ingestion logins as part of a reviewed, tested migration. Keep the Worker staging-only. No canonical writes, role changes, permission changes, branch mutations or deployments were made in this pass.


## 16. Deployed Worker configuration rechecked (2026-12-23)

A fresh read-only Cloudflare architecture inspection confirms the deployed `openfooty-neon-ingest` Worker is on one 100%-traffic version, with the expected Hyperdrive resource binding and workers.dev endpoint. No Cron schedule, custom domain, route, or incoming Worker service binding was reported in the inspected relationships. Logs are enabled and traces are disabled. This is deployed-configuration evidence; it does not establish observed traffic or prove that no external caller knows the workers.dev URL. The Worker source and previous successful smoke test still show that its POST handler calls only the provisional staging function.

This inspection made no Cloudflare configuration or deployment changes.


## 17. Containment implementation prepared on the safety branch (2026-12-23)

### Corrected effective privilege matrix

A fresh direct ACL and effective-privilege query confirms:

| Role | Direct promoter EXECUTE | Verified-wrapper EXECUTE | Staging function EXECUTE |
|---|---:|---:|---:|
| `openfooty_ingest` (NOLOGIN group) | No | Yes | No |
| `openfooty_ingest_runtime` (LOGIN, inherits group) | No | Yes (inherited) | No |
| `openfooty_cloudflare_worker` (LOGIN) | No | Yes | Yes |
| `openfooty_ingestion_worker` (LOGIN) | No | Yes | No |
| `openfooty_owner` (LOGIN, function owner) | Yes | Yes | Yes |

The actual function ACLs show the underlying promoter is owner-only. The verified wrapper is executable by the group role and both separate ingestion logins. The Worker role has staging-function execution. The Python runtime inherits the wrapper grant from `openfooty_ingest`. The owner role is a member of several roles, including `neon_superuser`; do not use it as a service credential.

This resolves a previous ambiguity: the Python CLI's direct promoter call should fail under its intended runtime login, while the wrapper remains an effective promotion path unless its grant is removed.

### Python path containment change (safety branch only)

The Python `NeonIngestionService.submit()` implementation on this PR branch now:
- rejects any incoming evidence classification other than `provisional`;
- stages the evidence and observation rows;
- marks the batch `partial` (staged/pending);
- never calls either `promote_ingestion_batch` or `promote_verified_ingestion_batch`;
- returns an explicit response that no canonical promotion was attempted.

Unit tests were updated to expect provisional staging, same-payload replay, and rejection of caller-supplied `verified`. The fake database cursor also asserts that submission emits no promotion-function SQL. These tests have not yet been observed running in CI; no successful workflow run is claimed.

### Proposed permission containment migration 035

A new, un-applied candidate `migrations/035_revoke_unverified_promotion_execution.sql` revokes both promotion functions from PUBLIC, `openfooty_ingest`, `openfooty_ingestion_worker`, and `openfooty_cloudflare_worker`, while preserving owner execution. The inherited runtime loses the wrapper capability when the group grant is revoked. The migration includes post-revoke assertions and records schema migration 035.

The SQL permission test was updated to assert that ingestion roles cannot execute either promotion function and retain only staging privileges. Migration 035 and its SQL test are not yet validated on an isolated database branch; the Neon project branch limit remains full. The migration has not been applied to the live development branch.

### Deployment/operational status

The repository safety branch is still a draft PR. Main has not received these Python, test, permission-migration or documentation changes. The deployed Worker remains on the previous staging-only implementation. No Neon roles, grants, data, migration ledger, Cloudflare configuration or deployments were changed.


## 18. Migration 035 transactional rehearsal passed (2026-12-23)

The exact five executable statements from proposed migration 035 were rehearsed against the live development branch inside a transaction protected by a savepoint. The rehearsal applied both REVOKEs temporarily, ran the migration's postconditions, executed the full updated `tests/sql/neon_ingestion_permissions.sql` assertion block, rolled back to the savepoint, and checked the final state.

Results:
- Migration preconditions passed.
- Both REVOKE statements executed successfully.
- All post-revoke privilege assertions passed: the ingest group/runtime, Cloudflare Worker and historical ingestion login had neither direct promoter nor verified-wrapper EXECUTE; `openfooty_owner` retained both.
- The full updated SQL permission test passed, including staging-only Worker and read-only prediction-role assertions.
- After rollback, `schema_migrations` had no persistent 035 row and the original wrapper grants were restored for the non-owner roles. This confirms the rehearsal left no permission or migration-ledger changes behind.

This is a successful transactional rehearsal of the SQL and database permission assertions on the actual development schema, not a committed migration. Migration 035 remains unapplied. The Python unit suite still has no observed CI run, and the migration still needs independent review plus a durable backup/rollback checkpoint before application.


### Additional in-organization consumer trace

A further organization-wide code search for the deployed Worker name/hostname and `OPENFOOTY_INGEST_TOKEN` found only the Worker source, its deployment workflow and the manual staging smoke-test workflow. The smoke test calls the Worker with the staging token and expects HTTP 202; it does not call the verified-promotion wrapper. Searches for `OPENFOOTY_CANONICAL_DATABASE_URL` found only the Python service and documentation examples, with no checked-in GitHub Actions workflow reference. No other visible organization repository references the legacy role or the verified-promotion wrapper.

This establishes that no additional in-organization code consumer was found. It still cannot inspect hidden secret values, external deployments, operator-managed connection strings or private repositories. Keep that caveat in the migration approval gate.


## 19. CI and live Worker recheck (2026-12-23)

The latest PR head `10317230b0ad36f3a50a39d7b4dbd5c38aad83f2` now has successful GitHub Actions checks:
- `Tests`: passed. The test job's install, test, formatting/lint, CI report and enforcement steps all succeeded.
- `Shared Agent Runtime Contract`: passed.
- `Read-only PR audit`: passed.
- `validate-handoff`: passed.
- The two live-source smoke-test workflow jobs reported success but recorded their collection steps as skipped/not applicable; they are not evidence of new source data being collected.

The latest PR has no review objects submitted yet; the independent audit workflow succeeded, but that is not the same as a human/maintainer approval. The PR remains draft.

A live request to the deployed Worker's `/healthz` endpoint returned `ok:true`, service `openfooty-neon-ingest`, mode `staging-only`. Cloudflare's current architecture read shows the deployed version at 100% traffic, with Hyperdrive bound and workers.dev enabled; no schedule/Cron Trigger is configured. This confirms current health/configuration, not continuous ingestion or proof of recent request volume.

No Worker deployment or Neon mutation was performed during this recheck.


## 20. Superseding operational state — 2026-12-23

This section supersedes earlier statements in this document about migration 035 being unapplied, the old Python promotion path, and non-owner wrapper grants. Earlier sections remain historical evidence snapshots.

### Migration 035 and current permissions

Migration 035 is now applied on Neon development branch `br-polished-block-biwg82yd` (project `red-pond-93820022`), with its SQL permission test passing. It revokes EXECUTE on both `promote_ingestion_batch(uuid)` and `promote_verified_ingestion_batch(uuid)` from `PUBLIC`, `openfooty_ingest`, `openfooty_ingestion_worker`, and `openfooty_cloudflare_worker`. Those roles cannot invoke either promotion function. `openfooty_owner` retains execution. Production was not changed.

The header comment in `migrations/035_revoke_unverified_promotion_execution.sql` still says “NOT applied”; that text reflects the PR proposal state and is stale. Do not infer live state from that historical comment: the development migration ledger contains 035 at 2026-12-23 08:24:00.893 UTC, and the live permission assertions passed.

### Current Worker and Python paths

- The deployed `openfooty-neon-ingest` Worker is healthy, at 100% traffic, and bound to Hyperdrive. Its code calls only `stage_ai_ingestion_batch`; its response explicitly says `canonical_promotion=false`.
- Cloudflare architecture inspection shows no Cron Trigger, no custom route/domain, and no incoming Worker service binding. The Worker is request-driven, not a continuously running collector.
- The current `main` Python `NeonIngestionService.submit()` path is staging-only: it rejects caller-supplied `verified`, stages provisional evidence, supports same-payload replay in Python, and does not call either promotion function.
- Neither the Worker nor the intended ingestion runtime should be treated as an automatic promoter.

### Manual population batches observed after migration 035

The development database contains batches #379–#387, submitted as `cloudflare-worker`, comprising 90 team-statistic items. Eighty-six were promoted and four remain provisional. The 86 promoted observations cover 45 fixtures and are all expected-goals values from `web:www.fotmob.com`; they are visible in both `v_prediction_team_statistics` and `v_prediction_qualified_team_statistics`.

This batch stream aligns with the user's parallel manual Neon population session, which was proceeding in five-fixture batches. It is not evidence of a scheduled Worker or autonomous Cron process. The Worker role cannot execute the promoter after migration 035, so the promotion was performed through a privileged owner/superuser SQL path. The canonical change-log actor `ai-auto-promoter` is hard-coded by the promoter function; it does not identify the SQL session or the originating conversation.

The records use source family `ai_research`, have no explicit FotMob lineage row, and the repository source register describes FotMob as research-only/an aggregator. Their evidence records contain short submitted excerpts and structured claims; the SHA-256 is a hash of that submitted text, not a retained raw capture of the remote page. The `fotmob-optax-page-crosscheck` reviewer label is metadata, not an independent source or cryptographic attestation. The values may have been checked manually in the parallel population session, but the database alone cannot prove page-to-claim correspondence or independent corroboration. Do not delete or reclassify these rows without a separate review; preserve this limitation when using them.

### Migration recovery and next changes

- Migration 033's exact SQL was recovered from the preserved `simple-flow-cleanup` branch and is being restored to `main` in PR #1434. It has not been rerun against development.
- Migration 034's original SQL remains unrecovered. Its observed audit table contains 996 rows from 2026-12-22 17:26:56.942 UTC: 988 `accepted → provisional` changes because evidence was provisional, and eight `accepted → superseded` changes for a partial-score snapshot. Preserve the audit rows; do not invent original migration SQL from the description.
- PR #1435 proposes migration 036 for idempotent Worker staging retries. Its exact migration and SQL test passed in a savepoint rehearsal on development; the savepoint was rolled back and verification confirmed no migration 036 row, function change or test source persisted. PR #1435 is not merged and migration 036 is not applied.
- PR #1432's bounded GOAL API probe tests pass. Its live probe job was skipped for the pull-request event; GOAL API has not been activated as a canonical or prediction source.
- PRs #1432–#1435 are awaiting independent reviewer action. Passing CI is not equivalent to reviewer approval or merge.

No canonical records, evidence classifications, roles, grants, migration ledger rows, Worker configuration, or production resources were changed during this read-only reconciliation.


## 2026-12-23 follow-on engineering: verified team-statistic pipeline

The following work is now implemented as stacked, review-pending code candidates:

- PR #1437 adds full submitted-evidence capture, immutable claim/capture records, a separate trusted HTTP source-fetch attestation, source authority scopes, transitive `derived_from` lineage resolution, and evidence-linked candidate groups. It requires the fetcher to retrieve the registered HTTPS source itself and match the quoted numeric claim in the fetched response. Fetch failures use database-backed exponential backoff (initially 15 minutes, capped at 24 hours).
- PR #1438 disables the legacy per-evidence team-statistic promoter, adds an advisory-lock-backed active natural-key guard (including approved team aliases), and adds an owner-only candidate-group promoter. Existing duplicate rows are preserved; populated, conflicting, unverified or ambiguous slots fail closed.
- PR #1439 adds a Cron-only source-fetch verifier Worker. It fetches source URLs itself, rejects redirects/cross-host URLs/unsupported types/oversized responses, attests the response, registers evidence groups and calls the verified promoter. The ingestion Worker now requires a quoted numeric claim for team-statistic batches.

Validation: migrations 036–038 and both transactional SQL test blocks were executed together on the development branch inside a savepoint. The tests passed, including a real promotion into an unused fixture/team/metric slot, idempotent retry, conflict handling, shared-lineage rejection, source-host/base-path validation, fetch retry backoff, legacy-promoter blocking and direct duplicate-insert rejection. The savepoint was rolled back; the migration ledger and all verifier tables/indexes remained absent afterward.

Current state: these PRs are not merged; no migration has been applied; the scheduled verifier Worker is not deployed; no verifier Hyperdrive binding or dedicated verifier DB role has been provisioned; no source authority scopes have been pre-approved. The existing ingestion Worker remains request-driven and staging-only. Automatic population and verified promotion remain the required destination, but are not yet live.


## 21. Superseding migration-history and 034 reconciliation update — 2026-12-23

This section supersedes earlier statements in this document about migration 033 being absent from `main`, and updates the read-only catalog and audit findings. Earlier sections remain historical snapshots.

### Migration 033 source recovery is complete

The exact file `migrations/033_simple_flow_cleanup.sql` is present on current `main` and was independently found on the preserved `recovery/restore-applied-migrations-031-033` branch. Both copies have Git blob SHA `e4ef61deaad724d8fb1b3856dbc68b9234a26a6d`.

The SQL drops:
- `openfooty.source_model_eligibility`;
- `public.diagnostic_reports`;
- `public.collection_runs`;
- `public.backup_archives`.

Read-only inspection of the live development branch confirms all four objects are absent. This is consistent with migration 033's effect. No replay is required or authorized.

### 021–030 and 034 source status

The two preserved `recovery/phase1-migrations-021-030*` branches do not contain ten original executable migration files. They contain only the early baseline files and selected 031/032 files; the consolidated 021–030 final-state reconstruction remains a reconstruction, not the original sequence.

No authoritative 034 SQL was found in the inspected GitHub migration paths, commit-path history, PR list, or recovery branches. The live ledger description is not sufficient to recreate its original SQL. Migration 034 remains unrecovered.

### Live schema comparison: development vs 030 recovery baseline

Read-only object-definition comparison returned:

| Object type | Development | 030 recovery |
|---|---:|---:|
| Constraints | 232 | 204 |
| Triggers | 8 | 0 |
| Views | 19 | 16 |
| Routines | 21 | 9 |

The diff contains 33 constraints added in development, seven removed, and one changed. Development has eight triggers absent from the 030 baseline. Three views are added and two existing prediction-facing views differ. Twelve routines are added and `promote_ingestion_batch(uuid)` differs.

The differences include later changes from 031–039 and cannot be attributed to 034 alone. Migrations 031, 032 and 035–039 are present on `main`; their source files were inspected. Migration 031 replaces the qualified-statistics view to remove provider eligibility gating. Migration 032 patches the legacy promoter to allow approved team identity merges. Migrations 035–039 add promotion permission containment, idempotent staging, evidence capture/fetch verification, natural-key-safe team-statistic promotion and verifier scope read access. Migration 040 remains unapplied on development.

### Audit data effects: distinguish 034 from later corrections

The live `team_statistic_status_audit` table currently contains 1,022 rows, not 996. The 996 rows recorded at `2026-12-22 17:26:56.942Z` under actor `openfooty-evidence-integrity-repair` are:

- 988 `accepted → provisional`, with evidence classification `provisional`, reason: supporting evidence was not verified;
- eight `accepted → superseded`, with evidence classification `provisional`, reason: partial 0–1 snapshot superseded by completed 1–1 result and separately evidenced statistics.

The additional 26 audit rows were recorded later by `fotmob-optax-source-model-correction`: 22 accepted and four provisional xG observations were superseded in favour of the verified FotMob/Opta xG pair. These later rows must not be attributed to migration 034.

Current team-statistic status/evidence-classification counts:

| Canonical status | Evidence classification | Rows |
|---|---|---:|
| accepted | verified | 75,351 |
| accepted | conflicted | 2 |
| provisional | provisional | 1,500 |
| provisional | verified | 40 |
| rejected | verified | 1 |
| superseded | provisional | 18 |
| superseded | unknown | 6 |
| superseded | verified | 3,877 |

These are current-state counts, not a complete reconstruction of the 034 transaction.

### Current prediction-view protections observed

The live `v_prediction_team_statistics` definition filters to canonical rows with `status='accepted'` and evidence `classification='verified'`. The live `v_prediction_qualified_team_statistics` additionally groups by fixture/canonical-team/metric and only emits a slot when the minimum and maximum candidate values agree, selecting one ranked representative. This is the current definition; the exact historical SQL that first introduced the protections in 034 remains unknown because later migrations also changed the views.

### Safety state rechecked

The live development ledger has 033–039 applied and 040 absent. The Worker and verifier role checks still show:
- Worker cannot execute either generic or team-statistic promotion;
- verifier cannot execute generic promotion and can execute only the dedicated team-statistic promoter;
- 69 provisional team-statistic observations, zero candidate groups and six approved source scopes;
- migration 040's observation-scoped attestation table is absent.

No migration, canonical data, role, grant, branch, Worker or production change was made during this reconciliation. Do not apply 040 or widen promotion permissions until the 021–030 reconstruction and 034 baseline effects have an independently reviewed reconciliation record.
