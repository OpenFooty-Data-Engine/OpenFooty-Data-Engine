# Layer 7 metric semantic registry — 30 November 2026

**Decision: semantic inventory only. No statistic in this registry is approved as a prediction feature.**

## Provider contract

DataSportsAPI's fixture statistics endpoint is `GET /v2/fixtures/{id}/statistics`. Its documented structure is:

`periods[] → period → groups[] → group key/name → items[] → key/name/kind/higherIs/home/away`.

Each side can expose `display`, `value` and `total`; ratio items therefore must retain numerator and denominator rather than only a formatted percentage. The endpoint can return HTTP 200 with an empty `periods` list when no statistics are available in that response. Coverage varies by fixture/competition, and live data refreshes every few seconds.

The consolidated comparison ledger currently retains the metric key, display label, home/away values and comparison status, but does **not** retain the per-item period, group, kind, `higherIs`, unit, raw display or ratio totals. Those fields must be joined from immutable raw payloads before semantic approval.

## Official-source boundary

- [Premier League statistics clarification](https://www.premierleague.com/en/stats/clarification) identifies Opta/Stats Perform as the Premier League data collection and analysis provider, lists available player/club statistics and their historical coverage, and states that match data receives post-match quality checks.
- [Opta event definitions](https://www.statsperform.com/opta-event-definitions/) supplies Opta-specific definitions. Those definitions apply when the official comparison source is Opta-backed; they do not automatically define DataSportsAPI or another competition's provider.
- [DataSportsAPI fixture statistics endpoint](https://datasportsapi.com/docs/fixtures/statistics/) and [DataSportsAPI data reference](https://datasportsapi.com/docs/reference/) supply the provider-native contract.

## Metric inventory

| Native key | Added five-fixture comparison evidence | Semantic state | Model use |
|---|---:|---|---|
| `ballPossession` | 5 comparisons (2 exact, 3 rounded) | Candidate only; numeric percent display is documented, calculation method is not | Excluded |
| `passes` | 4 (3 exact, 1 conflict) | Provider says attempted passes; Opta inclusion/exclusion scope still needs comparison | Excluded |
| `cornerKicks` | 5 exact | Label match only; event rules not established | Excluded |
| `offsides` | 4 exact | Label match only; event rules not established | Excluded |
| `fouls` | 4 exact | Label match only; fouls won/committed scope not established | Excluded |
| `saves` | 3 exact | Goalkeeper saves documented; event treatment not aligned | Excluded |
| `freeKicks` | 1 exact | "Free kicks won" label; awarded/taken/won semantics unresolved | Excluded |
| `yellowCards` | 3 exact | Bookings documented; disciplinary edge cases unresolved | Excluded |
| `totalShots` | 3 exact | Shots taken documented; blocked-shot inclusion unresolved | Excluded |
| `shotsOnGoal` | 3 exact | Label match; Opta includes last-line blocks, provider rule not established | Excluded |
| `shotsOffGoal` | 2 exact | Label match; woodwork/deflection rules unresolved | Excluded |
| `shotsBlocked` | 1 exact | Provider distinguishes own shots blocked from blocks made against opponents; Opta rule differs in last-line blocks | Excluded |
| `accuratePasses` | 1 conflict | Provider says passes reaching a teammate; official comparison conflicts | Excluded |
| `bigChances` | 1 exact | Opta definition available; provider equivalence not established | Excluded |
| `clearances` | 1 exact | Label match only; detailed event rules not established | Excluded |
| `interceptions` | 1 exact | Label match only; detailed event rules not established | Excluded |
| `expectedGoals` | Observed but excluded | Provider model/methodology not documented; Opta model is provider-specific | Excluded |

The comparison ledger contains 16 metric keys with comparison values plus the excluded xG candidate. The raw-lineage ledger has 17 distinct metric keys when xG correspondence is included. The raw payload observation summary has 18 distinct keys when the separate `tacklesWon` ratio key is included; that ratio remains excluded from the 17-family comparison registry. The per-key counts in the table below describe only the five newly added fixture comparisons, not all 11 fixtures.


## Raw payload metadata and provenance

The two retained raw-response artifacts were downloaded and inspected offline; no provider requests were made:

- Artifact [15178948035](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45956895120/artifacts/15178948035): 11 responses, all 11 manifest hashes verified; generated 27 November 07:12:58 UTC.
- Artifact [15250780488](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46112318603/artifacts/15250780488): 12 responses, all 12 manifest hashes verified; generated 28 November 05:29:30 UTC.

The 11 consolidated fixture responses were found in those archives. All 11 contain `all`, `period1` and `period2` periods. Provider-native group, kind and `higherIs` values are consistent for the listed keys; `tacklesWon` is the sole ratio item in this observed set and carries home/away totals in all 33 period observations per side. Duplicate keys across groups must remain distinct: `saves` appears in `matchOverview` and `goalkeeping`; `totalShots` and `expectedGoals` appear in `matchOverview` and `shots`.

The raw response metadata is now recorded in `data/verification/layer7_metric_semantic_registry_2026-11-30.json`, including all 11 fixture IDs, retrieval timestamps, HTTP 200 status, SHA-256 and artifact IDs. The comparison ledger still needs an explicit period/group choice per comparison; the raw payload itself preserves the full structure.


## 30 November raw-lineage reconciliation

The registry now reconciles the per-metric raw-lineage ledger for all 11 fixtures:

- 75 comparison records and 73 metric-link rows.
- 51 unique raw-item value matches and 22 ambiguous raw-item matches.
- 11/11 fixture hashes verified; zero raw-hash mismatches; zero missing raw fixtures.
- The 17 metric keys in the raw-lineage ledger reconcile to the 17 registry entries. The separate `tacklesWon` ratio remains in the raw-payload observation summary and exclusion list, not the comparison-link ledger.
- Per-metric link counts, unique/ambiguous counts, observed raw periods, comparison-status counts and official statistics URLs are now recorded in each registry entry.
- The consolidated comparison ledger still records eight conflicting metric records and 13 conflicting scalar values. Those values remain preserved.

Raw correspondence is not semantic equivalence. In particular, the nine `totalShots` links are ambiguous; all nine `shotsOnGoal` links are unique, but period scope is not present in the comparison ledger. The 22 ambiguous links remain unresolved and no automatic candidate selection is performed.

**Upstream lineage and official-source independence remain unresolved for all 17 registry metrics.** A unique raw-item link proves only provider event/hash/key/value correspondence; it does not prove that the official comparison source is independent or uses the same definition.

## Required next implementation

1. Extend the raw-payload comparison ledger to retain `period`, `group`, `kind`, `higherIs`, `display`, `value` and `total` for both sides.
2. Create a metric-semantic mapping only where the provider and official definitions are demonstrably equivalent.
3. Add source-specific definitions and scope; do not universalize Opta definitions across other competitions/providers.
4. Preserve exact, rounded and conflicting values separately. The one accurate-pass conflict remains unresolved.
5. Keep xG, ambiguous shot subcategories and ratio metrics excluded until methodology/denominator evidence exists.

## Guardrails

- No inference from a similar label.
- No period, unit, ratio denominator or home/away allocation inferred from a scalar alone.
- Missing remains unknown, not zero.
- No imputation, raw-data edits, canonical promotion, feature activation, training, prediction or model-weight changes.
- Preserve the agreed model weights and 10-match / 60-40 recency design.



## Raw item group/period reconciliation — 30 November 2026

The two retained raw-statistics artifacts (IDs `15178948035` and `15250780488`) were inspected offline. The 11 fixture responses used by the comparison ledger reconcile to:

- 11/11 raw SHA-256 hashes verified against the existing lineage manifest.
- 1,444 raw statistic items across 50 distinct provider-native keys.
- The 17 metric families in this comparison registry account for 656 raw items.
- 73 comparison-to-raw metric links remain: 51 unique and 22 ambiguous.
- 97 repeated metric-key/period scopes occur within the 17 families because the same key is present in multiple provider groups. These are distinct raw observations and are not automatically deduplicated.
- Seven ratio-kind keys in the full raw archive expose non-null home/away total fields. None of the 17 comparison-registry families does; denominator semantics remain unverified.

### Repeated group scopes

- `totalShots`: appears in both `matchOverview` and `shots` for each of the three periods.
- `saves`: appears in both `matchOverview` and `goalkeeping` for each of the three periods.
- `expectedGoals`: appears in both `matchOverview` and `shots`; one fixture has fewer period-specific records, yielding 31 repeated fixture-period scopes.

The new machine-readable report records, for every comparison-registry metric, raw item count, fixture count, period set, group set, kind, provider `higherIs` direction, non-null home/away total counts and repeated-scope count. Each fixture retains its raw SHA-256 and item count.

This resolves structural ambiguity about where duplicate provider keys occur, but **does not resolve the 22 ambiguous comparison links** or prove official semantic equivalence. No item was selected or deduplicated, and no metric became model-eligible.

Source: `data/verification/layer7_raw_item_scope_summary_2026-11-30.json`.


## Official-source lineage review — 30 November 2026

A public-source review now maps official statistics publishers/providers for all nine competitions in the retained comparison sample. The evidence is scope-qualified: Premier League, Championship and Saudi Pro League have official Opta/Stats Perform relationships; La Liga's Opta statement is limited to 2025/26 Fantasy performance metrics; Serie A's official 2026/27 match report names Kama, Hawk-Eye, Math and Sport; Ligue 1's Opta relationship is historical and its 2023/24 report anticipated contract end; LaLiga Hypermotion, Serie B and the base 2. Bundesliga match-statistics provider remain unidentified. AWS is recorded only for Bundesliga Match Facts, not as the base statistics collector.

The reviewed DataSportsAPI public documentation does not identify its upstream event-data collector. Therefore independence remains unresolved for all nine competitions. No comparison is promoted to independent corroboration and no metric is made model-eligible. See `data/verification/layer7_official_source_lineage_2026-11-30.json` and `docs/verification/LAYER7_OFFICIAL_SOURCE_LINEAGE_2026-11-30.md` for source-level scope and URLs.
