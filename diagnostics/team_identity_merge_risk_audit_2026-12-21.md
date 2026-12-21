# Team identity mapping risk audit — 2026-12-21

**Database:** Neon `openfooty` / `rebuild-schema-dev`  
**Repository branch:** `fix/migration-013-fixture-identity`  
**Scope:** read-only mapping/dependency audit. No team merges or team deletions were performed.

## Mapping inventory

| Measure | Count |
|---|---:|
| Mapping rows | 412 |
| Distinct old team IDs | 412 |
| Distinct canonical team IDs | 266 |
| Old IDs with fixture references | 230 |
| Old IDs with team-stat rows | 84 |
| Old IDs with tactical rows | 73 |
| Old IDs with season memberships | 412 |
| Old IDs still referenced in 2026/27 fixtures | 208 |

## Dependency-risk buckets

The buckets are mutually exclusive, based on dependencies attached to the old ID:

| Bucket | Mappings | Meaning |
|---|---:|---|
| Membership only | 182 | No fixture, team-stat, or tactical references; membership rows still need careful handling |
| Fixture only | 146 | Fixture references must be transferred and checked |
| Fixture + team stats | 11 | Fixture and statistic dependencies |
| Fixture + team stats + tactics | 73 | Highest data-transfer risk |

No mappings were found with tactics-only or stats-only dependencies.

## Identity evidence and ambiguity

- 334 mappings have normalized names that match exactly; 78 have different normalized names.
- 198 old-team records have no country code; 393 canonical-team records have no country code. There are no known non-null country-code conflicts, but the missing values prevent country from being used as a reliable validator.
- 158 mapping rows have at least one overlapping season membership between the old and canonical IDs; these create 169 old/canonical membership-season overlap pairs.
- 0 mappings form a chain where an old ID is also another mapping's canonical ID.
- 0 fixtures were found with the mapped old and canonical IDs appearing as the opposing teams in the same fixture.
- 161 mappings have an alias on the canonical team matching the old name, sourced from `football-charts-api`; 10 have the reverse alias pattern. These alias rows are useful supporting evidence but are not independent identity proof because they come from one provider and do not create a cross-source ID match.
- 0 mappings have a shared provider-native ID across both old and canonical team records.
- The `team_identity_merges` table has no per-mapping evidence ID, approval reference, reviewer, or decision status. The 33 existing team-related evidence records do not identify any old/canonical mapping pair.

## Row-level review file

The enriched CSV contains exact old/canonical UUIDs, names, country codes, normalized-name comparison, fixture/result/stat/tactical counts, membership seasons and overlaps, 2026/27 fixture references, provider-alias fields, evidence status, and review priority:

The 81 lowest-dependency exact-name mappings (no fixture/stat/tactical dependencies and no overlapping membership seasons) are separately listed here for focused evidence review. This is a review subset, not merge authorization:

[Open the 81 low-dependency exact-name candidate CSV](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/team_identity_low_dependency_exact_name_candidates_2026-12-21.csv)

[Open the 412-row team identity review CSV](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/team_identity_merge_review_2026-12-21.csv)

## Recommendation and safety decision

Do not execute a bulk merge. Even the 182 membership-only mappings are not automatically safe: 76 have overlapping season memberships, and 81 have exact normalized names with no fixture/stat/tactical dependencies or membership overlap, but those 81 still lack complete country metadata and independent identity evidence.

The next safe step is to build a source-backed identity decision for each proposed mapping, prioritizing the 81 lowest-dependency exact-name pairs. Each decision should include:
1. old and canonical team UUIDs;
2. official club/league identity source or independent provider crosswalk;
3. country and competition/season context;
4. source-native ID comparison where available;
5. fixture, accepted-result, statistic, tactical, and membership transfer impact;
6. explicit disposition: same entity, distinct entity, or unresolved.

Only after the exact pair manifest and dependency-transfer plan are reviewed and approved should any team merge be executed.

## Current Phase 1 open issue

The Serie B evidence-verification backlog has since been resolved. The `team_identity_merge_evidence_missing` issue is now the only open DQ issue and remains open by design. No team identity data was mutated during this audit.
