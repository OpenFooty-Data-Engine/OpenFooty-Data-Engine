# Engine-to-app adapter policy decision register

**Status:** open decisions; adapter release remains blocked.  
**Scope:** offline governance and implementation readiness only. This register does not approve any source, identity, schedule, fixture, or production action.

This register makes the unresolved policy choices in the engine and app adapter specifications actionable. A blank or unresolved entry is a hard blocker. No implementation default may be substituted for an owner decision.

## Decision register

| ID | Decision required | Required decision record | Current status | What remains blocked |
|---|---|---|---|---|
| ADP-01 | Maximum source schedule-evidence age | **24 hours**; age is measured from the evidence retrieval timestamp to adapter evaluation time; age <= 24 hours is fresh, age > 24 hours is stale; missing or future timestamps are invalid; no source-specific exceptions approved | **APPROVED — 2026-11-30** | Applies to freshness evaluation; other schedule-evidence eligibility rules remain under ADP-02 |
| ADP-02 | Current schedule evidence eligibility | Allowed evidence authorities, required fields, minimum independent confirmations (if any), and conflict handling; apply the ADP-01 24-hour maximum age | **PROPOSAL READY — awaiting owner decision; 24-hour age limit approved, eligibility rules not approved** | Current schedule/lifecycle confirmation |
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

## ADP-02 proposal — current schedule evidence eligibility (NOT APPROVED)

This is a technical proposal for owner review, not an active policy. It does not authorize any source, adapter, schedule approval or fixture selection.

### Common minimum evidence record

Each schedule-evidence observation proposed for evaluation should preserve, without inference:

- source identifier and source-native fixture/event identifier;
- exact source URL or stable source reference;
- actual retrieval timestamp in UTC (used by ADP-01);
- immutable retained-payload or artifact SHA-256 and artifact/run reference;
- parser name/version and collection software commit, when available;
- explicit source competition and season identifiers, or an explicit unresolved-scope state;
- explicit source home/away participant identifiers;
- source-reported fixture date and kickoff clock, plus IANA timezone, or an exact UTC kickoff instant;
- source-reported lifecycle/status and the exact status text/code;
- observation timestamp, if distinct from retrieval timestamp;
- supersedes/correction reference where the source exposes one.

Missing fields remain missing and create blockers where required. Names, browser locale, venue geography, page-modified time and file timestamps are not substitutes for source-native IDs, event time, timezone or retrieval time.

### Source eligibility choices requiring owner selection

1. **Broad public-source rule:** any publicly accessible source may contribute schedule evidence if it supplies the required fields and provenance. Source category affects confirmation only.
2. **Primary-authority-only rule:** only official competition or participating-club schedule publications qualify as schedule evidence. Other public sources are corroboration only.
3. **Tiered rule (recommended):** any publicly accessible source may be retained as an observation; a source may independently establish schedule state only when its category is explicitly classified as a primary schedule publisher. Other sources corroborate but cannot independently establish readiness. Classification is technical, source-specific and versioned; do not infer it from popularity, search rank or provider marketing.

### Confirmation choices requiring owner selection

- **One qualifying primary source:** one current, complete observation from an explicitly classified primary schedule publisher is sufficient, provided no unresolved material conflict exists.
- **Two independent sources:** require two distinct, independently operated source publishers to agree on event identity, participants, date/time and lifecycle before readiness.
- **Tiered confirmation (recommended):** one qualifying primary source is sufficient unless unavailable, ambiguous, incomplete or contradicted; then require independent corroboration. A secondary source cannot silently override a primary source.

Independence is based on publisher/operator and underlying feed provenance, not merely different domains or API wrappers. Redistributors of the same upstream feed count as one evidence origin.

### Conflict handling proposal

- Preserve every observation and its hash; never overwrite contradictory evidence.
- Disagreement about fixture identity, participants, competition/season, date, kickoff instant/timezone, or lifecycle is a material conflict.
- Material conflict blocks `selection_ready`; do not majority-vote, average kickoff times, select the newest record automatically, or resolve by team-name similarity.
- A source-declared correction may supersede an earlier observation only when the correction relationship is explicit and both records remain retained. The corrected observation must still meet ADP-01.
- Postponement, cancellation, abandonment or rescheduling requires a current source observation explicitly reporting that state. Absence from a listing is not proof of cancellation.
- Incomplete or contradictory evidence remains blocked/quarantined with machine-readable reason codes.

### Recommended default for owner approval

Approve the **tiered source rule + tiered confirmation rule + conflict-blocking behavior** above. This permits broad public-source technical observation while preventing unclassified or derivative feeds from independently making fixtures selectable. Apply the same 24-hour ADP-01 limit to every schedule observation used for readiness.

**Owner decision required:** approve the recommendation as written, choose alternatives, or amend it. Until explicit approval is recorded with approver and UTC timestamp, ADP-02 remains open and no implementation may treat this proposal as policy.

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
