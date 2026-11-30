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


## ADP-02 proposal — evidence record and evaluation requirements (NOT APPROVED)

The companion decision register contains the complete owner-choice matrix. The proposed minimum schedule-evidence observation preserves source ID, source-native event ID, exact URL/reference, actual UTC retrieval time, immutable payload hash and retained artifact reference, parser/software version, explicit competition/season and participant IDs, source-reported date/time/timezone or exact UTC kickoff, source lifecycle/status, and explicit correction/supersession references where available.

The proposal distinguishes **observation eligibility** from **readiness authority**: publicly accessible sources may be retained as technical observations, but only a source category explicitly classified under an approved, versioned policy may independently establish schedule state. It proposes tiered confirmation (one qualifying primary source unless unavailable, incomplete, ambiguous or contradicted; otherwise independent corroboration) and fail-closed material-conflict handling.

This is not approved policy. Do not implement source classifications, confirmation counts, conflict precedence or schedule promotion from this proposal. ADP-01's approved 24-hour maximum age remains in force.
