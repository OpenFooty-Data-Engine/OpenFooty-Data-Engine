# Layer 7 and Layer 8 — snapshot review (28 November 2026)

## Layer 8 — player and squad evidence

### FPL adjacent snapshots

- Workflow: [run 46083824704](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46083824704)
- Artifact: `15238646262`; SHA-256 `68eb941fec91ddbb3b7f67b5af7c114ffa6c72dac9a8f713bb354aa1597bec9e`
- Newer snapshot: 2026-11-27 23:40:56 UTC
- 674/674 player records matched between adjacent snapshots; zero additions/removals.
- 77 player records had at least one tracked field change.
- Field changes: status 13; chance-of-playing-this-round 48; chance-of-playing-next-round 14; news timestamp 6; minutes 30; starts 22.
- Missing news timestamps fell from 283 to 280; no future-dated news timestamps and no validation errors in the newer snapshot.
- Aggregate-only report: player IDs, names and free-text news are not emitted.

Status/chance transitions are provider observations, not verified availability. Missing news timestamps do not mean a player is available. This remains outside prediction/training use.

### DataSportsAPI squad and standings snapshot

- Workflow: [run 46109721054](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46109721054)
- Artifact: `15248712565`; SHA-256 `38e4c9434c7335416e74e986b0fad2eeb35435de8c8627f23fe9cd704e5b4790`
- 40/40 requests completed.
- Standings observed for 13/13 mapped leagues.
- Sampled squads observed for 14/14 selected teams; 404 players observed.
- 33 players had an injury listed; zero suspension entries were returned.

The squad sample is not full competition coverage. A null injury field is not a fitness clearance, and an empty suspension list is not proof that no suspension exists outside this provider's coverage.

## Layer 7 — fixture statistics snapshot

- Workflow: [run 46112318603](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46112318603)
- Artifact: `15250780488`; SHA-256 `0fa7c493e854216ab593587a67de3116f8f00a3e3ff6ecaab06bddf10c8f9dcf`
- 12/12 fixture-statistics requests returned observations.
- 12 fixtures across 12 competitions; 1,565 statistic entries and 51 provider-native metric fields.
- Sampled competitions: 2. Bundesliga, Bundesliga, Championship, La Liga, Ligue 1, Premier League, Saudi Pro League, Segunda División, Serie A, Serie B, UEFA Conference League and UEFA Europa League.

This establishes provider field availability, not official accuracy or metric equivalence. Keep provider-native names, periods, kinds, values and display strings; do not equate similarly named metrics without definition-level validation.

## Decisions and remaining work

- Evidence-only quarantine: no canonical ingestion, prediction activation or training use.
- Keep missing values missing; do not infer player fitness or fill absent statistics.
- Next Layer 8 work: expand squad sampling beyond one team per selected competition, qualify suspension/discipline evidence, and measure repeat-snapshot freshness.
- Next Layer 7 work: continue official fixture-level comparisons until the existing 10-fixture/five-competition validation target is met; retain conflicts and definition mismatches explicitly.
- Preserve the existing prediction model and weights unchanged.
