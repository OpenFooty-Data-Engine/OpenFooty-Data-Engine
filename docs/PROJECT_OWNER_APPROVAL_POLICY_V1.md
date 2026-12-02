# Project-owner approval policy v1

**Effective:** 2 December 2026  
**Decision authority:** one authenticated project owner  
**Authenticated GitHub login:** `jacksonader003-ship-it`  
**Authorization:** explicit project-owner authorization in the project conversation on 2 December 2026.

## Decision

For Phase A and Phase C in the coordinated OpenFooty Data Engine and football-prediction-app repositories, one authenticated project-owner approval replaces every requirement for two distinct human reviewers or a distinct human proposer and approver.

The owner identity is `github:jacksonader003-ship-it`. Validators must accept exactly this identity for owner-approved decisions and reject missing, additional, duplicate, or different reviewer identities.

## Covered controls

- Competition/season scope crosswalk decisions.
- Canonical team/source-link identity decisions, including the targeted 11footy approval gate.
- Canonical fixture and cross-source fixture identity decisions.
- App competition/season crosswalk approvals.
- App engine-to-app team identity bridge approvals.
- App cross-source fixture identity approvals.
- Engine append-only identity decision ledger. The owner may propose and review their own proposal using separate immutable events.

## Preserved evidence and safety requirements

Every approval still requires exact source namespace/native IDs, exact competition/season scope, immutable source-record hashes where specified, retained evidence references, rationale, UTC timestamps and all existing canonical identity, team membership, fixture ordering, kickoff and timezone checks. Team identity decisions must precede fixture identity decisions.

Candidate, disputed, blocked, stale, ambiguous and conflicting records remain ineligible. No name-only/fuzzy matching, guessed timezone, fabricated evidence, automatic promotion or silent conflict resolution is permitted.

## Audit and authentication

The reviewer identifier is not proof by itself. Decisions must be made through the authenticated project-owner GitHub account and preserved in repository commits/PR history. Include the relevant PR/commit URL in evidence references when committing a decision. Do not record the assistant as a human reviewer. The assistant may prepare technical assessments and validation reports but cannot issue the owner's approval.

## Non-effects

This policy does not approve any individual source, team, fixture, competition, season, mapping or timezone assumption. It does not authorize natural collection, provider requests, database migrations/writes, production cutover, prediction execution, ledger writes or model changes. The legacy app behavior remains unchanged until Phase C parity evidence is complete and a separate cutover is approved.

This policy supersedes earlier two-distinct-human requirements only for the Phase A and Phase C identity decisions listed above. Future changes to approval authority require explicit project-owner authorization and a new versioned policy record.
