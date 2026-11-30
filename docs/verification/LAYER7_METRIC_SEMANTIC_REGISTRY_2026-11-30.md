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

The machine-readable registry records 17 comparison-ledger metric keys plus the excluded `tacklesWon` ratio key (18 comparison-scope keys). This is not the full provider-native metric universe: the 11 comparison-fixture payloads contain 50 distinct keys, including 32 raw-only keys that were not compared with official sources. The per-key counts in the table describe only the five newly added fixture comparisons, not all 11 fixtures.


## Raw payload metadata and provenance

The two retained raw-response artifacts were downloaded and inspected offline; no provider requests were made:

- Artifact [15178948035](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45956895120/artifacts/15178948035): 11 responses, all 11 manifest hashes verified; generated 27 November 07:12:58 UTC.
- Artifact [15250780488](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46112318603/artifacts/15250780488): 12 responses, all 12 manifest hashes verified; generated 28 November 05:29:30 UTC.

The 11 consolidated fixture responses were found in those archives. All 11 contain `all`, `period1` and `period2` periods. Across these 11 payloads there are 50 unique metric keys and 1,444 metric-item observations in seven groups. Seven keys have `kind=ratio`: `tacklesWon` is the only one in the comparison scope; six others (`accurateCrosses`, `accurateLongBalls`, `aerialDuelsWon`, `finalThirdPhaseStatistic`, `groundDuelsWon`, `successfulDribbles`) are raw-only. Ratio items preserve home/away numerator and denominator totals. `duelsWonPercentage` is a percentage `value`, not a ratio: no numerator/denominator is supplied. `finalThirdPhaseStatistic` is present only in the `all` period. Duplicate keys across groups must remain distinct: `saves` appears in `matchOverview` and `goalkeeping`; `totalShots` and `expectedGoals` appear in `matchOverview` and `shots`; `tackles` appears in `matchOverview` and `defending`.

The full provider-native inventory is retained in `data/verification/layer7_raw_metric_inventory_2026-11-30.json`. The 73 comparison metric-family links contain only six explicit period selections; 67 have no period in the comparison ledger. No group identity is stored in the ledger for any of the 73 links. The raw payload preserves the full structure, but the compact lineage JSON currently stores link status/counts rather than the full selected raw item and ambiguous candidate objects. The detail builder supports those objects; persisting them is still required. `higherIs` is provider display direction only, not model utility. DataSportsAPI does not identify its upstream publisher, so independence from the official comparison sources is not established.

## Full raw metric inventory

See the [full 50-key raw metric inventory](LAYER7_RAW_METRIC_INVENTORY_2026-11-30.md) and its [machine-readable JSON](../../data/verification/layer7_raw_metric_inventory_2026-11-30.json). The comparison-scope registry remains deliberately separate from raw-only metrics.


The comparison-scope registry is intentionally narrower than the raw endpoint. The separate 50-key inventory records each key's groups, periods, kind, provider `higherIs`, observation count, fixture count and ratio totals. Thirty-two keys are raw-only and are not compared or model-eligible. Among the seven ratio keys, six are raw-only; the only comparison-scope ratio, `tacklesWon`, remains excluded. `duelsWonPercentage` must not be reclassified as a ratio merely because its display contains `%`.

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

