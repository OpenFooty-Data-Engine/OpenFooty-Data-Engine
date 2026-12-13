# Identity registry v1 — schema and validation boundary

**Date:** 29 November 2026  
**Tracking issue:** #960  
**Implementation scope:** contract + offline validators only

## What was added

- `contracts/identity-registry.v1.schema.json`: JSON Schema 2020-12 contract for one registry snapshot.
- `src/openfooty/identity_registry.py`: standard-library-only relational and review-state validator.
- `tests/test_identity_registry.py`: offline contract and invariant tests.

The contract is versioned independently as `openfooty-team-identity-registry-v1`. It does **not** change `SCHEMA_VERSION = "6"`, `SCHEMAS`, the existing CSV files, `CsvStore`, or any provider adapter.

## Registry collections

| Collection | Purpose | Important boundary |
|---|---|---|
| `canonical_teams` | Immutable UUID identity anchor and reviewed display/scope metadata | A source-seeded record remains `source_seeded_unreviewed`; its UUID is persisted, not calculated from its name. |
| `source_links` | Scoped provider-native team key to canonical UUID relationship | Source key is `source_id + source_team_id + optional competition + optional season`; duplicate scoped keys fail. |
| `alias_evidence` | Exact observed alias with relationship, decision and upstream-lineage status | Candidate alias may have no canonical target. Accepted alias requires a target and reviewer evidence. |
| `team_competition_memberships` | Team/competition/season participation | Membership is independent of identity and unique by canonical team + competition + season in the current snapshot. |
| `identity_events` | Append-only decision/audit events | Every event must reference an existing record in the declared collection. |

## Validation rules implemented

- Canonical IDs, link IDs, alias IDs, membership IDs and event IDs must be lowercase canonical UUID strings.
- Timestamps must be ISO-8601 UTC strings ending in `Z`.
- A source-seeded unreviewed team cannot carry reviewer or review timestamp fields.
- Evidence-reviewed, disputed or retired teams require a reviewer and review timestamp.
- Candidate links, aliases and memberships cannot carry decision reviewer/timestamp fields.
- Approved/rejected/superseded links require reviewer, decision time and evidence.
- Accepted/rejected/disputed aliases require reviewer, decision time and evidence; an accepted alias must point to an existing canonical team.
- Confirmed/rejected/disputed/withdrawn memberships require reviewer, decision time and evidence.
- Every source link, non-null alias target and membership must reference an existing canonical team.
- Duplicate scoped provider keys and duplicate team/competition/season membership keys fail.
- Identity events must reference an existing team, source link, alias or membership in the declared namespace.
- Validator reports `writes_performed: 0`; it never persists or mutates the supplied snapshot.

The JSON Schema checks exact record shapes, enumerations, required properties and additional-property rejection. The Python validator adds cross-record and state-transition prerequisites that JSON Schema alone cannot express.

## Explicit limitations / non-goals

- No database or CSV persistence adapter is included.
- No canonical UUIDs are minted by this module.
- No 156-team OpenFootball seed has been generated.
- No OpenFootball legacy ID is rewritten or inserted into a canonical source link.
- No API Ninjas or other provider identity is approved or linked.
- No app-side schema, OpenFooty v1 contract, production route or app database is changed.
- No automatic name matching, alias promotion, club/squad collapse, or competition membership inference is performed.
- The current membership snapshot models one current membership decision per team/competition/season; historical decision history belongs in `identity_events`.

## Next gate

Run full engine CI. If it passes, merge this contract/validator-only PR. Then build an offline seed *report* from the retained OpenFootball artifact, not a production write. Review the 156 source-seeded records and their provenance before any durable registry population or cross-provider link decisions.
