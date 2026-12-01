# Layer 6 — DataSportsAPI standings position semantics and temporal boundary

**Audit date:** 1 December 2026  
**Scope:** Offline interpretation of the public DataSportsAPI standings documentation against the retained 2026/27 Layer 6 snapshot/row-lineage evidence.  
**Decision:** Provider position semantics are now documented more precisely. This does not establish upstream publisher identity, an official as-of instant, competition-rule equivalence, or canonical standings eligibility.

## First-party provider documentation

Reviewed:

- [DataSportsAPI — Standings endpoint](https://datasportsapi.com/docs/leagues/standings/)
- [DataSportsAPI — Sports data reference](https://datasportsapi.com/docs/reference/)

The standings endpoint documentation makes the following distinctions:

1. A standings response can represent the default primary table, or all tables when `group=all` is requested. A season can contain multiple tables (for example groups, conferences, divisions and an overall table).
2. `meta.overall` identifies whether a returned table contains every team in the season. `meta.group` and `meta.groupCount` describe the table grouping. Football competitions may expose separate home and away tables.
3. `meta.source` distinguishes `upstream` tables from `computed` tables. This field is part of the documented response contract; it must be retained and adjudicated per snapshot rather than inferred from the fact that the API returned a table.
4. `meta.tieBreakRule` is described as the tie-break text supplied by the provider's data source. It is provider-native evidence, not proof that the text matches the applicable competition regulation.
5. The provider documents that it normalizes positions to 1..n when the source numbering does not do so. However, where a points table has repeated or skipped positions because ties are settled by head-to-head results not represented in the rows, the provider preserves the source row order.
6. The endpoint documentation says tables are updated once a day. That is a refresh-cadence statement, not a per-response or official-publisher as-of timestamp.

The reference documentation also describes the standings row `position` as the position in the returned table, and explains that the provider may preserve source row order for ties whose head-to-head basis is not represented in the row fields.

## Consequences for retained Layer 6 evidence

The 30 November retained snapshot lineage register covers 13 DataSportsAPI standings responses and 282 team rows. It preserves response hashes, retrieval timestamps, provider competition/season IDs, provider team IDs, row indices, points, score fields and provider-native tie-break/score-unit metadata. The register records the provider source marker as not retained in its manifest and records official as-of timestamps as not exposed.

The documentation review adds the following interpretation controls:

- A row's `position` must not automatically be interpreted as an independently calculated rank. Depending on the source response, it can be a provider-normalized position or preserved source row order.
- A tied position or non-sequential position can be meaningful source ordering; do not sort or re-rank tied rows locally unless the competition-specific rule and complete relevant match evidence support that operation.
- A `tieBreakRule` string is not an official-rule adjudication. Keep it beside, not in place of, the exact competition/season rule evidence.
- Table scope must be checked using the original response metadata. A default/primary group, a group table, an overall table and a home/away table are not interchangeable. If required metadata was not retained, record that as a provenance gap rather than reconstructing it from the row count.
- A daily refresh cadence does not establish when the official publisher's table was true. Provider retrieval time remains distinct from both provider refresh time and official-publisher as-of time.

## What this review does not establish

- The public documentation does not name the upstream football standings publisher/collector behind DataSportsAPI.
- The public documentation does not expose a per-response official-publisher as-of timestamp or a historical version identifier for the table.
- A daily refresh statement does not prove the table was current at a particular instant.
- The provider's tie-break text does not establish equivalence to the competition's current-season regulations or the rules used for provisional in-season ordering.
- The review does not resolve the three LaLiga Hypermotion row conflicts, points deductions, postponed-match as-of effects, or split/group-table semantics for competitions whose exact structure is not established.

## Updated Layer 6 decision

- Provider response/row lineage: **RECOVERED** for the 13 retained snapshots / 282 rows.
- Provider-native tie-break/score-unit fields: **RETAINED**; table-source/group metadata still requires per-snapshot verification.
- Provider position semantics: **DOCUMENTED**; normalized rank versus preserved source ordering must be distinguished.
- Upstream publisher identity: **UNKNOWN**.
- Official-publisher as-of timestamp: **NOT EXPOSED**.
- Competition/season rule equivalence: **PARTIAL / NOT APPROVED**.
- Canonical rule eligibility: **0/13** in the existing adjudication.

Layer 6 remains **PARTIAL**. This review makes no standings corrections, canonical writes, feature activation, training, prediction or model-weight changes. No provider requests or natural collection were performed.

## Source and evidence references

- Retained provider-row lineage: `data/verification/layer6_provider_standings_raw_manifest_2026-11-30.json`.
- Retained per-snapshot/as-of register: `data/verification/layer6_lineage_asof_register_2026-11-30.json`.
- Existing consolidated comparison: `docs/verification/LAYER6_STANDINGS_VALIDATION_CONSOLIDATED_2026-11-28.md`.
- Official rule adjudication: `data/verification/layer6_official_rules_adjudication_2026-11-30.json`.
