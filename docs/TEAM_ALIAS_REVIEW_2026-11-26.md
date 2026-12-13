# Season-scoped provider team-alias review — 27 November 2026

## Decision

The 2026/27 season-scoped register now covers **110 official event contexts across 16 active target competitions**, with **343 unique provider-team aliases** and **218 provider observations**.

| Provider | Verified provider-team aliases |
|---|---:|
| DataSportsAPI | 145 |
| Highlightly | 92 |
| football-data.org | 106 |
| **Total** | **343** |

The register's 218 provider observations comprise the 187 observations in the first four official fixture audits plus 31 observations in the fifth audit.

The 110 event contexts comprise:
- Original official sample: 30 fixtures across five competitions.
- Second sample: 30 fixtures across five additional competitions.
- Third sample: 30 fixtures across five additional competitions.
- Türkiye Süper Lig supplement: six fixtures.
- Final candidate-resolution sample: 14 fixtures across six competitions.

The 16 covered competitions are Premier League, Championship, Bundesliga, Serie A, La Liga, 2. Bundesliga, Segunda División, Ligue 1, Scottish Premiership, Primeira Liga, Serie B, UEFA Europa League, UEFA Conference League, Eredivisie, Saudi Pro League and Süper Lig (Türkiye).

## Manual candidate review

The offline reconciliation candidate generator surfaced 68 possible cross-provider name-variant pairs. All 68 now have official event context across **51 unique fixture contexts**.

Confirmation requires both provider-native event IDs to appear in the same official event-register entry, with the same target competition and exact UTC kickoff. Similarity scores alone are never sufficient.

The final 17 pairs were confirmed using 14 additional official fixture contexts across Bundesliga, Championship, La Liga, Ligue 1, Premier League and Serie A. The fifth audit contains 31 provider observations with raw-response provenance and zero kickoff conflicts.

- **68/68 pairs** have matching official context for this season-scoped evidence register.
- **0 pairs** remain pending official event evidence.
- **0 automatic links or merges** were created.
- **0 canonical team IDs** were assigned.

The complete pair-level decisions, provider event IDs, official event indexes and source URLs are in [the manual alias candidate review JSON](../data/identity/manual_alias_candidate_review_2026-11-26.json).

## Official event evidence

The register's event indexes point to five immutable audit records:

1. [Original official fixture audit](../data/verification/official_fixture_audit_2026-11-26.json) — Premier League, Championship, Bundesliga, Serie A and La Liga.
2. [Official fixture audit expansion](../data/verification/official_fixture_audit_expansion_2026-11-26.json) — 2. Bundesliga, Segunda División, Ligue 1, Scottish Premiership and Primeira Liga.
3. [Official fixture audit expansion 2](../data/verification/official_fixture_audit_expansion_2_2026-11-26.json) — Serie B, UEFA Europa League, UEFA Conference League, Eredivisie and Saudi Pro League.
4. [Türkiye Süper Lig official fixture audit](../data/verification/official_fixture_audit_turkey_2026-11-26.json) — six TFF Matchweek 13 fixtures.
5. [Final candidate-resolution fixture audit](../data/verification/official_fixture_audit_expansion_3_2026-11-27.json) — 14 fixtures across Bundesliga, Championship, La Liga, Ligue 1, Premier League and Serie A; 31 provider observations; zero kickoff conflicts.

## Region-qualified scope

The register stores an explicit region for every competition. Süper Lig is scoped to Türkiye; UEFA competitions are scoped to Europe; domestic competitions retain their country/region.

Each alias record retains provider-native team ID, provider name, provider event ID, target competition, region, exact UTC kickoff, official fixture index, official source URL and supporting audit path.

## Review rules and limits

- Scope is exactly the 2026/27 season and the listed competition/provider team IDs.
- Exact ordered home/away context and exact UTC kickoff remain mandatory.
- A fixture may have one or more provider observations; official fixture corroboration does not require multiple providers.
- The register is evidence data only; the reconciliation engine does not consume it yet (engine_consumption: NOT_YET_IMPLEMENTED).
- It is not a fuzzy-matching rule and must not be generalized to other provider IDs, seasons or competitions.
- Raw source rows and hashes remain unchanged.
- Official fixture agreement does not establish independent provider upstream lineage.
- No canonical team IDs, automatic alias linking, prediction readiness or source promotion is authorized.
- All 68 candidate pairs are confirmed only for this season-scoped evidence register; no operational linking has been enabled.

## Capture-window status

The official activity review accounts for all 20 target competitions. Sixteen had fixtures in the retained seven-day window; four did not: Ligue 2, UEFA Champions League, FIFA World Cup and Africa Cup of Nations. See [the remaining target-competition activity review](REMAINING_TARGET_COMPETITION_ACTIVITY_2026-11-26.md).

## Evidence basis

The first four audits use the retained region-qualified provider artifact generated at 2026-11-26T18:45:33.249062Z: [GitHub Actions run #45877780398](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45877780398), artifact ID 15145726727. The fifth audit uses the same retained artifact and records the selected raw response files, URLs, retrieval timestamps and SHA-256 hashes in its own manifest. No new provider requests were made for the fifth audit.

Machine-readable register: [data/identity/team_aliases_2026-27.json](../data/identity/team_aliases_2026-27.json).
