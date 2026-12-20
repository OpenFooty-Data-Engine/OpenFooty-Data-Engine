# ChatGPT Direct Data Audit

**Date:** 2026-12-19
**Scope:** `OpenFooty-Data-Engine`
**Purpose:** Establish what the repository actually stores, how data reaches the
prediction application, and what must be built before ChatGPT can read and write
canonical football data directly.

## 1. Executive finding

The repository does **not** contain a canonical relational football database.
The official canonical store is the versioned CSV dataset set under
`data/processed/`, read through `openfooty.csv_store.CsvStore` and governed by
`docs/architecture/ADR-001-postgresql-operational-store.md`.

The PostgreSQL database configured by `OPENFOOTY_DATABASE_URL` is an operational
metadata store only. Its migration (`migrations/001_operational_metadata.sql`)
creates `collection_runs`, `diagnostic_reports` and `backup_archives`. It does
not store fixtures, results, teams, players or statistics.

The prediction application consumes canonical CSV snapshots through
`src/openfooty/prediction_data_adapter.py` and the readiness modules. There is no
live database connection from this repository to the prediction application.

Consequences:

- A direct ChatGPT interface must write to the existing canonical CSV store
  unless a separate, explicitly approved relational canonical-store migration is
  completed.
- Creating a second canonical database would duplicate the existing store and
  is not permitted by the new plan.
- The plan's phrase "official database" therefore maps, in this repository, to
  the existing canonical CSV store plus its provenance and evidence rules.
- The interface must be authenticated, must not expose `OPENFOOTY_DATABASE_URL`,
  and must not offer unrestricted SQL.

## 2. Existing database infrastructure

| Item | Finding |
|---|---|
| Authoritative canonical store | Versioned CSV files in `data/processed/` |
| CSV access layer | `src/openfooty/csv_store.py` |
| Atomic multi-file write | `CsvStore.write_many_atomic()` with recoverable transaction directory |
| Single-file write | `CsvStore.write()` |
| Natural-key merge | `CsvStore.upsert()` |
| Append with deduplication | `CsvStore.append()` |
| Schema registry | `src/openfooty/schemas.py`, currently `SCHEMA_VERSION = "11"` |
| Operational database | PostgreSQL via `src/openfooty/metadata_db.py` |
| Operational migration | `migrations/001_operational_metadata.sql` |
| Operational tables | `collection_runs`, `diagnostic_reports`, `backup_archives` |
| Database credentials | `OPENFOOTY_DATABASE_URL`, repository Actions secret only |
| Prediction database | Separate application; its CockroachDB is not shared with this repository |
| Schema migration history | Not implemented as a database table; one SQL migration file exists |

The operational database is not a candidate canonical store without a new ADR,
a new schema, a migration, a rollback plan and prediction-application changes.
The new plan explicitly forbids a parallel canonical database, so this audit
treats the CSV store as the official storage target.

## 3. Existing canonical datasets and observed coverage

Observed from `data/processed/` on 2026-12-19:

| Dataset | Rows | Notes |
|---|---:|---|
| `competitions.csv` | 2 | LaLiga and LaLiga Hypermotion |
| `seasons.csv` | 3 | |
| `teams.csv` | 42 | |
| `fixtures.csv` | 1,222 | 760 LaLiga, 462 LaLiga Hypermotion |
| `results.csv` | 580 | 580 distinct fixtures |
| `match_statistics.csv` | 1,560 | 156 fixtures, 5 statistics each |
| `standings.csv` | 62 | |
| `team_performance.csv` | 62 | Derived |
| `source_observations.csv` | 4,352 | |
| `fixture_field_provenance.csv` | 302 | |
| `completion_candidates.csv` | 333 | Append-only overlay |
| `players.csv` | 0 | File absent |
| `availability.csv` | 0 | File absent |

Observed coverage gaps:

- 506 fixtures have no `kickoff_time_local`.
- 1,222 fixtures have no `venue_id` or `venue`.
- 642 fixtures have no canonical result.
- 1,066 fixtures have no canonical match statistics.
- No player identities are stored.
- No availability or team-sheet rows are stored.
- No tactical profiles, formations, head-to-head, rest-days or manager-history
  datasets exist in the canonical schema.

## 4. Data perimeters required by the new plan

| Perimeter | Current status | Existing dataset |
|---|---|---|
| Competitions | Present | `competitions` |
| Seasons | Present | `seasons` |
| Teams | Present | `teams`, `team_aliases` |
| Fixtures and kickoff | Present, incomplete | `fixtures` |
| Results and half-time | Present, incomplete | `results` |
| Match statistics | Present, partial | `match_statistics` |
| Team statistics | Derived | `team_performance` |
| Standings | Present | `standings` |
| Player identities | Schema only | `players` |
| Squad composition | Partial via players | `players` |
| Player statistics | Missing | None |
| Tactical information | Missing | None |
| Formations | Missing | None |
| Transfers | Missing | None |
| Injuries and suspensions | Partial via availability | `availability` |
| Player availability | Schema only | `availability` |
| Stadiums and venues | Partial fixture columns and `team_home_venues` | `fixtures`, `team_home_venues` |
| Historical matches | Present through fixtures/results | `fixtures`, `results` |
| Head-to-head | Not stored | Derived |
| Rest days | Not stored | Derived |

The direct interface must therefore support the existing datasets first and
reject unsupported perimeters explicitly. Adding new perimeters requires a
schema addition, validation rules and prediction-consumer review.

## 5. Existing write capabilities

| Capability | Location | Reusable |
|---|---|---|
| Atomic canonical write | `CsvStore.write_many_atomic` | Yes |
| Natural-key merge | `CsvStore.upsert` | Yes |
| Provenance columns | `COMMON_PROVENANCE` in `schemas.py` | Yes |
| Evidence envelope validation | `completion_evidence.py` | Partially; limited to four datasets and an allowlist |
| Candidate promotion gate | `completion_promotion.py`, `completion_promotion_controller.py` | Partially; field policies are narrow |
| Promotion authorization | `promotion.py` | Yes for provider-staged batches |
| Prediction readiness | `prediction_readiness.py` | Yes, read-only |
| Prediction data adapter | `prediction_data_adapter.py` | Yes, read-only |

The existing evidence and promotion stack is intentionally conservative but is
built around completion candidates and provider-staged batches. It does not
expose a direct ChatGPT read/write contract, a generic evidence registry or a
batch verification endpoint.

## 6. Existing prediction dependencies

The prediction path reads:

- `fixtures`: identity, competition, season, teams, kickoff date/time/timezone,
  status, provenance.
- `teams`: exact team-name resolution.
- `results`: historical scores and result status.
- `match_statistics`: historical team statistics.
- `team_performance` and `standings`: readiness and strength inputs.
- `availability`: currently reported as unknown by the stored-data adapter.

`prediction_readiness.py` requires:

- complete fixture identity and schedule fields;
- `source_id`, `source_url`, `retrieved_at_utc`, `parser_version`, `record_hash`;
- an IANA timezone and a resolvable UTC kickoff;
- future kickoff, non-terminal status and fresh retrieval;
- at least ten prior completed matches per team.

The prediction adapter never writes and never collects. It fails closed on
missing provenance, ambiguous fixtures and missing timezone information.

## 7. Missing infrastructure

The repository has no:

1. Authenticated ChatGPT-facing read/write API.
2. Direct JSON submission contract with per-record results.
3. Generic evidence registry for arbitrary canonical datasets.
4. Batch idempotency and replay verification.
5. As-of read filter that excludes observations retrieved after a prediction
   cutoff.
6. Audit log for direct canonical writes.
7. Prediction-compatibility test that starts from a ChatGPT submission.
8. Deployment and connection guide for a remote ChatGPT client.

## 8. Compatibility problems and risks

| Risk | Detail | Mitigation |
|---|---|---|
| CSV store is not a database | The plan assumes a database; the repository's canonical store is CSV | Use the existing CSV store as official storage and document the mapping |
| No deployed service | ChatGPT cannot call `localhost` | Provide a standard-library HTTP service and a deployment guide; the operator hosts it on existing infrastructure |
| Write safety | A direct writer could overwrite verified values | Require `expected_current` for updates and reject conflicts |
| Evidence bypass | A caller could submit values without evidence | Require evidence for every record; only `VERIFIED` records reach canonical data |
| Historical leakage | A later retrieval could enter an earlier prediction | Store retrieval timestamps and expose `as_of_utc` filtering |
| Duplicate writes | Retries could duplicate rows | Batch payload hashes and natural-key idempotency |
| Secret exposure | A remote caller must not receive database credentials | Bearer token only; no database URL in API responses or logs |
| Prediction model drift | New data could change feature semantics | Do not change model mathematics; add compatibility tests only |
| Unsupported perimeters | Tactical, formations, transfers and player statistics are absent | Reject them explicitly and add schemas separately |

## 9. Existing code that is not aligned with the new plan

The repository contains many provider adapters, collection modules and
provider-specific reconciliation modules. They are not part of the
ChatGPT-direct path, but they are also not AI agents and they hold historical
provenance and test coverage.

No `ai_football_data_provider/` package, specialist-agent hierarchy or
autonomous research department exists in the repository. The earlier ANDE
blueprint was documented but not implemented as a multi-agent system.

Deletion decision:

- Do **not** delete provider adapters or historical observation datasets in this
  change. They are existing optional sources, and deleting them would remove
  historical provenance and break existing tests.
- Do **not** add a second canonical store.
- Do **not** add any new AI agent hierarchy.
- Mark the provider path as non-primary in the new architecture documentation.
- Remove code only when a later, separately reviewed change proves it is unused
  and its historical data has been preserved.

## 10. Reuse decision

The direct ChatGPT interface will reuse:

- `CsvStore` for atomic canonical writes and transaction recovery.
- `SCHEMAS` for column validation and schema versions.
- `COMMON_PROVENANCE` for source and retrieval metadata.
- `prediction_data_adapter.py` and `prediction_readiness.py` as read-only
  compatibility checks.
- Existing evidence hashing and timestamp validation patterns.

It will add:

- `data_evidence` as an append-only evidence registry.
- `chatgpt_data_batches` for idempotent submission records.
- `chatgpt_data_audit` for per-record write outcomes.
- An authenticated HTTP/JSON interface and CLI.
- As-of reads and batch verification.

## 11. Audit conclusion

The new plan can be implemented without a database migration by treating the
existing canonical CSV store as the official storage layer. A relational
canonical store would be a separate architectural decision and is out of scope
for this change.

The next phase must build the authenticated direct interface, evidence registry,
batch audit and prediction-compatibility tests. It must not invent football
data, must not expose credentials and must not change prediction mathematics.
