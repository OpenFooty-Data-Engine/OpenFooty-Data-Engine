# Engine-to-app adapter policy decision register

**Status:** ADP-01 through ADP-08 are approved; read-only v2 integration and the as-of deduction evaluator are implemented and CI-verified. Live credential smoke testing and per-fixture evidence readiness remain pending.  
**Scope:** offline governance and implementation readiness only. This register does not approve any source, identity, schedule, fixture, or production action.

This register records the approved technical policies and the remaining operational evidence gates for the read-only engine-to-app integration. Missing per-fixture evidence remains a readiness blocker; it is not a source-permission veto.

## Decision register

| ID | Decision required | Required decision record | Current status | What remains blocked |
|---|---|---|---|---|
| ADP-01 | Maximum source schedule-evidence age | **24 hours**; age is measured from the evidence retrieval timestamp to adapter evaluation time; age <= 24 hours is fresh, age > 24 hours is stale; missing or future timestamps are invalid; no source-specific exceptions approved | **APPROVED — 2026-11-30** | Applies to freshness evaluation; other schedule-evidence eligibility rules remain under ADP-02 |
| ADP-02 | Current schedule evidence eligibility | Allowed evidence authorities, required fields, minimum independent confirmations (if any), and conflict handling; apply the ADP-01 24-hour maximum age | **APPROVED — 2026-11-30; scoped evidence eligibility policy** | Current schedule/lifecycle confirmation |
| ADP-03 | Kickoff authority | Competition-organiser precedence; club corroboration fallback; broadcaster-only exclusion; exact timezone and DST handling | **APPROVED — 2026-11-30; scoped kickoff authority policy** | Verified or explicitly provisional kickoff under approved evidence rules |
| ADP-04 | Canonical identity promotion | Exact approval workflow; authorized reviewer; immutable decision record; registry versioning; reversal/correction process | **APPROVED — 2026-11-30; amended 2026-12-02 to single authenticated project-owner identity promotion** | Canonical fixture/team UUID assignment only through approved registry workflow |
| ADP-05 | Competition and season scope | Exact source-to-canonical competition/season crosswalk and season membership evidence | **APPROVED — 2026-11-30; exact-ID scope registry** | Scope mapping for candidates lacking complete exact-ID evidence |
| ADP-06 | Unmatched-candidate reporting | Versioned, request-correlated unmatched-candidate diagnostic sidecar; quarantine remains authoritative | **APPROVED — 2026-11-30; sidecar v1** | Live artifact verification |
| ADP-07 | Public-access private-use authorization | Historical project-owner authorization for private internal use only | **APPROVED — 2026-11-29; SUPERSEDED by ADP-08** | Historical record only |
| ADP-08 | Project-wide public-access authorization | Public accessibility is blanket owner authorization for intended project uses, including public app use, redistribution and commercial use; owner makes legal/rights decisions, assistant handles technical work only | **APPROVED — 2026-11-30; project-owner instruction** | Technical access controls and record-level data-quality gates remain mandatory |

## Approved decision record: ADP-01

- **Decision:** source schedule evidence maximum age is 24 hours.
- **Evaluation:** compute age using the evidence retrieval timestamp and adapter evaluation time; age <= 24 hours is fresh; age > 24 hours is stale.
- **Invalid evidence:** missing or future retrieval timestamps fail closed.
- **Exceptions:** none approved; do not implement source-specific overrides.
- **Approver:** project owner, explicitly approved in the conversation.
- **Approval timestamp:** 2026-11-30T00:50:09Z (UTC; recorded when the decision was entered into this register).
- **Effective date:** 2026-11-30.
- **Affected contracts:** `openfooty-fixture-schedule-evidence-v2`, `openfooty-fixture-selection-catalogue-v2`, and `openfooty-prediction-data-v2`; each schedule observation carries its own retrieval timestamp, payload hash, retained artifact reference, computed age and `limit_hours`.
- **Scope limitation:** this resolves the maximum age only. It does not approve schedule-source authority, evidence sufficiency, conflict handling, kickoff precedence, or canonical identity.

## Approved decision: ADP-02 — current schedule evidence eligibility

- **Decision:** Approve the scoped, tiered schedule-evidence policy below.
- **Approver:** Project owner; approval delegated explicitly to the assistant in the conversation on 2026-11-30.
- **Approval recorded:** 2026-11-30T01:03:54.750Z (UTC).
- **Effective date:** 2026-11-30.
- **Scope:** technical evidence eligibility for the read-only engine-to-app fixture catalogue. It does not approve any individual canonical identity, schedule state, kickoff or fixture.
- **Use authorization:** all intended project uses of publicly accessible material are authorized under ADP-08, including public app use, redistribution and commercial use. Do not require source-specific activity or downstream-use flags as separate permission gates. Preserve those flags as informational provenance/context. Respect technical access controls; do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks, rate limits or other restrictions.
- **Evidence fields:** every observation used for readiness must preserve source ID and publisher/operator; source-native event ID; exact source URL/stable reference; actual UTC retrieval timestamp; immutable payload SHA-256 and retained artifact/run reference; parser/software version where available; explicit source competition/season IDs and participant IDs; source-reported date and kickoff clock with IANA timezone or exact UTC instant; exact source lifecycle/status code/text; and explicit correction/supersession reference where supplied. Missing values remain missing and block any gate that requires them. Names, browser locale, venue geography, page-modified time and file timestamps are not substitutes.
- **Evidence roles:** classify a source's role per competition, season and schedule-data category in a versioned source assessment. A primary schedule publisher is the competition organiser or participating club publishing its own current schedule directly for the relevant scope. Other publishers are corroborating sources unless separately reviewed and explicitly classified. Do not infer role from popularity, search rank, provider marketing, domain count or API wrappers.
- **Confirmation:** one complete, current, eligible primary schedule observation may establish the schedule state when no material conflict exists. If the primary observation is incomplete, ambiguous or contradicted, require independent corroboration and keep the candidate blocked until the conflict is resolved. Multiple redistributors of one upstream feed count as one evidence origin. Corroboration from secondary sources does not by itself override or silently replace primary evidence.
- **Freshness:** ADP-01 applies unchanged to every schedule observation relied on for readiness: maximum age 24 hours from actual retrieval time to adapter evaluation; age <=24 hours is fresh, >24 hours stale; missing or future timestamps are invalid; no source-specific exceptions.
- **Conflict handling:** preserve every observation and hash. Any material disagreement about event identity, participants, competition/season, date, kickoff/timezone or lifecycle blocks `selection_ready`. Do not majority-vote, average times, auto-select the newest observation or resolve by names. A correction may supersede an earlier record only when the source explicitly identifies the correction relationship; retain both observations and re-evaluate freshness. Postponement, cancellation, abandonment or rescheduling requires an explicit current status observation; absence from a listing is not proof. Unresolved cases remain quarantined/blocked with machine-readable reason codes.
- **Non-effects:** this is technical project policy, not legal advice or an external rights determination. It does not create canonical mappings, approve kickoff evidence, confirm lifecycle or make any fixture selectable. ADP-03 through ADP-06 remain the applicable evidence and workflow requirements.

## Historical decision record: ADP-07 — public-access private-use authorization (superseded)

- **Decision:** publicly accessible material is authorized for private internal use within this project, including discovery, technical evaluation, collection, retention, canonical ingestion, analytics, research, training, evaluation and prediction. Do not require source-specific collection/downstream-use status flags as separate permission gates.
- **Approver:** project owner, explicit instruction in the project conversation on 2026-11-29.
- **Approval timestamp:** not captured in the repository record; the instruction date is retained rather than inventing a time.
- **Effective date:** 2026-11-29.
- **Technical controls:** use public routes and respect authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks, rate limits and other technical access controls. Never bypass them. Source activity/permission flags and publisher statements remain preserved as provenance/context, not private-use vetoes.
- **Supersession:** ADP-08, approved 2026-11-30, extends the project-owner authorization to all intended project uses, including public app use, redistribution and commercial use. ADP-07 is retained as historical decision context only.
- **Non-effects:** this does not make records accurate, fresh, correctly identified or prediction-ready. All technical data-quality, identity, schedule, timezone, conflict and provenance checks remain mandatory.

## Approved decision record: ADP-08 — project-wide public-access authorization

- **Decision:** public accessibility is blanket project-owner authorization for intended OpenFooty project uses, including discovery, technical evaluation, collection, retention, canonical ingestion, analytics, research, training, evaluation, prediction, public-facing app use, redistribution, public release, resale, sublicensing and commercial use.
- **Approver:** project owner; explicit instruction in the project conversation on 2026-11-30.
- **Approval timestamp:** not captured in the repository record; the instruction date is retained rather than inventing a time.
- **Effective date:** 2026-11-30.
- **Operating responsibility:** the project owner makes legal/rights decisions. The assistant and development agents handle technical implementation, source accessibility, data integrity, architecture, testing and operational controls only. Do not independently make legal determinations or add source-specific legal permission vetoes.
- **Permission evidence:** preserve evidence that the source/material is publicly accessible and record publisher terms/notices as provenance/context. Do not require source-specific collection/downstream-use approval flags as separate permission gates for the authorized project uses.
- **Technical controls:** use genuinely accessible public routes. Do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks, rate limits or other technical access controls. Source switches, request budgets and technical exclusions remain enforceable.
- **Non-effects:** blanket authorization does not make a source accurate, independent, fresh, complete, correctly identified or prediction-ready. All technical provenance, identity, lifecycle, timezone, conflict, freshness, completeness, leakage and model-readiness checks remain mandatory.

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

The read-only v2 adapter is implemented and its offline CI checks pass. Production fixture selection remains fail-closed until exact approved canonical identity, competition/season scope, current schedule evidence v2, valid kickoff, source and schedule provenance, and both 24-hour freshness checks pass. Live credential smoke testing remains pending.

Until then:

- the adapter may not manufacture `request_id`, registry versions, provenance or schedule evidence; apply the approved 24-hour age limit to each evidence observation and fail closed on missing/future timestamps;
- no source-native ID or name may be treated as canonical identity;
- historical corroboration and broadcaster-only times remain audit evidence, not current schedule confirmation;
- unresolved candidates remain quarantined or explicitly reported as blocked;
- no provider calls, natural collection, canonical writes, schedule approvals, predictions, ledger writes or model changes are authorized by this register.

## Related specifications

- Engine obligations: `docs/verification/ENGINE_APP_ADAPTER_POLICY.md`
- App mapping and acceptance gates: `docs/OPENFOOTY_ENGINE_APP_ADAPTER_POLICY.md` in `football-prediction-app`

This document is a decision register, not legal advice or a determination of external rights. It records technical project policy only.


## Approved decision: ADP-03 — kickoff authority

- **Approver:** Project owner, explicit approval in conversation.
- **Approval recorded:** 2026-11-30T01:17:58Z (UTC).
- **Effective date:** 2026-11-30.
- **Scope:** technical authority and conversion rules for kickoff evidence consumed by a future engine-to-app adapter. This does not approve any individual source, collection activity, canonical identity, competition/season mapping, or fixture.
- **Primary authority:** the organiser that controls the relevant competition schedule is authoritative for the fixture's official scheduled date, kickoff and competition lifecycle. For international competitions use the relevant governing competition organiser; for domestic leagues/cups use the organiser responsible for that competition. The role must be explicitly classified per competition, season and schedule-data category under ADP-02; do not infer it from a source's name or prominence.
- **Club evidence:** an official participating-club publication is first-party corroboration for that club's own fixture listing, but does not override a conflicting current organiser schedule. If the organiser publishes no kickoff time, a UTC kickoff may be treated as **club-corroborated provisional** only when both participating clubs independently publish the same fixture date and exact kickoff instant (or the same local clock and IANA timezone), both observations pass ADP-02 and ADP-01, and no contrary organiser evidence exists. Mark the authority/status explicitly; do not label it organiser-confirmed. If only one club publishes a time, or the two disagree, kickoff remains unverified and blocked.
- **Broadcasters and other publishers:** broadcaster schedules, media listings, search snippets, aggregators and general data providers are not kickoff authorities under this decision. Preserve them as corroborating/audit evidence only. A broadcaster-only time never supplies a verified or provisional selectable kickoff.
- **Timezone conversion:** accept an exact source-published UTC instant or an explicit numeric UTC offset. For a local clock, require the source-published IANA timezone. Convert using a timezone-aware implementation; do not infer timezone from venue, competition, country, browser locale or server settings. Ambiguous or nonexistent local times (including daylight-saving transitions) fail closed unless the source provides an unambiguous offset/instant or an explicit resolution. Preserve the original local date, clock, timezone/offset and converted UTC value.
- **Conflicts and corrections:** any disagreement in date, clock, timezone or UTC instant between current eligible evidence and the controlling organiser blocks readiness. Do not average, majority-vote, select the newest record automatically or use broadcaster preference. An organiser correction controls only when the source explicitly identifies the corrected/superseded schedule record; retain the earlier observation and correction link. A club correction without matching organiser evidence does not override the organiser and leaves a material conflict blocked.
- **Freshness and provenance:** every relied-upon observation must independently satisfy ADP-01's 24-hour maximum age and ADP-02's evidence/provenance/authority/confirmation requirements. Preserve source URL/reference, source-native event ID, retrieval timestamp, payload hash, exact reported time fields and correction relationship.
- **Non-effects:** this is technical project policy, not legal advice or an external rights determination. It does not approve any source or activity, create source classifications, resolve canonical identity, authorize collection, or make fixtures selectable. ADP-04 through ADP-06 remain open.


## Approved decision: ADP-04 — canonical identity promotion

- **Decision:** canonical identity is promoted only through a controlled, auditable, two-person review and registry-commit workflow.
- **Approver:** Project owner; approval delegated explicitly to the assistant in the conversation on 2026-11-30.
- **Approval recorded:** 2026-11-30T01:17:58Z (UTC).
- **Effective date:** 2026-11-30.
- **Eligible evidence:** exact source namespace plus source-native entity ID, immutable source-record hash, retained evidence reference, and exact competition/season scope under ADP-05. Source IDs remain source evidence and are never themselves canonical UUIDs.
- **Review:** one reviewer proposes a mapping with evidence and rationale; the authenticated project owner approves it through a separate append-only review event. The owner may approve their own proposal. Ambiguous, duplicate, conflicting, composite or incomplete identities remain pending/quarantined and require additional evidence; they cannot be promoted by default.
- **Matching:** exact identifiers and approved crosswalks only. No fuzzy/name similarity, aliases alone, date proximity, home/away text, or model predictions may establish identity. Team identity must be independently approved before a fixture identity can be approved. Fixture identity requires exact approved competition, season, home team, away team and kickoff-independent stable event evidence; kickoff changes do not silently create a new identity.
- **Decision record:** immutable decision ID; entity type; proposed canonical UUID; exact source namespace/native ID; source hash and artifact references; evidence set; reviewer and approver IDs; UTC timestamps; rationale; registry version before/after; status; and superseded/reversal reference. Registry changes are append-only/versioned. Corrections or reversals create a new decision; never rewrite history.
- **Non-effects:** no automatic mapping, alias creation, source activation, schedule approval or fixture readiness. This is technical project policy, not legal advice.

## Approved decision: ADP-05 — competition and season scope

- **Decision:** every candidate must resolve through a versioned exact-identifier scope crosswalk to an approved canonical competition and season, with exact season membership evidence.
- **Approver:** Project owner; approval delegated explicitly to the assistant in the conversation on 2026-11-30.
- **Approval recorded:** 2026-11-30T01:17:58Z (UTC).
- **Effective date:** 2026-11-30.
- **Crosswalk key:** source namespace + source-native competition ID + source-native season ID (or a separately reviewed stable source season key where the provider has no numeric ID) mapped to canonical competition UUID + canonical season UUID. No competition/season name matching, inferred season-year parsing, date proximity or provider order may create a mapping.
- **Scope evidence:** retain the source's explicit competition and season identifiers, season label/date range as evidence, canonical competition/season registry version, organiser/competition scope evidence, and an exact approved season team-membership set. Membership must be explicitly evidenced for the exact season; a club's presence in another season or competition is insufficient.
- **Candidate gates:** both participant IDs must map to approved canonical teams and both teams must be members of the exact canonical season; competition and season must be approved and mutually consistent; home and away canonical teams must be distinct. Any missing, duplicate, ambiguous, conflicting or out-of-scope mapping is quarantined. Do not infer missing membership or impute missing identifiers.
- **Changes:** scope crosswalks and membership snapshots are immutable/versioned. Promotion, correction, or withdrawal creates a new reviewed version and preserves the prior evidence. A source's changed competition/season IDs trigger reassessment, not automatic remapping.
- **Non-effects:** no league expansion, source activation, canonical identity approval, fixture approval or collection is authorized by this policy.

## Approved decision: ADP-06 — unmatched-candidate reporting

- **Decision:** unresolved candidates remain in engine-side quarantine as the authoritative evidence record. A separately versioned, request-correlated diagnostic sidecar transports a safe, non-selectable summary to the app; never force unmatched candidates into the app v2 fixtures array.
- **Approver:** Project owner; approval delegated explicitly to the assistant in the conversation on 2026-11-30.
- **Approval recorded:** 2026-11-30T01:17:58Z (UTC).
- **Effective date:** 2026-11-30.
- **Contract:** openfooty-unmatched-candidate-report-v1, distinct from openfooty-fixture-selection-catalogue-v2. It must echo the app request_id, exact requested calendar window/scope, generation timestamp, engine report/schema version, retained artifact/run reference and payload hash.
- **Candidate fields:** opaque candidate/review key; source ID and source-native event ID; source competition/season IDs and participant IDs where available; source-record hash/reference; machine-readable blocker/reason codes; review status. Names may be display labels only. Never include or imply canonical UUIDs for unresolved entities; do not expose raw payloads or unreviewed identity assertions as canonical facts.
- **Diagnostics:** report counts by disposition and reason code, plus the number of quarantined candidates. Counts must reconcile to the exact request window and source packet. Every candidate receives one primary disposition and may have multiple secondary blockers. Pagination, if used, must include stable cursor/total semantics and a completeness indicator. Missing reports or count mismatches are diagnostic failures, not zero unmatched candidates.
- **App behavior:** display sidecar content only as diagnostics/review links. It must not create picker rows, predictions, ledger entries, training examples or selectable fixtures. App v2 readiness is calculated independently; a missing/failed sidecar cannot upgrade or downgrade an individual fixture's identity evidence.
- **Retention and provenance:** the engine retains the full evidence and audit trail. Sidecar retains exact artifact/report references and hashes; no raw provider payload duplication is required in the app.
- **Non-effects:** this decision does not approve unmatched candidates, identity mappings, source activity, collection, prediction use or app selection. It defines reporting only.


## Owner-authorized amendment — ADP-04 single-human approval

- **Authorization:** Project owner explicitly authorized one authenticated project-owner approval to replace the two-distinct-human requirement on 2 December 2026.
- **Authenticated GitHub identity:** `github:jacksonader003-ship-it`.
- **Supersedes:** ADP-04's earlier two-person proposer/approver separation for this project's Phase A and Phase C identity decisions.
- **New control:** proposal and review remain separate append-only events, but both must be attributed to the authenticated project owner. The owner may approve their own proposal. The validators reject any missing, additional or different owner identity.
- **Evidence requirements:** exact namespaced source identity, immutable record hashes, exact competition/season scope, evidence references, rationale, UTC timestamps, and before/after registry versions remain mandatory. Team identity must still precede fixture identity.
- **Non-effects:** this amendment does not approve any individual team, fixture, competition, season, source link, timezone assumption or schedule. It does not authorize data collection, DB writes, production changes, predictions or model changes.
