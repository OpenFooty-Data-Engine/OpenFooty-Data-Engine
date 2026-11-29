# OpenFooty-Data-Engine — execution priorities, 29 November 2026

This checkpoint supersedes the earlier 27 November execution ordering where later evidence below changes the status. It records technical state only. Legal interpretation and source-rights decisions remain with the project owner.

## Verified changes since the previous checkpoint

### Fixture discovery and app integration
- Natural OpenFootball collection run [#46219666784](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46219666784) completed and its canonical artifact passed engine-side integrity checks: 2,916 fixtures, 156 teams, 441 results, no duplicate fixture IDs and no broken team references.
- In the 2026-11-29 through 2026-12-06 source-calendar window, 124 candidate rows were found. 57 have a source-local clock; none has an explicit timezone; all 124 have lifecycle `unknown`. They remain catalogue candidates, not confirmed scheduled fixtures or prediction-ready records.
- The football-data.org probe [#46229697621](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46229697621) captured 94 records in eight target competitions with 94/94 valid provider IDs and 94/94 explicit UTC kickoffs. Both requests returned HTTP 200 and raw response hashes were independently verified. Its decision remains `QUARANTINE_ONLY_NOT_PROMOTED`.
- A conservative comparison found 66 candidate overlaps between football-data.org and OpenFootball using competition, ordered normalized team names and source-calendar date. This is not exact-UTC reconciliation: OpenFootball timezone and lifecycle remain unknown.
- Engine PR [#928](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/928) is merged as `a6549c47dc1838d027b66eb93bdfd9ddad8d8a2f`. It adds an offline, reproducible football-data.org/OpenFootball artifact reconciler and regression tests. Using the retained 29 November artifacts, it found 66 exact competition/date/ordered-team candidate pairs from 94 football-data.org records and 124 OpenFootball candidates; 28 football-data.org and 58 OpenFootball records remain unmatched. There were no ambiguous football-data.org keys. Of the 124 OpenFootball rows, 57 had a local clock, zero had explicit timezone, and all 124 had lifecycle `unknown`; 47 of the 66 candidate pairs had a local clock. These are candidate identities only, not exact UTC event reconciliation. No timezone/lifecycle inference or canonical writes occurred. See [reconciliation report](FOOTBALL_DATA_OPENFOOTBALL_RECONCILIATION_2026-11-29.md).
- Engine PR [#925](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/925) is merged as `9da763aa640c33e6ea45e615d902d8d8ad4ae7f7`. It aligns the seven-day football-data.org workflow's effective request cap/report with its two actual requests and adds regression coverage.
- App PR [#622](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/622) is merged as `c67b1c81bc03745739b3dce4e8bd094b697b1641`. The readiness assessor now handles valid `DATA_INCOMPLETE` / `FIXTURE_NOT_FOUND` responses with null team profiles and returns a structured blocked report instead of crashing. Exact-head CI passed in run [#46230666304](https://github.com/OpenFooty-Data-Engine/football-prediction-app/actions/runs/46230666304).
- Live Streamlit acceptance is still pending. The previously recorded deployment URL returned HTTP 404, and no replacement deployment URL was found in the app repository. Issue #615 remains open.

### API Ninjas
- PR [#862](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/862) is merged as `e411e137d6ed695d1634a12f2188d5dc07da202c`.
- The 27 November three-date trial [#46052427098](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46052427098) completed 63 requests across 21 provider competition codes, returning 119 observations with 119 unique fixture IDs, 238 distinct team IDs, no missing team IDs/kickoffs, no date mismatches, no duplicate IDs and no request errors/rate limits.
- A limited ESPN comparison found 43 exact ordered-team/UTC-kickoff matches across five competitions, with zero kickoff conflicts; all 43 also had `scheduled` status in both feeds. The 43 matched fixtures corroborated 86 distinct API Ninjas team IDs against ESPN team IDs; 152 provider team IDs were not covered by that sample.
- The season-scoped identity queue classified 149 of 238 team IDs as single-name candidates for manual review, 77 with no exact candidate in the bounded alias register, and 12 outside that register (MLS). There were zero provider ID/name conflicts and zero ambiguous candidates. No canonical IDs were assigned.
- All 119 observations carried provider status `scheduled`, but lifecycle remains unestablished without repeated snapshots. The new daily workflow is limited to the 20 registered project competitions (excluding MLS), capped at 20 requests, and remains quarantine-only.
- PR [#930](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/930) is merged; the daily workflow now requires repository variable `API_NINJAS_QUARANTINE_ENABLED=true` before any network request. If it is not enabled, the workflow writes a zero-request skip record. The project owner must set that technical variable after their separate source-use review.
- Technical qualification remains **promising but incomplete**: identity review, repeated-snapshot lifecycle validation, and broader independent fixture corroboration remain open. No canonical ingestion, provider activation, source-priority change, training or prediction use has occurred. See [API Ninjas technical qualification checkpoint](API_NINJAS_TECHNICAL_QUALIFICATION_2026-11-29.md).
- The project owner retains all legal/source-rights decisions.

### Layer 8 — FPL and squad evidence
- Natural FPL collection run [#46220171589](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46220171589) succeeded. Artifact #15293327946 has a verified ZIP SHA-256 and reports four archived snapshots, 20/20 teams, 674 unique player IDs and zero collection validation errors.
- Latest snapshot: 277/674 records have no `news_added` timestamp; 280/674 have no current-round chance; 277/674 have no next-round chance. Nine teams' latest available news timestamp was older than seven days at retrieval. The adjacent-snapshot audit reports 97/674 tracked records changed; these are feed transitions, not verified availability.
- The Premier League injury page was last updated 17:54 GMT on 28 November, about 9.5 hours before the latest FPL snapshot. Its 76 listed rows versus 63 FPL `i` statuses match exactly at team-count level for 8/20 clubs only. This is a coarse aggregate comparison, not player-level concordance or semantic equivalence.
- Layer 8 remains partial. Null injury/news fields remain unknown, not fit/available. No team-impact score or 5% model feature is active.

### Layer 7 — match statistics
- The retained official-comparison sample has reached 10 completed fixtures across eight competitions.
- Consolidated denominator: 68 metric comparison records (57 exact, 3 rounded, 8 conflicts) and 131 scalar values (112 exact, 6 rounded, 13 conflicts).
- Retained ratio arithmetic and period checks are internally consistent for the validated subset, but official metric equivalence, denominator populations and upstream lineage remain incomplete. xG remains excluded where methodology equivalence is not established.
- Layer 7 remains in progress; no feature activation or training use follows from these audits.

### CI reliability
- PR [#653](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/653) remains open. GitHub Actions passed on its head, but no CircleCI status or artifact exists for the same SHA. Its own acceptance contract requires both platforms to run the shared gate on the same commit. Do not merge or claim parity until that evidence exists.

## Prioritized execution order

### P0 — complete the read-only app acceptance
1. Obtain the active Streamlit deployment URL or a current app-generated catalogue request ID.
2. Run a stored-fixture search against the natural OpenFootball artifact and inspect the exact response envelope.
3. Select one candidate and confirm the engine response is fail-closed when timezone/lifecycle is unverified.
4. Confirm the app now emits a structured blocked readiness report, with prediction execution and ledger writes disabled.
5. Record exact engine run/artifact IDs, request ID, response hash and app commit. Keep issue #615 open until this succeeds.

### P1 — reconcile fixture identity, kickoff and lifecycle
1. The first reproducible offline reconciliation is complete: 66 candidate pairs, 28 football-data.org-only rows, and 58 OpenFootball-only rows.
2. Next, add the enabled Football Charts API quarantine snapshots to the same comparison, but only from an existing natural run or a separately authorized workflow run; do not spend ad hoc provider calls.
3. Reconcile candidate pairs with explicit competition/team crosswalks and ordered home/away identity. Preserve ambiguous and source-only rows.
4. Treat the 66 same-date/team candidates as identity candidates only until exact UTC kickoff equivalence is established. OpenFootball timezone and lifecycle remain unknown.
5. Keep all results diagnostic/quarantine-only; no canonical promotion or automatic rescheduling.

### P1 — continue Layer 8 prospective availability validation
1. Let the existing daily FPL collector continue on its natural schedule; do not manually dispatch to manufacture evidence.
2. Continue aggregate-only snapshot change/freshness diagnostics and official pre-kickoff comparisons.
3. Expand official corroboration beyond the four current team samples; distinguish injury, suspension, squad selection, predicted lineup and confirmed XI.
4. Keep missing and stale observations explicit. Do not compute a player-impact score or activate the 5% component.

### P2 — continue Layer 7 semantic qualification
1. Continue offline replay of retained raw statistics; do not spend provider calls merely to enlarge the sample.
2. Qualify units, periods, team-side scope, numerator/denominator populations and official field equivalence.
3. Preserve all conflicts and missing values. Do not infer team-side values from player events.
4. Investigate provider upstream lineage separately from numerical agreement. Keep xG methods separate unless equivalence is established.

### P2 — complete Layer 6 breadth and temporal semantics
1. Expand same-season, same-as-of official standings comparisons across active target competitions.
2. Preserve partial/full table scope, publisher timestamp, tie-break rules, deductions and postponed-match effects.
3. The three previously disputed Segunda rows have been reconstructed from dated official results; broader competition coverage and per-record lineage remain incomplete.

### P3 — CI parity and operational reliability
1. Keep PR #653 open until CircleCI publishes the same test/lint report for the exact GitHub Actions commit SHA.
2. Keep Buildkite/Blacksmith runner changes separate from the offline pytest/Ruff parity gate; do not allow collection workflows to become hidden CI parity dependencies.
3. Continue natural-run artifact/hash verification and preserve run logs/reports in the repository.

## Invariants — unchanged

- Engine owns collection, raw evidence, provenance, normalization, identity/lifecycle reconciliation and canonical storage. The app consumes engine data read-only.
- No silent imputation, synthetic timezone, lifecycle inference, missing-value redistribution or weight renormalization.
- Prediction readiness requires all seven top-level components and all four tactical subcomponents for both teams; missing data blocks prediction.
- Preserve the agreed weights: recent form 20%, goals scored 10%, goals conceded 10%, home/away 10%, strength of schedule 15%, player availability 5%, tactical analysis 30% (playing style 6%, defensive structure 7%, attacking approach 7%, tactical compatibility 10%).
- Preserve the ten-match history with latest five weighted 60% and previous five weighted 40%.
- No training, prediction, ledger write, provider promotion or model-weight change is authorized by these audit milestones.
