# Evidence-gated fixture selection catalogue v2

**Status:** implemented; offline CI verified; live credential smoke test pending  
**Contract:** `openfooty-fixture-selection-catalogue-v2`

## Purpose

The v1 catalogue remains a date-based search aid. V2 adds the canonical identity and reviewed lifecycle/readiness evidence required for the app's OpenFooty fixture picker. It does not alter or replace v1.

## Producer and workflow

- Producer: `src/openfooty/prediction_fixture_catalogue_v2.py`
- Schema: `contracts/fixture-selection-catalogue.v2.schema.json`
- Schedule evidence registry schema: `contracts/fixture-schedule-evidence.v2.schema.json`
- Workflow: `.github/workflows/prediction-fixture-catalogue.yml`
- Artifact member: `fixture_selection_catalogue_v2.json`

The workflow selects the latest successful main-branch canonical CSV artifact under the 36-hour snapshot-age policy. Source fixture and reviewed schedule-evidence freshness are evaluated separately under the approved 24-hour ADP-01 limit. It does not trigger collection or call a football provider. V1 and v2 catalogue responses are published together.

## Selection semantics

V2 uses the same bounded, current-season, source-calendar date search as v1. For every candidate it projects:
- canonical fixture and team UUIDs only from approved, evidence-reviewed identity registry records;
- source IDs and source-record hashes separately from canonical UUIDs;
- lifecycle only from exact reviewed schedule evidence;
- UTC kickoff only from an explicit local date, local clock and IANA timezone;
- source provenance and retrieval timestamp;
- freshness for both the source fixture observation and the reviewed schedule-evidence observation under the explicit 24-hour ADP-01 limit.

A row has `selection_ready=true` only when the canonical fixture identity is reviewed, both scoped team identities resolve, schedule evidence is confirmed scheduled, kickoff is exact, provenance is valid and the snapshot is fresh. All other rows remain visible with `selection_ready=false` and explicit blockers. The app must expose only ready rows as selectable fixtures.

## Current evidence state

The repository has a reviewed team identity registry snapshot, but the workflow paths for a reviewed fixture identity registry and reviewed schedule evidence v2 registry are currently absent. The producer uses empty in-memory registries solely to report missing evidence. The v2 schedule registry requires its own publisher, HTTPS URL, retrieval timestamp, payload SHA-256, retained artifact reference, evidence references and reviewer metadata. It does not create, approve or persist registry records.

Consequently, the workflow is expected to return candidate rows with `NO_SELECTION_READY_FIXTURES` until reviewed fixture identity and schedule evidence v2 are supplied. Both the source-fixture observation and the reviewed schedule observation must independently satisfy the fixed 24-hour ADP-01 limit. This is an intentional fail-closed result.

## Response status

- `CATALOGUE_AVAILABLE`: at least one selection-ready fixture exists.
- `NO_SELECTION_READY_FIXTURES`: source candidates exist, but none passes all evidence gates.
- `NO_FIXTURES_FOUND`: no source candidates match the request.
- `ERROR`: the retained snapshot is missing or invalid.

The counts distinguish source matches from ready fixtures. A source candidate is never automatically selectable.

## Guardrails

No canonical writes, provider requests, collection runs, identity approvals, schedule approvals, prediction execution, model calls, prediction ledger writes, model-weight changes or TVD changes. The v2 schedule-evidence registry requires its own source publisher, HTTPS URL, retrieval timestamp, payload SHA-256 and retained artifact reference; a fresh fixture row cannot make stale schedule evidence fresh.
