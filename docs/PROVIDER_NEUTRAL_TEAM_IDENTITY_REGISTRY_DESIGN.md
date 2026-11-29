# Provider-neutral team identity registry — design decision

**Status:** design approved for implementation planning; no schema or production changes in this document  
**Issue:** [#960](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/960)  
**Reviewed against:** `main` at `28a8cb323078633b92e7065c9cfaa36178b72eba` (29 November 2026)

## 1. Decision

Adopt a **dual-identity migration**:

- Keep the existing `teams.csv.team_id` values as immutable legacy/source-facing identifiers.
- Introduce a separate, project-owned `canonical_team_id` registry and explicit source-to-canonical crosswalk.
- Do not reinterpret existing `team_id` values as canonical IDs, and do not rewrite any `fixtures.csv` reference.
- Keep competition/season membership separate from team identity.
- Keep aliases as evidence-backed review decisions, not as a name-normalization lookup table.
- Do not promote a crosswalk solely because names normalize to the same string or because two providers appear to agree.

This is safer than freezing the current OpenFootball IDs as canonical IDs: those IDs are deterministic hashes of the country and exact source name, and therefore change when the source spelling/name changes. It is also safer than rewriting them: fixtures and downstream datasets currently refer to those values.

Canonical IDs will be opaque UUIDs minted once and persisted in the registry. They must never be recomputed from a display name, country, competition, season, or provider ID during normal operation. The initial seed process may use a recorded one-time mapping from each retained legacy ID to a UUID, but the committed registry—not the seed algorithm—is the authority thereafter.

## 2. Existing implementation and consumers inspected

### Current OpenFootball ID generation

`src/openfooty/adapters/openfootball.py` defines `_stable_id(prefix, *parts)`, which joins stripped, case-folded parts, computes SHA-256, truncates to 20 hex characters, and prefixes the result. Team IDs are generated as:

`openfootball:team:<digest(country, exact source team name)>`

The adapter writes that value to `teams.csv.team_id`, and uses the same value in `fixtures.csv.home_team_id` and `fixtures.csv.away_team_id`. It does not receive an independent, stable OpenFootball team ID from the source payload. A source-name variation can therefore produce a new legacy ID.

### Current data contract and persistence

- `src/openfooty/schemas.py`: schema version 6. `teams` has `team_id`; `fixtures` has `home_team_id` and `away_team_id`; `standings`, `team_performance`, and `match_statistics` also carry `team_id`.
- The existing `team_aliases` schema has `team_id`, `source_team_id`, `alias`, `competition_id`, and `season_id`, plus common provenance. It does not currently express an unambiguous source namespace, reviewer decision, decision timestamp, or official evidence record. It must not be treated as a sufficient cross-provider registry without a versioned redesign.
- `src/openfooty/csv_store.py` validates exact CSV headers against `SCHEMAS`, writes datasets atomically, and deduplicates by record hash. A schema change is therefore a real contract migration, not an additive undocumented column.
- `src/openfooty/promotion.py` currently treats `teams.team_id` as the natural key and refuses conflicting replacement rows. Do not change that key during the first migration.
- `src/openfooty/prediction_canonical_snapshot.py` validates unique `teams.csv.team_id` values and requires every fixture home/away ID to exist in that teams set. Existing fixture referential integrity depends on the legacy IDs.

### Other identity handling

- `src/openfooty/adapters/openligadb.py` retains provider-native team IDs/names in provider observation rows. These are observations, not canonical mappings.
- `src/openfooty/identity_resolution.py` builds an evidence-backed register for a separate SportsAPI Pro verification sample. Its current team canonical ID helper derives IDs from entity type, country scope, and normalized canonical name. That mechanism is not suitable as the durable team registry key because the name is mutable and the sample-specific evidence is not the OpenFootball registry.
- The current season-scoped alias register and API Ninjas candidate queue are review/evidence material only. Neither supplies approved canonical IDs for the 54 Batch A candidates.

The inspected direct engine contracts and the app repository boundary establish the initial compatibility inventory. Before implementation, complete a repository-wide consumer search and classify every use of `team_id`, `home_team_id`, and `away_team_id` as source-native, engine-legacy, app-canonical, or proposed engine-canonical. The implementation must include a consumer inventory in its migration tests.

### Prediction-app repository boundary (read-only inspection)

The app has its own existing identity namespace and must not be assumed to share the engine's future canonical IDs:

- `football_repository.py` stores `football_teams.team_id` as the provider-derived team key. The current ingestion path creates `sportmonks:<provider id>` values and writes a `provider_entity_links` row whose `canonical_entity_id` is that same existing team key. Fixture and statistics rows join through these IDs.
- `canonical_repository.py` is a read-only compatibility resolver over the existing app tables. It requires an explicit provider link plus matching approval-audit record and an existing legacy entity. It returns the provider-native ID separately from the canonical entity ID; it does not mint or migrate team IDs.
- `free_fixture_canonical_promotion.py` currently refuses promotion unless the linked league, season, home team, and away team all target existing `sportmonks:` entities. This is an explicit production compatibility boundary.
- `openfooty_contract.py` requires `home_team_id` / `away_team_id` and requires each team profile's `team_id` to match the corresponding fixture ID exactly. The current contract does not carry an explicit ID-namespace field.
- `provider_neutral_repository.py` represents source identity separately from its current legacy IDs, but it does not replace the Sportmonks-backed canonical tables.

**Consequence:** the engine's future opaque UUIDs must be a distinct namespace and must not be written directly into the app's existing `football_teams`, `football_fixtures`, or statistics foreign keys. App adoption requires a separately versioned contract and database migration, or a reviewed explicit bridge from engine canonical IDs to the app's current canonical entities. The current OpenFooty bridge is not evidence of that compatibility. Keep app reads/writes and the Sportmonks gate unchanged until a dedicated parity/migration plan is accepted.



### Existing app Layer 11 canonical-identity proposal and authority decision

The app repository also contains `docs/LAYER11_CANONICAL_IDENTITY_SCHEMA_CONTRACT_PROPOSAL_2026-11-15.md`. It is explicitly marked **proposed additive schema; no migration or database writes**. Its logical model already covers opaque canonical team IDs, separate competition-season participation, provider source links, alias governance, append-only identity events, and additive compatibility/rollback. Those concepts should be reused rather than independently reinvented.

There is one architectural ownership conflict: that proposal calls the canonical layer application-owned. The current project boundary is engine-owned. Therefore:

- Treat the app Layer 11 document as a useful logical contract reference, not as authority to create a second canonical registry in the app.
- The engine owns canonical entity IDs, identity status, source links, alias evidence, identity events, and team/competition/season participation. It is the only place where an identity decision is approved.
- The app's current `football_teams` and `provider_entity_links` tables remain legacy compatibility data until an explicit migration. The app may cache/read engine-approved identities but must not mint or alter them.
- Do not assume that an app `canonical_entity_id` equals an engine `canonical_team_id`. These names currently refer to different identity domains: the app's active IDs are Sportmonks-derived, while the proposed engine IDs are opaque project-owned UUIDs.
- If existing app canonical IDs are retained during migration, create a separately reviewed, auditable app-legacy-to-engine-canonical bridge. Never infer equivalence from matching strings or the word `canonical`.
- The app's `provider_entity_crosswalk.py` can generate manual-review candidates; its normalized-name matches remain suggestions only. Final approval and audit state must be held by the engine, with the app consuming the approved result read-only.
- The current v1 OpenFooty response contracts do not identify the ID namespace. A future contract version must declare the identity namespace/version and validate that fixture-side IDs and team-profile IDs belong to that same namespace before the app consumes them.

This resolves the ownership direction: **engine canonical registry -> read-only app compatibility adapter**, not app canonical registry -> engine and not two independently writable registries.

## 3. Target logical model

Use four separate concepts. The exact CSV/JSON schema and column ordering will be versioned in the implementation PR.

### A. Canonical team entity

Suggested dataset: `canonical_teams`

Required fields:

- `canonical_team_id` — opaque, immutable UUID stored as a string.
- `canonical_name` — reviewed project display name; not an identity key.
- `country_alpha2` / association scope where supported.
- `gender`, `age_group`, and `team_scope` (for example senior, reserve, youth, or other explicitly evidenced squad scope).
- Optional `canonical_club_id` to relate squads to a parent club without collapsing senior/reserve/youth/women's teams into one team identity.
- `identity_status` — distinguish at least source-seeded/unreviewed from evidence-reviewed.
- creation/review timestamps and identity evidence references.

A canonical team record is an internal identity anchor. Creating one does not itself authorize a provider link, establish official naming, establish competition membership, or make its data prediction-ready.

### B. Source identity crosswalk

Suggested dataset: `team_source_links`

A link must identify the source namespace and source-native team identifier. Use a compound source key that can include competition and season scope where the provider's IDs are not globally unique:

- `source_id`
- `source_team_id`
- `competition_id` and `season_id` when needed to disambiguate provider ID reuse
- `canonical_team_id`
- exact observed provider name
- decision status, evidence references, reviewer, and decision timestamp

Enforce uniqueness for the applicable source-native key. Reject one source key linked to multiple canonical teams and reject conflicting canonical targets. Do not use names as the crosswalk key.

### C. Alias evidence and review decision

Aliases are evidence attached to a source identity/canonical identity relationship, not free-standing fuzzy-match hints. Retain:

- exact alias/observed name (including original Unicode and punctuation);
- source ID and native team ID;
- competition/season context;
- relationship type and written basis;
- official evidence URL/reference and retrieval/evidence date;
- reviewer, decision status, and decision timestamp;
- upstream lineage/independence assessment separately from identity outcome.

An alias is not accepted merely because normalized strings match. Senior/reserve, men's/women's, youth, B-team, and similarly named clubs must remain distinct unless evidence explicitly establishes the relationship.

### D. Competition-season membership

Suggested dataset: `team_competition_memberships`

Store `canonical_team_id`, `competition_id`, `season_id`, membership status, and evidence/provenance independently of the team entity. Membership is time-bounded and can change each season; it must not be encoded into the canonical team ID.

## 4. Legacy compatibility and migration

1. **Freeze the current contract.** Keep schema v6 `teams.csv` and `fixtures.csv` readable and unchanged during the first migration. Existing `team_id` values remain legacy IDs.
2. **Inventory references.** Identify every read/write/join of `team_id`, `home_team_id`, and `away_team_id` across engine code, tests, scheduled workflows, artifacts, and the prediction app. Record which contracts are source-facing versus canonical-facing.
3. **Seed without rewriting.** For each of the 156 retained OpenFootball team rows in the audited 29 November snapshot, create a one-time persisted `legacy_team_id -> canonical_team_id` mapping only where the source row and provenance are present. Preserve the exact legacy ID, source name, country value, source URL, retrieval time, parser version, and source record provenance. Seed status must remain `source_seeded_unreviewed` unless a separate review supports a stronger status.
4. **Crosswalk the source.** Add an explicit `openfootball_football_json` source link from each eligible legacy ID to its canonical ID. This is a source link, not evidence that another provider's similarly named team is identical.
5. **Project canonical fixture identities separately.** A future canonical fixture view may resolve legacy home/away IDs through accepted source links. The original `fixtures.csv` must remain intact; unresolved or ambiguous sides produce no canonical fixture identity.
6. **Migrate readers in stages.** New readers may consume the canonical registry when present and must retain the legacy fallback only where explicitly allowed. Do not silently mix the two ID namespaces. The app bridge remains read-only and must not switch until parity and readiness gates pass.
7. **Version schemas explicitly.** Add new datasets and validators under a new schema version. Do not silently repurpose the current `team_aliases` columns. Provide deterministic migration reports, row counts, duplicate checks, and referential-integrity checks.
8. **Rollback.** The migration must be additive and reversible: retain old files/artifacts and be able to rebuild the v6-compatible snapshot from unchanged legacy data. No destructive ID rewrite or backfill overwrite.

## 5. Initial 156-team seed constraints

The 29 November natural OpenFootball snapshot contains 156 team rows across eight competitions. The seed must be built from the retained snapshot and its manifest/provenance, not by making fresh provider calls.

- The current OpenFootball name-derived ID is retained as the legacy source key.
- A canonical UUID is assigned once and persisted; it is not derived from the current or future display name.
- The OpenFootball row is the source evidence for the initial source identity. Unless separate official evidence is attached, the canonical record remains `source_seeded_unreviewed`.
- A missing gender, age group, association, or squad scope remains unknown; do not infer it from name or competition.
- No alias to another provider is created as part of seeding.
- Teams outside the eight-competition OpenFootball coverage are not added from the API Ninjas queue. They require their own retained source record and the required identity evidence.
- Parma/Parma Calcio 1913 remains held; no suffix normalization is a decision.
- The 34 API Ninjas candidate target pairs are not backfilled as links. All 54 Batch A rows remain unlinked pending explicit review.

## 6. Validation and test plan

The implementation must include offline tests for:

1. Stable persisted canonical IDs across display-name changes and source parser upgrades.
2. Legacy v6 team and fixture IDs remain byte-for-byte unchanged after additive migration.
3. Every fixture home/away legacy reference remains present in the legacy teams set.
4. Every accepted source link references an existing canonical team and an exact source namespace/native ID.
5. Provider ID reuse across competitions/seasons is safely scoped; unscoped ambiguity fails closed.
6. A source-native key cannot map to two canonical IDs; two source keys may map to one canonical ID only after explicit evidence-backed review.
7. Exact alias preservation for diacritics, punctuation, suffix changes, language variants, and Unicode.
8. Alias collision, competing target, gender/age-group/team-scope conflict, club-vs-squad conflict, and unknown ID all remain unresolved.
9. Membership is separate from identity and cannot silently transfer between seasons.
10. Original provider observations, raw payload hashes, and provenance are not modified by identity decisions.
11. Duplicate canonical IDs, duplicate source keys, missing provenance, invalid evidence URLs/timestamps, and broken foreign keys fail validation.
12. The v6 snapshot validator remains backward compatible; new canonical validators fail closed on missing or ambiguous mappings.

## 7. Explicit non-goals and guardrails

This design phase does not:

- issue provider/API requests;
- approve any API Ninjas Batch A identity;
- auto-link providers by normalized name or provider overlap;
- change the current OpenFootball team IDs or fixture references;
- rewrite canonical datasets or historical artifacts;
- change fixture collection, source qualification, model weights, prediction logic, prediction ledger, or app cutover;
- treat public accessibility or an identity decision as a grant of redistribution/commercial rights.

## 8. Implementation sequence

1. Complete repository + app consumer inventory and freeze v6 contract tests.
2. Add versioned canonical registry schemas and validators only.
3. Build an offline seed tool from the retained 29 November snapshot; produce a report, not a production write.
4. Review the 156 seed records and evidence status; keep unreviewed records visibly unreviewed.
5. Add source links only for reviewed exact source identities.
6. Add alias and membership workflows with explicit review records.
7. Validate a dual-format snapshot and run full CI.
8. Only after parity and explicit approval, plan downstream canonical fixture projections and app integration.
