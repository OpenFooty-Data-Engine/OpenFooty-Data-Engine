# P12.3 — retained 11footy current-season team-link candidates

## Result
A non-approving review queue contains **20 candidate source-to-canonical team links** for the 2026/27 Premier League only. Each source-native team ID is observed in 38 fixture rows in the retained 11footy archive and is paired with the exact canonical team UUID and official 2026/27 membership decision reference.

## Evidence
- Source: 11footy release `11footy-2026-11-10`
- Existing retained workflow artifact: `15018312949`, run `45607663382`
- Archive SHA-256: `1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f`
- Retrieved: `2026-11-24T00:47:47Z`
- Source competition/season IDs: `1` / `270`
- Canonical competition/season: `eng-pl` / `eng-pl:2026-27`
- Official membership evidence: `data/identity/openfootball_seed_2026-11-29/official_membership_decisions.v1.json` (20 confirmed 2026/27 EPL membership decisions)
- Canonical identity/profile evidence: `data/identity/openfootball_seed_2026-11-29/official_club_profile_decisions.v1.json` (20 evidence-reviewed canonical team IDs and existing OpenFootball links)

Two representative source-record IDs and SHA-256 hashes are retained per candidate, alongside the full archive hash and the 38-appearance count.

## Decision boundary
All 20 remain `candidate` / `NOT_APPROVED`. The queue preserves the existing canonical identity/profile review references and the approved OpenFootball links, but does not promote the 11footy links. The retained profile decision records one reviewer, but the legacy record does not establish that the reviewer was the authenticated project owner. It is not owner approval of the new 11footy link. Legacy OpenFootball source-link/profile decisions are not retroactively converted into owner approvals; if a legacy link is relied on for a Phase A/Phase C identity decision, it must be re-reviewed and recorded under the current owner policy. Exact display-name equality is a review aid, not proof of identity. No source links were inserted into the canonical identity registry and no canonical identity was created. Any approval requires the authenticated project owner and full retained evidence review.

The archive is stale for current fixture selection. This packet covers 2026/27 only; it does not infer 2025/26 membership from current-season evidence. The 2025/26 historical membership gap remains open, so the ten-match SoS evidence requirement is not made eligible by this queue.

## Side effects
No provider request, natural collection, database write, registry mutation, prediction, training or ledger write.


## Registry approval enforcement

The identity-registry schema and validator now apply an explicit single-owner gate to any future `approved` source link whose `source_id` is `11footy`:

- Exactly one `reviewer_ids` entry is required: `github:jacksonader003-ship-it`.
- Reviewer ID must exactly match the configured project-owner identity.
- The legacy `reviewer_id` must equal the project-owner identity.
- Candidate rows cannot carry reviewer IDs or decision timestamps.
- Existing non-11footy source-link approval records retain their existing single-reviewer contract; this targeted rule does not rewrite legacy OpenFootball links.

Regression tests also verify that the official-membership evidence file's Git blob SHA matches the candidate packet, each of the 20 candidates references a confirmed 2026/27 membership decision for the exact canonical team/scope, and no 11footy link has been inserted into the identity registry. The 20 candidates remain unapproved, and the stale source snapshot remains ineligible for current fixture selection.
