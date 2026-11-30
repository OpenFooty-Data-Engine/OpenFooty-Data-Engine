# Engine-to-app fixture adapter policy

**Status:** producer-side design specification only. No adapter is implemented or authorized by this document.

## Producer boundary

The engine emits `openfooty-fixture-candidate-review-packet-v1` for offline human review. The app consumes `openfooty-fixture-selection-catalogue-v2`. These contracts are intentionally distinct.

The engine packet preserves source-native fixture/team identifiers, hashes, official cross-check references and pending review status. It does not establish canonical UUIDs or current schedule lifecycle. The review-decision validator checks a completed worksheet but does not apply decisions to canonical registries or approve production use.

The app-side mapping and all unresolved policy decisions are documented in the companion specification:
`docs/OPENFOOTY_ENGINE_APP_ADAPTER_POLICY.md` in `football-prediction-app`.

## Engine obligations for any future adapter

- Preserve the exact `source_id`, source-native fixture ID, source-record hash, retained artifact ID/SHA-256 and source evidence references.
- Preserve source team IDs and team record hashes as source evidence only. Never emit them as canonical team UUIDs.
- Preserve official cross-check outcomes as historical audit evidence. Do not reinterpret them as current schedule confirmation.
- Keep human-review worksheet decisions non-applying. A validated `approve_for_next_stage` proposal is not an applied canonical identity or schedule approval.
- Supply exact, versioned canonical registry and schedule-evidence records only after the separately controlled approval process has applied them.
- Pass the app's request ID, requested calendar window and scope through unchanged. The app request is the correlation authority.
- Supply actual source retrieval/provenance metadata. Do not fabricate missing timestamps, source URLs, parser versions, commit SHAs or artifact identifiers.
- Apply the approved source schedule-evidence freshness limit of **24 hours** (ADP-01): compute age from the actual evidence retrieval timestamp to adapter evaluation time; age <= 24 hours is fresh and age > 24 hours is stale. Missing or future timestamps fail closed. No source-specific exceptions are approved. The collector must not override this policy.
- Preserve unresolved or out-of-scope candidates in the engine-side review/quarantine evidence. Do not coerce them into required app v2 fields.
- Expose read-only data to the adapter. No provider calls, collection, canonical writes, schedule approvals, predictions or ledger/model changes.

## Required gates before producer integration

1. Apply the approved 24-hour source schedule-evidence age limit (ADP-01); no source-specific exceptions are approved. Other freshness rules, if later proposed, require a separately versioned decision.
2. App owner approves eligible current schedule evidence, age limits, conflict resolution and kickoff authority.
3. Canonical competition/season and team/fixture registries expose explicit versions and approved records.
4. The controlled process for applying human-reviewed identity and schedule decisions is implemented and audited.
5. A request-scoped adapter can populate every required v2 field without guessing, while preserving unresolved candidates as blocked/quarantined.
6. Cross-repository contract tests prove both valid blocked rows and invalid/unsafe mappings are handled correctly.

The app v2 schema requires a positive numeric `freshness.limit_hours`; the approved value for source schedule evidence is `24`. The engine must use this value for that evidence class, must not infer exceptions, and must not claim freshness when timestamps are missing or in the future. Similarly, the engine must not generate an app request ID or treat a historical audit timestamp as current schedule evidence.

## Explicit non-effects

This specification is documentation only. It does not change packet v1, create packet v2, implement an adapter, make API/provider requests, collect natural data, assign canonical IDs, apply human decisions, approve schedules, write production data, create predictions, write the ledger, impute missing data or change model weights.


## Approved ADP-02 — schedule evidence requirements

ADP-02 is approved as recorded in the decision register. The engine must enforce the source activity-status gates, per-scope source-role classification, required evidence fields, tiered confirmation, 24-hour freshness and fail-closed conflict behavior in that record. In particular, public visibility alone does not authorize collection, retention or app fixture-selection use. Evidence used to establish app schedule state requires an explicit source-specific `DOWNSTREAM_USE_APPROVED` status scoped to current schedule confirmation / fixture-catalogue use. The adapter remains read-only and may not create or infer source permissions, classifications, identities or approvals.

This decision does not approve any individual source or authorize implementation before ADP-03 through ADP-06 and the controlled registry/evidence prerequisites are resolved.


## Approved ADP-03 — kickoff authority

ADP-03 is approved by the project owner as recorded in the decision register. Any future adapter must treat the organiser controlling the relevant competition schedule as the primary authority for official fixture date, kickoff and lifecycle. Official club publications may corroborate their own fixtures but may not override conflicting organiser evidence. Where the organiser publishes no kickoff time, both participating clubs must independently publish the same exact date and kickoff (UTC/offset, or local clock plus IANA timezone) before the adapter may label the time **club-corroborated provisional**. A single club time is insufficient. Broadcaster schedules, aggregators, search snippets and general data providers are corroborating/audit evidence only and never establish a selectable kickoff by themselves.

Accept an exact UTC instant or explicit numeric offset. Local clock conversion requires a source-published IANA timezone; never infer it from venue, competition, country, browser locale or server settings. Ambiguous/nonexistent local times fail closed unless an explicit offset/instant resolves them. Material disagreement blocks readiness. Only an explicitly linked organiser correction can supersede an earlier organiser observation; retain both observations and re-evaluate freshness. All relied-upon evidence must independently pass ADP-01 (24 hours) and ADP-02. This approval authorizes no individual source, source activity, identity, competition/season mapping or fixture.


## Approved ADP-04 — canonical identity promotion

The engine must apply the two-person, append-only identity review process in the decision register. Exact source namespace/native IDs, immutable hashes and retained evidence are required; no name/fuzzy fallback, alias-only promotion or automated identity inference is permitted. Team identity approval precedes fixture identity approval. Registry changes must carry immutable decision IDs, distinct proposer/approver identities, UTC timestamps, rationale, evidence references and before/after registry versions. Reversals are new versioned decisions. No source or fixture is approved by this policy.

## Approved ADP-05 — competition and season scope

The engine must use a versioned exact-ID crosswalk from source namespace, source-native competition ID and source-native season ID/stable reviewed season key to canonical competition/season UUIDs. Exact season team membership must be evidenced and approved. Both fixture participants must map to approved teams in that exact season; missing, duplicate, ambiguous, conflicting or out-of-scope records remain quarantined. No name matching, inferred season parsing, date proximity or membership imputation.

## Approved ADP-06 — unmatched-candidate reporting

The engine-side quarantine remains authoritative. For cross-repository diagnostics, emit the separate request-correlated openfooty-unmatched-candidate-report-v1 sidecar, echoing app request ID/window/scope and preserving artifact/hash provenance. Include source-native IDs, opaque review key, blocker codes and reconciled counts only; canonical UUIDs must remain absent for unresolved entities. The app may display diagnostics/review links but must never place sidecar candidates in v2 picker fixtures or use them for predictions, ledger or training. Missing/incomplete sidecars are reporting failures, not evidence that there are zero unmatched candidates.
