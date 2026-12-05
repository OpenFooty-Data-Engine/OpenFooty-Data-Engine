# ESPN Fixture Identity Mapping Review Packet (2026-12-05)

## Review Context
This packet documents the proposed mapping preference for a specific ESPN-sourced fixture, prioritizing the later Everton-Fulham event (ID 401879212) over the Chelsea-Liverpool event, due to a later kickoff time, as per operational review criteria.

## Canonical Identities & Scope
- Everton Canonical ID: `9a1b3a22-3f75-4e27-ab05-244db9bcf971`
- Fulham Canonical ID: `afc8affa-f823-454d-baee-826ec761f2d0`
- Competition/Season Scope: `eng-pl`/`eng-pl:2026-27`
- Reviewer: `github:jacksonader003-ship-it`

## Proposed Mapping Rows for Human Review

| Source Event ID | Home Team | Away Team | Kickoff UTC | Source | Preference Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 401879212 | Everton (368) | Fulham (370) | 2026-12-06T14:00:00Z | ESPN | Later kickoff time preferred over alternative event. |
| [Chelsea-Liverpool ID] | Chelsea | Liverpool | [Time] | ESPN | Rejected in favor of 401879212 due to earlier kickoff. |

## Evidence and Gates
- **Source Data:** Run `47468535017` / Artifact `15911066127`.
- **Source IDs:** Everton 368, Fulham 370.
- **Time Validity:** `time_valid=true`, `scheduled/pre`.
- **Policy Gate:** `provider_api_links_approved` remains zero; no ESPN provider links, fixture IDs, or App crosswalks are approved.
- **Implementation Citation:** See `OpenFooty-Data-Engine/docs/verification/ADAPTER_POLICY_DECISION_REGISTER.md:129` (Non-effects: no automatic mapping, alias creation, source activation, schedule approval or fixture readiness).
- **Test Citation:** No tests are requested or applicable for this documentation update; tests remain open as per instructions.
