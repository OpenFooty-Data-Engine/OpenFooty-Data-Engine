# Backtest universe measurement (BT-01)

- Status: `PILOT_EVALUABLE` (superseded the initial blocked measurement)
- Pilot: `de-bundesliga:2026-27`
- Minimum history: 10 matches per team

| Competition | Season | Completed | Provenanced results | Approved links | Evaluable | Verdict |
|---|---|---:|---:|---:|---:|---|
| de-bundesliga | de-bundesliga:2025-26 | 0 | 0 | 0 | 0 | blocked_no_canonical_fixtures |
| de-bundesliga | de-bundesliga:2026-27 | 33 | 33 | 18 | 0 | insufficient_history |
| eng-championship | eng-championship:2026-27 | 88 | 88 | 23 | 0 | insufficient_history |
| eng-pl | eng-pl:2026-27 | 45 | 45 | 20 | 0 | insufficient_history |
| es-laliga | es-laliga:2026-27 | 64 | 64 | 37 | 0 | insufficient_history |
| fr-ligue-1 | fr-ligue-1:2026-27 | 41 | 41 | 18 | 0 | insufficient_history |
| it-serie-a | it-serie-a:2026-27 | 50 | 50 | 20 | 0 | insufficient_history |
| it-serie-b | it-serie-b:2026-27 | 0 | 0 | 0 | 0 | blocked_identity |
| nl-eredivisie | nl-eredivisie:2026-27 | 62 | 62 | 18 | 0 | insufficient_history |
| pt-primeira-liga | pt-primeira-liga:2026-27 | 58 | 58 | 1 | 0 | insufficient_history |
| uefa-champions-league | uefa-champions-league:2026-27 | 198 | 198 | 0 | 0 | blocked_identity |
| uefa-conference-league | uefa-conference-league:2026-27 | 366 | 366 | 0 | 4 | blocked_identity |
| uefa-europa-league | uefa-europa-league:2026-27 | 188 | 188 | 0 | 0 | blocked_identity |

A zero-evaluable competition is blocked with a named reason. This report does not build a corpus, approve identity or claim model skill.

## Stop decision

BT-01 is complete. The Bundesliga pilot has zero evaluable fixtures. The
2026-27 season has 33 completed fixtures with provenanced results and 18
approved exact-scope identity links, but no fixture has ten prior provenanced
results for both teams. The 2025-26 season has no canonical fixtures and no
approved exact-scope links.

BT-02 therefore stops at a proposal: `diagnostics/BT_02_identity_approval_proposal_2026-12-19.json`
has `decision: HOLD` and zero proposed approvals. No identity link is approved,
no BT-03 corpus is built, and no backtest or model-skill claim is made.

## Update after 2025/26 collection

The 2025/26 Bundesliga season was collected and promoted later on 2026-12-19.
The refreshed measurement is
`diagnostics/backtest_universe_c7b0cd6ba99768c8.json`.

| Competition | Season | Completed | Provenanced results | Approved links | Implied evaluable | Verdict |
|---|---|---:|---:|---:|---:|---|
| de-bundesliga | de-bundesliga:2025-26 | 306 | 306 | 0 | 216 | blocked_identity |
| de-bundesliga | de-bundesliga:2026-27 | 33 | 33 | 18 | 0 | insufficient_history |

The 2025/26 data gap is closed. The remaining blocker is that no 2025/26
identity link is approved. A proposal for 18 decisions is recorded in
`diagnostics/BT_02_2025_26_IDENTITY_APPROVAL_PROPOSAL_2026-12-19.json`; it
does not modify the registry. See
`docs/verification/BUNDESLIGA_2025_26_COLLECTION_2026-12-19.md`.


## Final update after owner approval

The owner approved the 18-decision 2025/26 Bundesliga identity proposal on
2026-12-19. The approval is recorded in
`diagnostics/BT_02_2025_26_IDENTITY_APPROVAL_DECISION_2026-12-19.json` and in
the versioned snapshot
`data/identity/openfootball_2025_26_owner_approved_2026-12-19/identity_registry.v1.snapshot.json`.

The final measurement is `diagnostics/backtest_universe_cdfa1ca50d07cb61.json`.

| Competition | Season | Completed | Provenanced results | Approved links | Evaluable | Verdict |
|---|---|---:|---:|---:|---:|---|
| de-bundesliga | de-bundesliga:2025-26 | 306 | 306 | 18 | 216 | evaluable |
| de-bundesliga | de-bundesliga:2026-27 | 33 | 33 | 18 | 25 | evaluable |

- Overall status: `PILOT_EVALUABLE`.
- The 2026/27 targets now use 2025/26 history, as BT-01 requires.
- The 2025/26 targets use in-season history only; 90 early-season fixtures are
  excluded as `insufficient_history`.
- No other competition is promoted by this report. UEFA competitions and
  Serie B remain `blocked_identity`; the domestic leagues remain
  `insufficient_history`.
- This is a universe measurement, not a corpus, model fit or model-skill claim.
