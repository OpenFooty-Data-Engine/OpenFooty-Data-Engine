# 2025/26 Bundesliga identity approval

## Decision

The owner approved the 18-decision proposal for the 2025/26 Bundesliga on
2026-12-19.

The decision record is
`diagnostics/BT_02_2025_26_IDENTITY_APPROVAL_DECISION_2026-12-19.json`.

The approved registry snapshot is
`data/identity/openfootball_2025_26_owner_approved_2026-12-19/identity_registry.v1.snapshot.json`.

The base 2026/27 seed snapshot at
`data/identity/openfootball_seed_2026-11-29/identity_registry.v1.snapshot.json`
is unchanged.

## What was approved

| Item | Count |
|---|---:|
| 2025/26 Bundesliga team links | 18 |
| Links to existing canonical teams | 15 |
| New canonical team allocations | 3 |
| Registry canonical teams before / after | 156 / 159 |
| Registry source links before / after | 294 / 312 |
| Registry identity events before / after | 457 / 478 |

The three new canonical teams are:

| Canonical team | Canonical UUID |
|---|---|
| `1. FC Heidenheim 1846` | `f493b279-d220-4863-a020-07bcd6e659f5` |
| `FC St. Pauli 1910` | `1f88eef9-9928-4bfe-8ed9-5eabd945b84f` |
| `VfL Wolfsburg` | `96f512d4-cc87-43cf-9890-24c2ea4913c3` |

## Evidence basis

Every approved link carries:

- the exact 2025/26 OpenFootball source team row hash;
- the source URL;
- the retained raw payload SHA-256
  `17d0999db6281e6365823acdbce41a4f01dd469eac63e1f897e4e47c02906672`;
- the owner approval reference;
- the proposal path;
- for 15 teams, the existing approved 2026/27 link and canonical UUID.

The source team IDs are stable OpenFootball IDs. No fuzzy name matching, date
proximity, provider inference or cross-provider alias was used.

## Backtest result

The approved snapshot is the default registry for `backtest-universe`.

`diagnostics/backtest_universe_cdfa1ca50d07cb61.json` reports:

| Competition | Season | Completed | Approved links | Evaluable | Verdict |
|---|---|---:|---:|---:|---|
| de-bundesliga | 2025-26 | 306 | 18 | 216 | evaluable |
| de-bundesliga | 2026-27 | 33 | 18 | 25 | evaluable |

Overall status: `PILOT_EVALUABLE`.

The 2026/27 measurement now uses 2025/26 history. The 2025/26 measurement uses
in-season history only, so 90 early-season fixtures remain excluded as
`insufficient_history`.

## What was not changed

- No membership was added for the new teams.
- No alias evidence was added.
- No source control was changed.
- No statistics scope was approved.
- No backtest corpus, model fit or model-skill claim was produced.

## Next gate

The next step is BT-03: declare and implement the availability reconstruction
policy. The identity gate for the Bundesliga pilot is now open; the other
competitions remain outside the pilot until separately approved.
