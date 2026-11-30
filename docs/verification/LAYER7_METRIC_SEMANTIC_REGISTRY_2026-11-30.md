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

| Native key | Current evidence | Semantic state | Model use |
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

The machine-readable registry records all 17 observed/excluded metric keys, their definitions, evidence status and unresolved questions.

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

