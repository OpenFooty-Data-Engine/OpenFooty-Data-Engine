# OpenFooty Phase 1 damage-control report

**Checked:** 2026-12-21  
**Database:** Neon project `red-pond-93820022`, database `openfooty`  
**Target branch:** `rebuild-schema-dev` (`br-polished-block-biwg82yd`)  
**Git branch:** `fix/migration-013-fixture-identity`

## Completed repairs

1. Applied migration 013 and added regression coverage for mutable kickoff, venue and lifecycle changes. A changed fixture lifecycle/kickoff submission returned `UNCHANGED`, not a fixture conflict.
2. Applied migration 018 after the duplicate-fixture audit showed that Scottish league providers use different round labels for the same match. League fixture matching now ignores provider-specific round labels; cup fixtures still require round-label identity when no stage key exists. Regression test passed.
3. Added controlled evidence-backed result correction functions (migrations 014–015). Resolved six fixture score conflicts:
   - Hull City 0-0 Millwall (8 May 2026)
   - Middlesbrough 0-0 Southampton (9 May 2026)
   - Millwall 0-2 Hull City (11 May 2026)
   - Hull City 1-0 Middlesbrough (23 May 2026)
   - Southampton 1-1 Middlesbrough after 90 minutes (2-1 after extra time, 12 May 2026)
   - Charlton Athletic 1-3 Portsmouth (17 February 2026)
4. Closed three historical source-conflict issues for Charlton–Portsmouth, Casa Pia–Rio Ave and Moreirense–AVS with resolution evidence.
5. Audited the complete OpenFootball Serie B 2025/26 JSON. Its 26 bare `[0,0]` score arrays are unscored placeholders; none of the 380 matches is encoded as an actual full-time 0-0 score object. Applied migration 016 and quarantined all 26 affected result rows as provisional, retaining their evidence and audit log.
6. Applied migration 017 and corrected the two remaining result-bearing unknown lifecycle records to `completed` using match-specific verified evidence.
7. Audited the existing 412-row logical team identity map and documented the Athletic Club three-ID case. No new team merges or physical team deletions were performed.
8. Audited the 42 exact-kickoff Scottish Premiership duplicate groups and documented all 86 fixture records / 44 excess rows. No fixture deletion was performed.

## Verification after repair

- Fixtures: 11,664
- Accepted results: 8,665
- Provisional results: 29 (includes 26 unscored Serie B placeholders)
- Accepted team-stat rows: 8,370
- Accepted player-stat rows: 12,042
- Evidence records: 2,805
- Open ingestion conflicts: 0
- Fixtures with conflicting accepted scores: 0
- Fixtures with multiple accepted result rows: 0
- Unknown-lifecycle fixtures with accepted results: 0
- Lifecycle counts: 8,665 completed; 2,902 scheduled; 97 unknown
- Prediction readiness: 350 core-input-present; 7,019 insufficient recent statistics; 2,459 insufficient recent history; 1,836 missing exact kickoff
- Serie B 2025/26: 283 accepted results, 26 quarantined placeholders, 97 results still missing

## Remaining approval-gated work

1. Scottish Premiership 2025/26: reconcile 42 same-kickoff duplicate groups (44 excess fixture rows). Each row currently has one accepted result and one schedule observation. The exact IDs and suggested survivor candidates are in `phase1_duplicate_fixture_review_2026-12-21.md`. Obtain approval before deleting or reassigning any fixture.
2. Team identity auditability: the existing 412-row map has no per-mapping evidence/approval field; 230 old IDs remain referenced by fixtures and all 412 remain in memberships. The complete map is in `phase1_existing_team_identity_map_2026-12-21.md`. Do not physically consolidate or delete team rows until evidence and approval references are attached.
3. Serie B 2025/26: 97 genuine result records remain to be researched/populated. This is now a population gap, not a false 0-0 accepted-result issue.

## Previously reported cleanup targets

- No Test League season is currently registered.
- No fixture with zero result, statistic, tactical, schedule and external-ID dependencies remains.
- The prior Premier League 2025/26, La Liga 2025/26 and Bundesliga 2025/26 duplicate-count issues are marked resolved; current fixture counts are 380, 380 and 306 respectively.

## Safety

All changes were applied to `rebuild-schema-dev`. No main branch, production branch, physical fixture deletion or physical team deletion was performed. All result/lifecycle/quarantine changes are recorded in `canonical_change_log` with evidence references.
