# Engine-to-app adapter policy decision register

**Status:** open decisions; adapter release remains blocked.  
**Scope:** offline governance and implementation readiness only. This register does not approve any source, identity, schedule, fixture, or production action.

This register makes the unresolved policy choices in the engine and app adapter specifications actionable. A blank or unresolved entry is a hard blocker. No implementation default may be substituted for an owner decision.

## Decision register

| ID | Decision required | Required decision record | Current status | What remains blocked |
|---|---|---|---|---|
| ADP-01 | Maximum source schedule-evidence age | **24 hours**; age is measured from the evidence retrieval timestamp to adapter evaluation time; age <= 24 hours is fresh, age > 24 hours is stale; missing or future timestamps are invalid; no source-specific exceptions approved | **APPROVED — 2026-11-30** | Applies to freshness evaluation; other schedule-evidence eligibility rules remain under ADP-02 |
| ADP-02 | Current schedule evidence eligibility | Allowed evidence authorities, required fields, minimum independent confirmations (if any), and conflict handling; apply the ADP-01 24-hour maximum age | **OPEN — partially resolved: 24-hour age limit approved; remaining eligibility rules not approved** | Current schedule/lifecycle confirmation |
| ADP-03 | Kickoff authority | Precedence for official competition/club evidence; treatment of broadcaster-only times; timezone conflict and ambiguous-local-time handling | **OPEN — no policy approved** | Verified UTC kickoff |
| ADP-04 | Canonical identity promotion | Exact approval workflow; authorized reviewer; immutable decision record; registry versioning; reversal/correction process | **OPEN — no process approved** | Canonical fixture/team UUID assignment |
| ADP-05 | Competition and season scope | Approved canonical competition/season identifiers and exact team membership evidence required for each source candidate | **OPEN — no complete scope approved** | Canonical scope mapping |
| ADP-06 | Unmatched-candidate reporting | Whether unresolved candidates remain only in engine quarantine or use a separately versioned app diagnostic extension | **OPEN — no reporting contract approved** | Cross-repository unmatched-candidate transport |

## Approved decision record: ADP-01

- **Decision:** source schedule evidence maximum age is 24 hours.
- **Evaluation:** compute age using the evidence retrieval timestamp and adapter evaluation time; age <= 24 hours is fresh; age > 24 hours is stale.
- **Invalid evidence:** missing or future retrieval timestamps fail closed.
- **Exceptions:** none approved; do not implement source-specific overrides.
- **Approver:** project owner, explicitly approved in the conversation.
- **Approval timestamp:** 2026-11-30T00:50:09Z (UTC; recorded when the decision was entered into this register).
- **Effective date:** 2026-11-30.
- **Affected contract:** `openfooty-fixture-selection-catalogue-v2`, `freshness.limit_hours`.
- **Scope limitation:** this resolves the maximum age only. It does not approve schedule-source authority, evidence sufficiency, conflict handling, kickoff precedence, or canonical identity.

## Decision record requirements

For every decision, record:

- decision ID;
- exact approved value or rule (not a narrative implication);
- approver;
- UTC approval timestamp;
- effective date/version;
- evidence or rationale reference;
- affected contract/schema version;
- any exceptions and their explicit scope.

A decision is not approved merely because it appears in a discussion, a code comment, a test fixture, a source record, or a validated human-review worksheet. A later change must create a new versioned decision record; do not silently overwrite historical policy.

## Release gate

The adapter must remain **not implemented / not released** until ADP-01 through ADP-06 are resolved and the acceptance tests in both repository specifications pass. Even after policy approval, no candidate becomes selectable unless exact approved canonical identity, current schedule evidence, valid kickoff, provenance and freshness checks all pass.

Until then:

- no adapter may manufacture `request_id`, registry versions, provenance or schedule evidence; apply the approved 24-hour schedule-evidence age limit and fail closed on missing/future timestamps;
- no source-native ID or name may be treated as canonical identity;
- historical corroboration and broadcaster-only times remain audit evidence, not current schedule confirmation;
- unresolved candidates remain quarantined or explicitly reported as blocked;
- no provider calls, natural collection, canonical writes, schedule approvals, predictions, ledger writes or model changes are authorized by this register.

## Related specifications

- Engine obligations: `docs/verification/ENGINE_APP_ADAPTER_POLICY.md`
- App mapping and acceptance gates: `docs/OPENFOOTY_ENGINE_APP_ADAPTER_POLICY.md` in `football-prediction-app`

This document is a decision register, not legal advice or a determination of external rights. It records technical project policy only.
