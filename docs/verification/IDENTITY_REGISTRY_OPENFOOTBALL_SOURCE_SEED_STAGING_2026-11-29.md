# OpenFootball identity registry source-seed staging — 29 November 2026

## Purpose

Stage the 156-team retained OpenFootball snapshot in the additive identity registry v1 without treating source repetition as independent identity corroboration.

## Identity allocation

The canonical IDs are opaque UUIDv4 values allocated once and persisted in `canonical_team_uuid_seed_map.v1.json`. They are not derived from team names, country strings, legacy IDs, provider IDs, or record hashes. The seed map is bound to the exact retained artifact ID, artifact ZIP SHA-256, run ID, source legacy ID, and source-row record hash. Rebuilds must reuse the existing allocations; a changed source set or row hash fails closed.

## Candidate-only records

- 156 canonical team records, all `source_seeded_unreviewed`.
- 156 OpenFootball source links, all `candidate`, scoped by competition and season.
- 156 competition-season memberships, all `candidate`, supported only by fixture participation.
- 156 creation events.
- Zero alias decisions; `alias_evidence` is empty.

The exact source team name is retained as the provisional display name. Country alpha-2 code and association scope remain null. Gender, age group, and team scope remain `unknown` because the source fields are blank. No club-level parent IDs are inferred.

## What this does not establish

A source row linked to a canonical UUID is a source-seed association, not independent proof of a real-world club identity. Fixture participation is not official roster evidence. No API Ninjas or other provider IDs are linked. No alias is accepted. No competition membership is confirmed.

## Reproduction and safety

The workflow `Stage OpenFootball identity registry seed` downloads the retained artifact, checks its exact ZIP digest, rebuilds the source candidate report, initializes the UUID map only when absent, validates the schema and relational invariants, runs focused tests, and opens a PR containing the generated snapshot and allocation map.

The workflow writes only version-controlled candidate files on a review branch. It makes no provider requests and no production database, canonical dataset, app, prediction, or model changes. The workflow refuses to overwrite an existing UUID allocation map.
