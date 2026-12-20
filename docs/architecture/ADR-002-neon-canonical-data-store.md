# ADR-002: Neon PostgreSQL as the Canonical Football Data Store

- **Status:** Proposed — owner approval required before schema implementation
- **Date:** 2026-12-20
- **Supersedes:** ADR-001's decision to use PostgreSQL for operational metadata only, once approved
- **Scope:** New clean-slate OpenFooty data platform

## Context

The project owner has directed a clean-slate rebuild. Previously collected football data is not to be imported or treated as current coverage. The only starting assets are the existing Neon project and the OpenFooty Data Engine repository.

The current repository uses CSV as its canonical football store and Neon as operational metadata storage. The AI-facing submission interface and prediction adapter also depend on CSV. Continuing this split would preserve two competing sources of truth.

Neon Free provides 1 GiB PostgreSQL storage per project, shared across all branches. Branches are useful for isolated development and testing but do not multiply project storage. The initial live data footprint is small, so schema quality and controlled writes matter more than sharding.

## Decision proposed

Make the existing Neon `openfooty` database the single canonical store for all newly collected football data. The repository becomes the software layer that validates, ingests, queries, audits and exports that data.

Do not migrate old football records. Do not delete old CSV assets in this ADR. CSV becomes a non-authoritative interchange/export/backup format.

## Design principles

1. **One canonical source of truth.** No dual-write to CSV and PostgreSQL.
2. **Evidence before canonicalization.** Every factual assertion must link to one or more evidence records.
3. **Unknown remains unknown.** Missing, ambiguous, stale or conflicting values are not fabricated, zero-filled or silently resolved.
4. **Typed domain records.** Store dates, timestamps, booleans, numeric statistics and identifiers in appropriate PostgreSQL types.
5. **Temporal correctness.** Distinguish when a fact applies in football time from when OpenFooty learned or recorded it.
6. **Append-only auditability.** Corrections add evidence and audit history; they do not erase the prior decision trail.
7. **Idempotent ingestion.** Replaying the same batch must not duplicate or mutate canonical facts.
8. **Explicit conflict handling.** A different value for an existing natural key is a conflict unless an authorized correction references the expected prior state.
9. **Prediction isolation.** Prediction consumers receive read-only, versioned views/contracts.
10. **Free-tier discipline.** Avoid duplicated payloads and unnecessary raw-page storage. Store source URLs, hashes, excerpts and compact structured observations; retain larger raw artifacts outside PostgreSQL only when necessary and permitted.

## Proposed relational domains

The schema should be normalized around the following bounded domains. Exact columns, constraints and indexes will be defined in migration design.

| Domain | Core tables (proposed) | Purpose |
|---|---|---|
| Competition catalogue | `competitions`, `competition_seasons`, `competition_stages` | Stable competition and season identities, format and season boundaries |
| Teams and venues | `teams`, `team_aliases`, `team_season_memberships`, `venues` | Canonical club identities, source aliases, membership and venue identity |
| Players | `players`, `player_aliases`, `player_team_spells` | Player identity and time-bounded team registration |
| Fixtures | `fixtures`, `fixture_participants`, `fixture_schedule_observations` | Fixture identity, home/away participants, kickoff schedule and status history |
| Results | `fixture_results`, `result_periods` | Full-time and period scores, extra time and penalty semantics |
| Match statistics | `statistic_definitions`, `fixture_team_statistics`, `fixture_player_statistics` | Typed metrics with units, scope, definition and subject |
| Standings | `standings_snapshots`, `standing_rows`, `table_adjustments` | Dated league tables, points deductions and ranking inputs |
| Tactical intelligence | `tactical_assessments`, `tactical_dimensions`, `team_tactical_profiles` | Explicitly analytical assessments with method/version, author and evidence |
| Availability | `availability_events`, `player_availability_periods` | Injury, suspension, return and availability timelines with as-of validity |
| Evidence and provenance | `sources`, `evidence_records`, `record_evidence_links`, `source_lineage` | Source identity, publication/retrieval times, quote/excerpt, hash, classification and lineage |
| Ingestion control | `ingestion_batches`, `ingestion_batch_items`, `ingestion_conflicts` | Idempotency, per-record outcomes, review state and conflict tracking |
| Governance | `data_quality_issues`, `canonical_change_log`, `schema_migrations` | Quality gates, append-only change history and migration state |

Do not create a generic EAV table for all football data. Use relational typed columns for stable concepts, child tables for repeated metrics, and JSONB only for bounded source-native payloads or genuinely variable metadata.

## Evidence and canonicalization model

An evidence record should capture at least:

- Stable evidence ID and source ID.
- Exact source URL and source-native record ID where available.
- Source publication/observation time when known.
- Retrieval time in UTC.
- Captured excerpt or structured claim supporting the value.
- Content hash and parser/research method version.
- Classification: verified, provisional, conflicted, rejected or unknown.
- Confidence and review metadata.
- Upstream/source-family lineage so mirrors are not counted as independent corroboration.

Canonical records must link to evidence through a many-to-many relation. A single fact may have multiple independent supporting sources; one source may support multiple facts. The classification policy must be field/perimeter-aware: an official fixture schedule and a tactical opinion do not have identical evidence standards.

## Temporal model

For mutable facts, distinguish:

- **Valid time:** when the fact is true in the football domain (for example, a player is registered to a club or a fixture is scheduled for a kickoff).
- **Transaction time:** when OpenFooty received or accepted the fact.
- **Prediction cutoff:** the latest evidence time permitted for a particular prediction.

Schedule changes, availability updates, standings snapshots and tactical assessments must preserve prior versions or events. A historical prediction query must reconstruct only information available at its cutoff, not today's corrected knowledge.

All persisted instants use `TIMESTAMPTZ` in UTC. Competition-local kickoff data should preserve the IANA timezone and local date/time when source semantics require it; never infer a timezone from country alone.

## Ingestion and AI operating contract

The AI is a research and batch-preparation actor, not a privileged database administrator.

1. Read the current schema, missing-data request and allowed write contract.
2. Research facts and attach evidence for each claim.
3. Submit a bounded, typed batch with a stable batch ID and content hash.
4. Validate identifiers, natural keys, units, chronology, evidence, source lineage and cutoff rules.
5. Store raw observations/evidence first.
6. Promote only records meeting the domain-specific acceptance policy.
7. Record accepted, unchanged, provisional, rejected and conflicted outcomes per item.
8. Read back the committed rows and verify hashes and evidence links.

No arbitrary SQL, shell execution or database credentials are accepted from the AI submission path. Use parameterized application operations or narrowly scoped stored procedures. Production writer credentials must be least-privilege and unavailable to the research model. The prediction application receives a separate read-only role.

## Neon environment strategy

- `main`: production canonical data, after approval and migration.
- `rebuild/neon-canonical-foundation` in GitHub: design and implementation work; this is not a Neon production branch.
- Neon child branch `dev-schema`: isolated migration and test environment, created only when implementation is ready.
- Optional temporary Neon branches: migration rehearsals and integration tests, deleted after use when no longer needed.

Do not create a permanent Neon branch for each data perimeter. Fixtures, statistics, tactics and availability must be joinable in one canonical database and share identity, evidence and temporal semantics. Neon branches are not extra storage quotas.

## Migration and rollout

1. Approve this ADR and freeze the new domain contract.
2. Create a Neon development branch from `main`; inspect the actual baseline before applying migrations.
3. Add a migration ledger and create schemas/tables/indexes/constraints in versioned SQL migrations.
4. Implement repository services using parameterized SQL and explicit transaction boundaries.
5. Add tests against disposable PostgreSQL databases or isolated Neon branches.
6. Prove idempotent ingestion, atomic batch behavior, evidence linkage, conflict handling, temporal/as-of queries, access roles and backup/restore.
7. Add a read-only prediction view/API contract.
8. Begin new football collection from zero in small, auditable batches.
9. Retire CSV canonical writes only after the database path passes acceptance tests.
10. Keep legacy files read-only for audit until a separate retention decision is made.

No bulk import of old CSVs is included.

## Storage and performance controls

- Use UUID or stable domain keys consistently; use composite unique constraints for natural identities.
- Index common joins and time filters; avoid indiscriminate JSONB indexes.
- Avoid duplicating full raw pages in multiple rows.
- Deduplicate evidence by deterministic content/source identity hashes.
- Store numeric statistics as numeric/integer types with explicit units and metric definitions.
- Keep logs and transient diagnostics compact; do not persist large debug payloads indefinitely.
- Measure table/index size and project storage usage before expanding competition scope.
- Partition only when measured table volume/query patterns justify it; partitioning does not increase the Neon storage allowance.

## Consequences

### Positive

- One canonical database for every data perimeter.
- Relational joins across fixtures, results, statistics, tactics, availability and standings.
- Strong constraints, transactions and indexes.
- Clear separation between evidence, observations and accepted facts.
- Easier read-only integration with prediction consumers.
- No CSV/database dual-write consistency problem.

### Costs and risks

- Requires a deliberate schema and application migration.
- The old CSV-focused test suite cannot be treated as proof of the new storage implementation.
- Free storage and compute budgets require monitoring.
- Poorly designed raw evidence retention could exhaust the 1 GiB project allowance.
- Database roles and connection handling must be designed carefully.

## Not decided by this ADR

- Exact competition universe and rollout order.
- Active season/history policy.
- Final metric catalogue and tactical taxonomy.
- Prediction model weights or thresholds.
- Source/provider choices.
- Whether scheduled collection is enabled.
- Any destructive deletion of existing tables, files or branches.

These require separate owner decisions or implementation specifications.

## Acceptance gates

This ADR is not implemented until all of the following pass:

- A fresh Neon development branch can apply all migrations from zero.
- Schema constraints reject invalid foreign keys, duplicate natural keys and malformed domain values.
- An evidence-backed batch commits atomically and is idempotent on replay.
- Provisional/conflicted records cannot appear in canonical prediction views.
- Every canonical factual record can be traced to evidence and batch history.
- Historical as-of queries exclude information learned after the requested cutoff.
- The read-only prediction role cannot write or access ingestion secrets.
- Backup and restore are demonstrated.
- Storage/compute monitoring is documented.
