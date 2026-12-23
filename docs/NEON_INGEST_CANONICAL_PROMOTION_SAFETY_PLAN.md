# Neon ingestion canonical-promotion safety plan

**Status:** proposal only — no database migration, canonical write, permission change, or Worker deployment is authorized by this document.
**Scope:** OpenFooty-Data-Engine Neon ingestion Worker and its database-owned evidence verification/promotion path.
**Target for eventual rollout:** development branch only. Production is out of scope.

## 1. Executive decision

Do not replace the existing ingestion pipeline and do not call `promote_ingestion_batch` directly from the Worker.

Preserve the existing flow:
1. Researcher/collector supplies a candidate and captured evidence.
2. `stage_ai_ingestion_batch(uuid,jsonb)` records it provisionally.
3. A new database-owned verifier evaluates evidence, identity, payload and conflicts.
4. Only eligible items can be promoted through the existing verified-promotion boundary, after its all-items semantics and duplicate behaviour have been made safe.
5. Prediction-facing views continue to exclude provisional, rejected and conflicted values.

A green HTTP response is not proof of canonical population. Completion requires querying the canonical table and the exact prediction-facing view after a real, evidence-backed test.

## 2. Verified current state

### Worker
The current Worker source at `workers/neon-ingest/src/index.js`:
- accepts 1–10 items and a UUID batch ID;
- validates item envelope, perimeter, source UUID, HTTPS URL, captured content and method version;
- calls only `openfooty.stage_ai_ingestion_batch($1::uuid,$2::jsonb)`;
- returns `202`, `evidence_classification: provisional`, and `canonical_promotion: false`;
- has no promotion path.

The README says Hyperdrive must target the development Neon branch and the restricted `openfooty_cloudflare_worker` role.

### Database promotion boundary
The database has:
- `stage_ai_ingestion_batch(uuid,jsonb)`, which stores evidence/observations provisionally;
- `promote_ingestion_batch(uuid)`, the lower-level canonical writer;
- `promote_verified_ingestion_batch(uuid)`, which checks every batch item has an observation and verified evidence before calling the lower-level promoter.

The verified wrapper is necessary but not sufficient: it trusts the evidence classification and does not itself establish independent corroboration, correct source authority, or candidate agreement.

### Known risks requiring explicit treatment
1. A source-family or URL difference is not proof of editorial independence. Syndicated/copying sources must not count as independent corroboration.
2. Existing team-statistic canonical identity includes `evidence_id`, so separate corroborating evidence can produce separate canonical rows for the same fixture/team/metric. Do not assume this is harmless or blindly remove rows.
3. Existing accepted/provisional/superseded records and prediction views must be preserved. Do not bulk promote, delete, deduplicate, or reclassify historical records as part of this repair.
4. The database has a migration-history reconciliation requirement: live schema/migration state must be compared against every migration committed in GitHub before a new migration is authored. Do not infer missing migration contents from version numbers or filenames.
5. A role grant on `openfooty_ingest` must not be confused with the Cloudflare Worker login role. Map actual role inheritance and function execution rights before changing grants.

## 3. Hard safety invariants

- No unverified or provisional evidence can enter prediction-eligible canonical data.
- No candidate value is invented, extrapolated or silently averaged.
- A fixture/team/player/competition/season/metric identity must resolve unambiguously.
- Conflicting claims are retained as conflicts and withheld from promotion.
- Corroboration requires independently governed source identity/lineage, not merely two URLs or two source IDs.
- One natural-key candidate is promoted at most once, regardless of retry or concurrent submission.
- A repeated batch ID with the same payload returns its original outcome; the same ID with a different payload is rejected.
- Promotion, observation state changes and audit writes are atomic.
- Worker has no direct canonical-table write privilege.
- Worker responses distinguish staged, verified, promoted, unchanged, provisional, conflicted and rejected; never claim promotion from staging success.
- Deployment and all initial tests remain development-only; no cron or production credential.

## 4. Required investigation before implementation

### A. Migration and schema reconciliation
- Enumerate the complete GitHub migration directory and the live `openfooty.schema_migrations` table.
- Recover the exact SQL for every live migration and verify checksums/semantic effects.
- Diff live table definitions, constraints, indexes, triggers, views, functions, owners, SECURITY DEFINER settings, search_path, grants and role memberships against the repository.
- Explain every out-of-band change.
- Reconstruct any missing migration files in source control only after their exact contents are recovered and reviewed.
- Do not apply a new migration until repository and database histories reconcile.

### B. Evidence/source model
Inspect actual `sources` columns and data before proposing metadata. Define explicit, reviewable source lineage/independence and authority for each relevant data domain. Distinguish official primary records, independent reporting, syndicated feeds, aggregators, mirrors and AI-generated research. A single-source exception is permitted only for an explicitly registered authority whose scope covers that exact competition and data type; no generic "official" bypass.

### C. Promotion semantics
Read the complete live definitions of all three ingestion/promotion functions and all called helper functions. Map every perimeter branch, every canonical table write, every conflict path and every item/batch status transition. Document all natural keys and uniqueness constraints. Do not assume the current verified wrapper supports partial-batch promotion.

### D. Existing data impact
Snapshot counts and key distributions for canonical records, evidence, observations, conflicts, audit log and prediction-facing views. Identify existing duplicate natural keys and classify them as same-value corroboration, legitimate version history, or conflicting values. This is a separate audit; do not repair those rows in this change.

## 5. Target database design

Implement a narrowly scoped verifier function owned by a non-login database owner, with a fixed trusted `search_path` and EXECUTE granted only to the Worker role. It should:

1. Lock the target batch and relevant natural-key candidate set.
2. Validate batch completeness and idempotency fingerprint.
3. Validate registered source status, lineage, domain authority, evidence URL, capture metadata and content hash.
4. Resolve fixture/team/player/competition/season/metric identities and enforce domain-specific invariants.
5. Group claims by perimeter + canonical natural key + normalized candidate payload.
6. Require sufficient independent evidence or a tightly scoped authority exception.
7. Withhold any group with conflicting candidates or unresolved identity.
8. Choose exactly one representative candidate for canonical promotion while preserving all corroborating evidence records.
9. Mark non-representative corroborating observations in a state that the existing promoter demonstrably skips; if no safe state exists, revise the promotion contract rather than guessing.
10. Return item-level outcomes and stable reason codes.
11. Call the verified-promotion boundary only after the batch's promotion semantics have been made safe for partial outcomes.
12. Write a durable audit record in the same transaction.

Do not use model confidence, a client-supplied verified flag, source URL count, or source display name as verification.

### Idempotency and uniqueness
- Store a deterministic payload fingerprint for each batch ID.
- Enforce a unique constraint for batch ID.
- Reject a reused ID with a different fingerprint.
- Use database constraints and conflict-safe writes as the final concurrency authority.
- Define canonical natural keys per perimeter.
- For team statistics, explicitly decide how corroborating evidence links to one canonical value without creating one canonical row per evidence ID. Preserve provenance through a junction/lineage model or the existing evidence relationships; do not discard evidence.
- Test two concurrent identical submissions and two conflicting concurrent submissions.

### Atomicity
Prefer one database transaction that stages, verifies and promotes the eligible subset. If the existing staging and promoter functions cannot safely support this transaction shape, create a new orchestration function that owns the transaction and reuses well-defined internal helpers. Do not make sequential Worker calls that can leave a partially processed batch when the HTTP request fails.

## 6. Worker changes

Only after database contract tests pass:
- invoke one narrowly granted orchestration function;
- preserve bearer authentication, HTTPS/source validation, request-size limits and safe diagnostic logging;
- add request/batch idempotency handling;
- map database item-level statuses to truthful HTTP responses;
- do not log evidence bodies, tokens, SQL parameters or raw provider errors;
- health endpoint reports the actual deployed capability, not an optimistic mode;
- keep manual deployment to development and no scheduled trigger.

## 7. Test matrix — all required

| Scenario | Expected invariant |
|---|---|
| Two independent sources, same claim | One canonical value; both evidence records retained |
| Two mirrors/syndicated sources | Not independent; remains provisional |
| One ordinary source | Provisional |
| Registered authority exception, in exact scope | May qualify if all other checks pass |
| Sources disagree | Conflict retained; no promotion |
| Unknown/inactive source | Rejected or withheld; no canonical write |
| Ambiguous fixture/team/player | Withheld; no identity guess |
| Unknown metric or wrong unit | Rejected; no canonical write |
| Stale or post-cutoff evidence | Withheld according to domain policy |
| Existing canonical value disagrees | Conflict; existing value unchanged |
| Same batch ID and same payload retry | Original result; no duplicate |
| Same batch ID, changed payload | Rejected |
| Concurrent identical submissions | One canonical promotion |
| Concurrent conflicting submissions | Conflict; no arbitrary winner |
| Crash/timeout after commit | Retry returns committed outcome |
| Failure during promotion | Entire transaction rolls back |
| Provisional evidence sent to promoter | No canonical write |
| Corroborating evidence records | One canonical candidate, no evidence-ID duplication |
| Every supported perimeter | Correct target table and correct prediction view |
| Worker role permission audit | No direct canonical INSERT/UPDATE/DELETE |

Run SQL-level tests, Worker unit tests, and end-to-end tests on an isolated Neon branch. After promotion, query both the canonical table and the exact prediction-facing view. Also verify the same record is excluded when evidence is provisional or conflicted.

## 8. Rollout and rollback

### Preconditions
- Migration history reconciled.
- Full function/grant review completed.
- Isolated branch test matrix passes.
- Independent code review approves the database and Worker diff.
- Backup/restore point and rollback procedure documented.
- A known-good development baseline is recorded.

### Rollout
1. Apply the reviewed migration to development only.
2. Verify schema version, function definitions, owners, search_path and grants.
3. Deploy the Worker manually to development.
4. Submit one known, independently evidenced item.
5. Verify canonical row, evidence lineage, audit event and prediction view.
6. Retry the identical packet and prove no extra canonical row.
7. Submit a deliberate conflicting packet and prove no prediction-eligible write.
8. Compare all baseline counts and key checksums.
9. Keep cron disabled until repeated controlled runs are successful.

### Rollback
- Stop ingestion immediately.
- Revert Worker to the previous staging-only deployment.
- Do not delete newly staged evidence or audit records.
- If a schema rollback is safe, use a reviewed forward corrective migration; do not drop data-bearing tables or rewrite existing canonical records.
- If any canonical rows were written incorrectly, quarantine them through a reviewed, evidence-preserving correction with a complete before/after audit. Never mass-delete or blindly restore over legitimate concurrent work.

## 9. Acceptance criteria

The repair is complete only when:
- migration history is reconciled and committed;
- source independence/authority is explicit and testable;
- every intended perimeter has a documented canonical mapping;
- all test matrix cases pass;
- idempotency and concurrency tests pass;
- no direct canonical write privilege exists for the Worker;
- real development submission is visible in the correct canonical table and prediction view;
- identical retry creates no extra canonical row;
- conflict test creates no prediction-eligible value;
- rollback has been rehearsed on the isolated branch;
- no production or cron activation has occurred.

## 10. Current blockers / operational note

The Neon project currently reports its branch limit has been reached. A request to create a fresh no-compute test branch was rejected with `branches limit exceeded`. No existing branch was deleted or repurposed to work around this. Before testing migrations, identify an existing disposable test branch with an exact, confirmed parent/snapshot and owner approval, or have the project owner free a branch slot. Do not delete a branch based only on its name.

The GitHub working branch for this proposal is `safety/neon-ingest-canonical-verification`. This document is planning-only; it does not modify Worker code or the database.


## Runtime-path gate added 2026-12-23

The Python CLI path is not an approved fallback to the staging Worker. Its `NeonIngestionService.submit()` writes directly to staging tables and then calls `promote_ingestion_batch(uuid)`; the intended `openfooty_ingest_runtime` login cannot execute that function under current grants, so the direct call should fail closed. Do not grant it direct promoter EXECUTE to make the CLI work.

The same runtime login, the historical `openfooty_ingestion_worker`, and the Cloudflare Worker login can execute `promote_verified_ingestion_batch(uuid)`. The wrapper's current proof is only that every item has an observation and evidence classification `verified`; it does not independently verify the evidence. The Python packet contract accepts caller-supplied `verified` classifications and the runtime can insert evidence records, so this wrapper is not a trustworthy promotion gate. Do not call it from any path until it is replaced by the DB-owned verifier described above.

The Worker itself currently calls only `stage_ai_ingestion_batch`; keep it staging-only. The live `openfooty_ingest_runtime` is a LOGIN member of `openfooty_ingest`; the historical `openfooty_ingestion_worker` is a separate LOGIN role with no membership in that group. Both had no active sessions at inspection time. No repository workflow was found configuring `OPENFOOTY_CANONICAL_DATABASE_URL`, but this does not rule out an external deployment or operator-managed secret.

**Do not repair this by granting direct promoter access, by trusting a caller-provided verified flag, or by using the owner role.** First identify runtime consumers, then replace the wrapper with a verifier that independently establishes source lineage/authority and claim agreement, is idempotent and atomic, and selects one canonical representative per business natural key. Remove wrapper EXECUTE from non-owner ingestion logins in the same reviewed migration after tests prove no legitimate consumer relies on it.
