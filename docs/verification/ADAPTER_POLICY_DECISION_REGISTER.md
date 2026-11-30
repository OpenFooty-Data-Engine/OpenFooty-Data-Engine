# Engine-to-app adapter policy decision register

**Status:** open decisions; adapter release remains blocked.  
**Scope:** offline governance and implementation readiness only. This register does not approve any source, identity, schedule, fixture, or production action.

This register makes the unresolved policy choices in the engine and app adapter specifications actionable. A blank or unresolved entry is a hard blocker. No implementation default may be substituted for an owner decision.

## Decision register

| ID | Decision required | Required decision record | Current status | What remains blocked |
|---|---|---|---|---|
| ADP-01 | Maximum source schedule-evidence age | **24 hours**; age is measured from the evidence retrieval timestamp to adapter evaluation time; age <= 24 hours is fresh, age > 24 hours is stale; missing or future timestamps are invalid; no source-specific exceptions approved | **APPROVED — 2026-11-30** | Applies to freshness evaluation; other schedule-evidence eligibility rules remain under ADP-02 |
| ADP-02 | Current schedule evidence eligibility | Allowed evidence authorities, required fields, minimum independent confirmations (if any), and conflict handling; apply the ADP-01 24-hour maximum age | **APPROVED — 2026-11-30; scoped evidence eligibility policy** | Current schedule/lifecycle confirmation |
| ADP-03 | Kickoff authority | Competition-organiser precedence; club corroboration fallback; broadcaster-only exclusion; exact timezone and DST handling | **APPROVED — 2026-11-30; scoped kickoff authority policy** | Valid UTC kickoff only where the approved evidence rules pass |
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

## Approved decision: ADP-02 — current schedule evidence eligibility

- **Decision:** Approve the scoped, tiered schedule-evidence policy below.
- **Approver:** Project owner; approval delegated explicitly to the assistant in the conversation on 2026-11-30.
- **Approval recorded:** 2026-11-30T01:03:54.750Z (UTC).
- **Effective date:** 2026-11-30.
- **Scope:** technical evidence eligibility for a future engine-to-app fixture catalogue adapter. This does not approve any individual source, collection activity, canonical identity, kickoff precedence, or fixture.
- **Activity gate:** public visibility permits discovery and assessment, not automatic collection, retention, redistribution, training or prediction/app use. Discovery may use public information. Technical testing is limited to permitted public routes and methods; do not bypass paywalls, authentication, CAPTCHAs, anti-bot controls, rate limits or other technical restrictions. Collection/retention must be supported by the source's recorded activity-specific status. Any evidence that affects app fixture selection additionally requires an explicit `DOWNSTREAM_USE_APPROVED` status scoped to current schedule confirmation / fixture-catalogue use. `TECHNICAL_TEST_ONLY` cannot feed production evidence; `QUARANTINE_ONLY` may remain raw evidence but cannot establish canonical schedule state or selection readiness; `COLLECTION_APPROVED` alone does not authorize downstream app use.
- **Evidence fields:** every observation used for readiness must preserve source ID and publisher/operator; source-native event ID; exact source URL/stable reference; actual UTC retrieval timestamp; immutable payload SHA-256 and retained artifact/run reference; parser/software version where available; explicit source competition/season IDs and participant IDs; source-reported date and kickoff clock with IANA timezone or exact UTC instant; exact source lifecycle/status code/text; and explicit correction/supersession reference where supplied. Missing values remain missing and block any gate that requires them. Names, browser locale, venue geography, page-modified time and file timestamps are not substitutes.
- **Evidence roles:** classify a source's role per competition, season and schedule-data category in a versioned source assessment. A primary schedule publisher is the competition organiser or participating club publishing its own current schedule directly for the relevant scope. Other publishers are corroborating sources unless separately reviewed and explicitly classified. Do not infer role from popularity, search rank, provider marketing, domain count or API wrappers.
- **Confirmation:** one complete, current, eligible primary schedule observation may establish the schedule state when no material conflict exists. If the primary observation is incomplete, ambiguous or contradicted, require independent corroboration and keep the candidate blocked until the conflict is resolved. Multiple redistributors of one upstream feed count as one evidence origin. Corroboration from secondary sources does not by itself override or silently replace primary evidence.
- **Freshness:** ADP-01 applies unchanged to every schedule observation relied on for readiness: maximum age 24 hours from actual retrieval time to adapter evaluation; age <=24 hours is fresh, >24 hours stale; missing or future timestamps are invalid; no source-specific exceptions.
- **Conflict handling:** preserve every observation and hash. Any material disagreement about event identity, participants, competition/season, date, kickoff/timezone or lifecycle blocks `selection_ready`. Do not majority-vote, average times, auto-select the newest observation or resolve by names. A correction may supersede an earlier record only when the source explicitly identifies the correction relationship; retain both observations and re-evaluate freshness. Postponement, cancellation, abandonment or rescheduling requires an explicit current status observation; absence from a listing is not proof. Unresolved cases remain quarantined/blocked with machine-readable reason codes.
- **Non-effects:** this decision is technical project policy, not legal advice or an external rights determination. It does not set an individual source's activity status, authorize collection, implement an adapter, approve canonical mappings, approve kickoff precedence, or make any fixture selectable. ADP-03 through ADP-06 remain open.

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


## Approved decision: ADP-03 — kickoff authority

- **Decision:** Approve the scoped kickoff-authority policy below.
- **Approver:** Project owner; approval delegated explicitly to the assistant in the conversation on 2026-11-30.
- **Approval recorded:** 2026-11-30T01:11:00Z (UTC).
- **Effective date:** 2026-11-30.
- **Scope:** technical authority and conversion rules for kickoff evidence consumed by a future engine-to-app adapter. This does not approve any individual source, collection activity, canonical identity, competition/season mapping, or fixture.
- **Primary authority:** the organiser that controls the relevant competition schedule is authoritative for the fixture's official scheduled date, kickoff and competition lifecycle. For international competitions use the relevant governing competition organiser; for domestic leagues/cups use the organiser responsible for that competition. The role must be explicitly classified per competition, season and schedule-data category under ADP-02; do not infer it from a source's name or prominence.
- **Club evidence:** an official participating-club publication is first-party corroboration for that club's own fixture listing, but does not override a conflicting current organiser schedule. If the organiser publishes no kickoff time, a UTC kickoff may be treated as **club-corroborated provisional** only when both participating clubs independently publish the same fixture date and exact kickoff instant (or the same local clock and IANA timezone), both observations pass ADP-02 and ADP-01, and no contrary organiser evidence exists. Mark the authority/status explicitly; do not label it organiser-confirmed. If only one club publishes a time, or the two disagree, kickoff remains unverified and blocked.
- **Broadcasters and other publishers:** broadcaster schedules, media listings, search snippets, aggregators and general data providers are not kickoff authorities under this decision. Preserve them as corroborating/audit evidence only. A broadcaster-only time never supplies a verified or provisional selectable kickoff.
- **Timezone conversion:** accept an exact source-published UTC instant or an explicit numeric UTC offset. For a local clock, require the source-published IANA timezone. Convert using a timezone-aware implementation; do not infer timezone from venue, competition, country, browser locale or server settings. Ambiguous or nonexistent local times (including daylight-saving transitions) fail closed unless the source provides an unambiguous offset/instant or an explicit resolution. Preserve the original local date, clock, timezone/offset and converted UTC value.
- **Conflicts and corrections:** any disagreement in date, clock, timezone or UTC instant between current eligible evidence and the controlling organiser blocks readiness. Do not average, majority-vote, select the newest record automatically or use broadcaster preference. An organiser correction controls only when the source explicitly identifies the corrected/superseded schedule record; retain the earlier observation and correction link. A club correction without matching organiser evidence does not override the organiser and leaves a material conflict blocked.
- **Freshness and provenance:** every relied-upon observation must independently satisfy ADP-01's 24-hour maximum age and all ADP-02 evidence/activity gates. Preserve source URL/reference, source-native event ID, retrieval timestamp, payload hash, exact reported time fields and correction relationship.
- **Non-effects:** this is technical project policy, not legal advice or an external rights determination. It does not approve any source or activity, create source classifications, resolve canonical identity, authorize collection, or make fixtures selectable. ADP-04 through ADP-06 remain open.
