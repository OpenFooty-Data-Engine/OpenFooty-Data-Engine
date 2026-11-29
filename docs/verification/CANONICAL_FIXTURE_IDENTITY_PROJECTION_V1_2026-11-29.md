# Canonical fixture identity projection v1 — A3.1

**Status:** additive, read-only implementation  
**Date:** 29 November 2026

## Purpose

Provide a separate project-owned fixture identity namespace without changing schema-v6 CSV identifiers. The projection is a join over three explicit inputs: retained v6 fixture rows, the team identity registry v1, and a separately reviewed fixture identity registry v1.

## Identity requirements

A fixture receives a `canonical_fixture_id` only when all of the following match exactly:

1. Its source fixture key (`source_id + fixture_id`) has one fixture identity registry record.
2. The source record hash, competition, season and ordered home/away canonical team IDs match the retained fixture row.
3. Each fixture side resolves through exactly one source-link row scoped to the same source, competition and season.
4. Each side's source link is `approved` and its canonical team is `evidence_reviewed`.
5. The fixture identity registry record is `evidence_reviewed` and carries reviewer, timestamp and evidence references.

Candidate links and source-seeded unreviewed team anchors never resolve. Display names are not used for identity. A mismatch, missing link, duplicate source fixture, disputed or retired record never emits a canonical fixture ID.

## Namespaces and compatibility

- Existing v6 `fixture_id`, `home_team_id` and `away_team_id` remain source-facing identifiers and are preserved in the projection as such.
- `canonical_fixture_id` is a separately persisted UUID supplied by the reviewed fixture identity registry; this code does not derive or mint it.
- Canonical team IDs are accepted only from the team identity registry v1.
- Competition and season IDs remain separate scope fields; neither is treated as a team or fixture identity.

## Inputs and execution

The module `openfooty.canonical_fixture_identity` validates both identity registries and builds a deterministic projection from retained fixture rows. Run it offline with `python -m openfooty.canonical_fixture_identity`, supplying the team registry snapshot, fixture identity registry snapshot, timestamp and output path.

No provider calls, collection, natural scheduled run, database writes, CSV writes, identity approvals, or model operations are performed. The output summary explicitly reports zero writes and zero provider requests.

## Current retained-state implication

The 29 November 2026 OpenFootball seed registry is deliberately source-seeded and unreviewed; its source links and competition memberships are candidates. Therefore this implementation must not project those 156 team anchors into canonical fixture sides. Until team identity reviews and a separate fixture identity registry exist, the projection correctly returns unresolved/unassigned rows with null canonical IDs. This is an expected fail-closed result, not an implementation failure.

## Next step

A3.2 must add separate lifecycle, schedule confirmation, kickoff evidence, provenance and freshness states. A3.3 can then expose the resulting projection through a new cross-repository contract. Neither step changes v1 contracts or schema v6.
