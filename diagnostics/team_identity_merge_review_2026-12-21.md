# Team identity mapping review — 2026-12-21

## Scope
Read-only review of the existing `openfooty.team_identity_merges` map on Neon branch `rebuild-schema-dev`. This report is a review manifest only; it does not approve physical team merges, delete teams, or rewrite fixture/stat/tactical foreign keys.

## Findings
- Mapping rows: 412.
- Old team IDs: 412 (one per mapping row).
- Canonical team IDs: 266.
- Rows with fixture references: 230; rows without fixture references: 182.
- Old IDs with team-stat rows: 84.
- Old IDs with tactical assessment rows: 73.
- Old IDs with multiple season memberships: 53.
- Old IDs with aliases: 19.
- Per-mapping evidence IDs / approval references: none recorded in the existing map.

## Required handling
1. Do not physically consolidate any team records from this manifest alone.
2. Validate each mapping against official competition identity, country, source-native IDs, season continuity, and club succession/name-change history.
3. Preserve all fixture, result, team-stat, tactical, membership, alias, and source-lineage references.
4. For mappings with statistics or tactical records, require a child-row collision and uniqueness preflight before any future FK migration.
5. Add per-mapping evidence and explicit approval records before considering physical consolidation.
6. Treat same-name rows as candidates, not proof of identity. Distinguish senior teams, B teams, women/youth teams, reserve sides, and clubs with similar names.

## Columns
The accompanying CSV contains every mapping row, IDs/names, country codes, and per-old-ID counts for fixture refs, accepted results, team stats, tactical assessments, season memberships, aliases, and canonical keys. Every row is marked `NO_MAPPING_EVIDENCE_OR_APPROVAL_REFERENCE` because the current mapping table has no such reference columns.
