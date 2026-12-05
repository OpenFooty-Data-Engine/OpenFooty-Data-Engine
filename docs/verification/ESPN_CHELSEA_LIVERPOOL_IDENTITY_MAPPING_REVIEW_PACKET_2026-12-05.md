# ESPN Quarantine Candidate Identity Mapping Review Packet (2026-12-05)

**Candidate Details:**
- Event ID: 401879213
- Competition: Premier League (eng.1)
- Season: 2026
- Source Team IDs: Chelsea (363), Liverpool (364)
- Canonical IDs:
  - Chelsea FC: `f1210eff-2509-47ba-8c90-4bc33a994ef6`
  - Liverpool FC: `cb2d1b79-11b6-4577-8ce1-eef7d2413436`
- Canonical Competition/Season: `eng-pl`/`eng-pl:2026-27`

**Review Findings:**
1. **Identity & Membership:** Both teams possess `evidence_reviewed` identity and confirmed `eng-pl:2026-27` membership, as per `data/identity/openfootball_seed_2026-11-29/official_club_profile_decisions.v1.json`.
2. **Source Approval:** Approved source links are strictly limited to OpenFootball and official profiles. **`provider_api_links_approved=0`** for ESPN. ESPN IDs are not inferred from name matching.
3. **Crosswalk Status:** The App crosswalk remains unapproved/zero, as per engine policy requiring exact, approved mappings.

**Evidence Citations:**
- **Official PL/Chelsea Schedule:** Evidence of 380/380 ordered pairings for EPL 2026/27 from OpenFootball is cited in `docs/LAYER4_COMPLETION_CHECKLIST.md:80-81`.
- **ESPN Artifact Provenance:** The comparison between Open-Matchday and ESPN is noted as aggregator consistency evidence, not independent upstream corroboration, per `docs/PRIORITY_EXECUTION_CHECKPOINT_2026-11-26.md:79`.
- **Identity Policy:** Identity approval requires explicit evidence and owner sign-off, not name matching, per `docs/verification/ADAPTER_POLICY_DECISION_REGISTER.md:127`.

**Proposed Review Rows (For Human Review Only):**
*   Row 1: Candidate ID 401879213, Team A (Chelsea), Team B (Liverpool), Status: Identity Mapping Pending, Source: ESPN, Approval Status: Unapproved (0).

**Conclusion:** No IDs are created, no registry is written, no links are approved, and no canonical fixture is created. This packet serves only for human review against established engine guardrails.