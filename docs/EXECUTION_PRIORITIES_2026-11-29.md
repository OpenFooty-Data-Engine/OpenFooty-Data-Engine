# OpenFooty-Data-Engine — execution priorities, 29 November 2026 (refreshed)

This checkpoint supersedes the earlier 29 November ordering where verified work below changes the status. It records technical state only. Legal interpretation and source-rights decisions remain with the project owner.

## Verified progress

### P0 — app-to-engine read-only acceptance: completed
- App issue [#615](https://github.com/OpenFooty-Data-Engine/football-prediction-app/issues/615) is closed as completed.
- The live Streamlit UI returned two stored Liverpool candidates. Liverpool FC–Sunderland AFC was selected (openfootball:fixture:9c2fc7a837db77f58990).
- Engine request fixture-1795934921711443857, run [#46235156476](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46235156476), returned contract openfooty-prediction-data-v1, status DATA_INCOMPLETE, exact blocker fixture.kickoff_timezone_missing; the response artifact was uploaded and validated.
- Engine PR [#932](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/932) fixed the workflow shell issue and enabled structured response artifacts. App PR [#622](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/622) fixed null-profile handling so incomplete responses return a structured blocked readiness report.
- App PR [#623](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/623) merged as 696236f618d4827959a58ffcdbc2f0a46b098d55. It implements the project owner's API Ninjas source-use authorization in app-side collection, diagnostics, verification and promotion paths. Exact-head Python 3.11 CI passed on run [#46236731895](https://github.com/OpenFooty-Data-Engine/football-prediction-app/actions/runs/46236731895), including compile, unit tests and app import smoke check.
- The selected fixture is not prediction-ready. OpenFootball timezone and lifecycle remain unverified; freshness and model-component gates still block prediction. No prediction, ledger write, provider call or canonical write was performed during acceptance.

### P1 — three-provider fixture comparison: offline milestone completed
- Engine PR [#935](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/935) merged as 79f54399f681027630537b900b39e2eee8561cab.
- The reproducible audit compares retained API Ninjas run #46052427098 (119 observations), Football Charts API run #46120703887 (248), and football-data.org run #46229697621 (94). All three artifacts' ZIP digests are recorded in [the report](THREE_PROVIDER_FIXTURE_OVERLAP_2026-11-29.md).
- Strict normalized matches: API Ninjas ↔ football-data.org 2; Football Charts ↔ football-data.org 0; API Ninjas ↔ Football Charts 34.
- Heuristic candidate pairs: 11, 15 and 40 respectively; all 66 candidate pairs in that pass have matching recorded kickoff values. These are candidates only, not canonical identities.
- Football Charts has no native offset field; its UTC comparison is based on the documented UTC contract, not independent empirical timezone verification. Single scheduled snapshots do not establish lifecycle, and numerical/time agreement does not establish upstream independence.
- No provider request, canonical write, source promotion, model input, prediction, training or ledger mutation was performed.

### API Ninjas — technical qualification
- The project owner has authorized API Ninjas use for intended project purposes; app PR #623 removes obsolete app-side acknowledgement gates. This is not a claim that technical qualification is complete.
- The retained 27 November trial returned 119 observations from 63 requests across 21 competition codes, with unique fixture IDs and complete team IDs/UTC kickoffs. A limited ESPN comparison found 43 exact fixture/time matches across five competitions.
- Identity review remains open: 149 team IDs are single-name candidates for manual review, 77 have no exact candidate in the bounded alias register, and 12 belong to MLS outside the 20-competition project registry. No canonical team IDs were assigned.
- The offline queue audit in [PR #937](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/937) found all 149 single-name candidates have one official team-name candidate and at least one official-event evidence row; 64 have multiple data-provider observations, 85 have one provider, and no same-fixture kickoff conflicts were found. The 77 no-candidate IDs remain unresolved. See [team identity evidence audit](verification/API_NINJAS_TEAM_IDENTITY_EVIDENCE_AUDIT_2026-11-29.md).
- Repeated snapshots are still needed to validate lifecycle and fixture changes. The separate daily 20-competition quarantine workflow's first natural result must be checked when available; that collection check does not block the offline work below.

### API Ninjas — canonical registry and retained-artifact audit

- Reviewed natural canonical collection run [#46219666784](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46219666784), artifact #15293800014. Its promoted OpenFootball snapshot contains 156 team IDs and 2,916 fixtures across eight 2026/27 competitions.
- The OpenFootball adapter generates team IDs from country + exact source team name; this is deterministic but not provider-neutral. The artifact has no populated `team_aliases.csv`, and the separate official-event alias register has no canonical ID fields.
- Of Batch A's 54 candidates, 34 have unique candidate matches to canonical team rows in their expected competition after conservative suffix normalization; 19 are outside the eight-competition canonical snapshot (four 2. Bundesliga, eight Serie B, six Scottish Premiership, one LaLiga 2); Parma remains held as `Parma` versus canonical `Parma Calcio 1913`. None is approved for linking.
- Offline fixture comparison: 70 API Ninjas observations fell within the eight shared competitions; 31 ordered pairings matched, of which 20 also matched local date/clock, two had local-clock differences and nine had date differences. Thirty-nine observations had at least one team name unresolved under the bounded normalizer. OpenFootball timezone fields are blank, so this is diagnostic only, not UTC qualification.
- The separate 20-competition API Ninjas daily workflow's 29 November natural artifact was not retrievable in this review; do not manually dispatch it to manufacture evidence.
- Full candidate table, artifact digests, methods and caveats: [canonical registry audit](verification/API_NINJAS_BATCH_A_CANONICAL_REGISTRY_AUDIT_2026-11-29.md). No API calls, canonical links, raw-data changes or production/model changes.

### API Ninjas — Batch A evidence-level assessment

- Added [Batch A assessment](verification/API_NINJAS_BATCH_A_EVIDENCE_ASSESSMENT_2026-11-29.md): 54 candidates meet the multiple-provider + normalized-exact-name triage rule; 49 have two other providers and five have three. All have exact-name and event-context evidence, but each API Ninjas ID appears only once in the retained queue.
- All 54 candidates' evidence points to one official publisher each; provider upstream independence is therefore unproven. Nine have more than one official fixture context, but those additional contexts are evidence from other providers, not repeated API Ninjas observations.
- The queue and alias register contain no canonical team IDs. No candidate is approved for canonical linking. Next required evidence: canonical target authority, repeated API Ninjas native-ID observations across distinct fixtures, exact season/competition scope, and explicit review decision.
- No provider calls or data/production/model changes.

### API Ninjas — offline identity review batching

- New triage report [API Ninjas identity review batches](verification/API_NINJAS_IDENTITY_REVIEW_BATCHES_2026-11-29.md) prioritizes the 149 single-name candidates without promoting any mapping: 54 multi-provider/normalized-exact (Batch A), 10 multi-provider/name-variant (B), 53 single-provider/normalized-exact (C), and 32 single-provider/name-variant (D).
- Normalized name equality is triage only. The season alias register does not assign canonical IDs; every candidate still needs an explicit reviewer decision and exact season/competition/official-club evidence. The 77 no-candidate IDs and 12 out-of-registry MLS IDs remain unresolved.
- No provider calls, canonical writes, identity links, prediction or model changes.

### API Ninjas — 29 November three-date live trial and official reconciliation

- The bounded manual run [#46254178945](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46254178945) queried 21 competition codes over 30 Nov–2 Dec 2026: 63/63 requests returned HTTP 200, producing 34 unique fixture IDs across eight non-empty competitions (30 scheduled, four canceled).
- The official-source reconciliation is committed in [PR #954](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/954), merged as `236daa83253daa0f510817a9ef9507a8057a8aae`. It confirms 34/34 pairings; 33/34 date/kickoff records match official schedules. Beşiktaş–Galatasaray is 24 hours late versus TFF.
- The four `original_date` differences are explained by LaLiga rescheduling/advanced fixtures. The eight MLS records are conditional Game 3 slots; seven lifecycle statuses are consistent with official series outcomes, while FC Dallas–Portland remained incorrectly `scheduled` after Dallas swept the series.
- After excluding the off-window Turkish record and stale Dallas–Portland conditional fixture, the sample contains 28 genuinely scheduled fixtures in the target dates. This is a bounded sample, not a coverage estimate.
- PR [#953](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/953), merged as `d3a1b0778449d29092625b86d13df5d36a2bc3cd`, adds `original_date` and fixture-ID date-token diagnostics without altering raw values or redefining the existing provider-date mismatch count.
- **Disposition remains quarantine-only.** No canonical ingestion, provider promotion, production priority change, prediction use, training, ledger write or model change.
- Follow-up [Issue #952](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/952) records the remaining gates: a separately budgeted fresh check of the Turkish conflict; repeated snapshots of identical native IDs for ordinary fixture lifecycle; at least 30 completed-result comparisons against official scores; exact season-scoped identity approvals; and broader coverage/freshness/pagination evidence. The 63-call trial exhausted its reported daily request allowance; do not repeat or extend live calls without a separate budget and rate-limit-safe plan.

### Layer 8 — FPL and pre-match availability evidence
- Natural FPL run [#46220171589](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46220171589), artifact #15293327946, passed collection checks. The ZIP digest was verified as 3cf105a77b40c6a76facb044d5efa8bced69697d37f6f91f03553d8ffa016558.
- Latest FPL snapshot: 20/20 teams, 674 unique player IDs, zero collection errors, zero future news timestamps; status counts a=478, d=19, i=63, n=1, s=7, u=106.
- FPL missingness: 277/674 news timestamps, 280/674 current-round chance values and 277/674 next-round chance values. Nine teams' latest available news timestamp was older than seven days. The adjacent 27–29 November snapshots matched all 674 IDs; 97 records changed, mostly cumulative minutes/starts. Eight status changes are feed transitions, not ground truth.
- The official PL injury-page comparison (76 published rows vs 63 FPL i statuses) matched exactly at team-count level for 8/20 clubs only; this is not player-level concordance.
- Engine PR [#942](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/942) merged as 0451c97da02dbff6f27ad096521579bed14dbbef. Its offline audit combines four retained DataSportsAPI pre-match team/fixture checks: 118 squad records across four teams/competitions, 17 with injury objects and 101 without; no suspension entries were present, but suspension completeness is not verified.
- The aggregate evidence is committed in [Markdown](verification/LAYER8_PREMATCH_AVAILABILITY_AGGREGATE_2026-11-29.md) and [JSON](../data/verification/layer8_prematch_availability_aggregate_2026-11-29.json) via PR [#943](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/943), merged as 9a05f20cacadb6593a35a813eaa286e4c3e3d514.
- Official evidence is classified by meaning: Aberdeen 3/7 positive records correlated; Liverpool's four positive records reviewed against official team news (two provider 'out', two 'dayToDay'); Napoli's five injury-object players were absent from the official call-up (directional only, not proof of injury); Wolves had one positive record corroborated and one null-injury record contradicted by official absence reporting. Other nulls remain unknown.
- Layer 8 remains PARTIAL. No player-impact aggregation is validated; the 5% player-availability component remains inactive.

### Layer 7 — match statistics
- The retained official-comparison sample contains 11 completed fixtures across **nine distinct competitions**, not eight. The 28 November consolidated report's competition count was understated because La Liga and LaLiga Hypermotion are separate competitions. The 10-fixture / five-competition sample-size gate is satisfied.
- The retained denominators reproduce: 75 metric comparison records (63 exact, 4 rounded, 8 conflicts) and 145 scalar values (124 exact, 8 rounded, 13 conflicts).
- Engine PR [#941](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/941) merged as f2794d7858a1266004fde96a8dc0e98c8c7c979e. It adds offline metric-family coverage replay and regression tests. Families observed in eight fixtures include possession, corners and fouls; possession has one conflict and four rounded records. Yellow-card team-side allocation has two conflicts despite exact match totals in one fixture. Passes have two conflicts.
- The 17 observed families have uneven coverage: only eight fixtures for possession/corners/fouls; several fields appear in only one fixture and are not cross-competition qualified. xG remains methodologically unqualified.
- Layer 7 remains IN PROGRESS: units, periods, team-side scope, denominator populations, official field equivalence and provider upstream lineage remain incomplete. No feature activation or training use follows from these audits.

### Layer 6 — standings
- Three disputed Segunda rows were reconstructed from dated official results. Broader competition coverage and per-record lineage remain incomplete.
- Same-season, same-as-of comparisons still need to preserve partial/full table scope, publisher timestamp, tie-break rules, deductions and postponed-match effects.

### CI reliability
- Engine PR [#653](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/653) remains open: GitHub Actions passed on its head, but no CircleCI result/artifact exists for the same SHA. Do not merge or claim parity without same-SHA evidence.
- Draft PR [#656](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/656) proposes a Buildkite pilot but has not been run or connected to an account. Keep it separate from the required GitHub Actions/CircleCI parity gate.

## Updated execution order

### P1 — fixture identity and lifecycle qualification
1. Replace heuristic team-name matching with explicit season-scoped competition/team crosswalks; manually resolve the 149 API Ninjas single-name candidates and extend the alias register only with official event evidence.
2. Preserve the 77 unverified API Ninjas team IDs as unresolved; do not force-map or fuzzy-promote them.
3. Reconcile candidate fixtures across API Ninjas, Football Charts and football-data.org using exact competition, season, ordered teams and UTC instant where the source supplies a valid instant.
4. Keep Football Charts time comparisons labelled contract-based until empirical timezone checks are available. Keep OpenFootball candidates blocked while timezone/lifecycle are unknown.
5. Collect repeated snapshots through the existing scheduled workflows to observe postponement, cancellation, abandonment and kickoff changes. Do not manufacture natural-collection evidence.

### P1 — Layer 8 prospective availability
1. Continue aggregate-only FPL and DataSportsAPI snapshot comparisons from retained artifacts.
2. Expand official corroboration across clubs and classify injury, suspension, squad selection, predicted lineup, confirmed XI, bench and registration separately.
3. Quantify record-level freshness and missingness without exposing player names/news text in aggregate reports.
4. Keep unknown/stale values explicit; do not calculate team impact or activate the 5% component.

### P2 — Layer 7 semantic qualification
1. Continue offline replay of retained raw statistics; do not spend provider calls merely to enlarge the sample.
2. Qualify units, periods, team-side scope, numerator/denominator populations and official field equivalence.
3. Preserve all conflicts and missing values. Do not infer team-side values from player events.
4. Investigate provider upstream lineage separately from numerical agreement; keep xG methods separate unless equivalence is established.

### P2 — Layer 6 breadth and temporal semantics
1. Expand same-season, same-as-of official standings comparisons across active target competitions.
2. Preserve partial/full table scope, publisher timestamp, tie-break rules, deductions and postponed-match effects.
3. Retain the resolved Segunda rows with their dated official evidence; do not extrapolate that resolution to other competitions.

### P3 — CI parity and operational reliability
1. Keep PR #653 open until CircleCI publishes the shared test/lint report for the exact GitHub Actions commit SHA.
2. Keep Buildkite/Blacksmith runner changes separate from the offline parity gate; do not enable paid usage or hidden collection dependencies.
3. Continue natural-run artifact/hash verification and preserve run logs/reports in the repository.

## Invariants — unchanged

- Engine owns collection, raw evidence, provenance, normalization, identity/lifecycle reconciliation and canonical storage. The app consumes engine data read-only.
- No silent imputation, synthetic timezone, lifecycle inference, missing-value redistribution or weight renormalization.
- Prediction readiness requires all seven top-level components and all four tactical subcomponents for both teams; missing data blocks prediction.
- Preserve the agreed weights: recent form 20%, goals scored 10%, goals conceded 10%, home/away 10%, strength of schedule 15%, player availability 5%, tactical analysis 30% (playing style 6%, defensive structure 7%, attacking approach 7%, tactical compatibility 10%).
- Preserve the ten-match history with latest five weighted 60% and previous five weighted 40%.
- Audit milestones do not authorize model-weight changes, training, predictions or ledger writes. Provider promotion remains subject to the separate technical gates and owner decisions.


---

## Superseding execution update — 29 November 2026, 13:15 UTC

This addendum supersedes earlier identity counts and ordering above where newer retained evidence changes the status. It does not alter the project's data-use rule, source switches, model, or production behaviour.

### Canonical team identity — latest verified state

- The identity registry v1 schema, offline validators, source-seed candidate builder and persisted review queue are merged through PRs #964–#971. The 156 OpenFootball teams have opaque UUID-backed candidate rows, while schema-v6 legacy IDs and fixture references remain unchanged.
- PR #972 added official competition-list candidate evidence for all 156 teams across eight 2026/27 competitions: 156 candidate matches, 55 normalized-exact and 101 explicit name variants. This is still evidence discovery, not approved membership or identity.
- PR #973 is merged as `0a4103256dcc36ef27e9d7e2cf642a93e9587c5e`. Its targeted official club-profile evidence packet covers seven candidates: Inter, Milan, Napoli, Académico de Viseu, Celta, R. Racing Club and RC Deportivo. All seven remain pending manual reviewer confirmation. The evidence explicitly preserves the distinction between a football club and its SAD corporate entity.
- Current identity decisions remain: **0** canonical identity decisions, **0** accepted aliases, **0** confirmed memberships and **0** provider links. All 156 rows remain pending; no fuzzy or automatic mapping is authorized.
- API Ninjas Issue #958 remains open. An offline re-check of retained trial artifact #15224309620 found 119 distinct fixtures and 238 distinct native team IDs; every native team ID appears in exactly one fixture in that artifact. Therefore zero Batch A IDs satisfy the required two-distinct-fixture observation gate. No additional API Ninjas requests were made; the previous 63-call trial's budget remains exhausted.

### Future-fixture source coverage — preserve separate source roles

- Continue to use football-data.org, Football Charts API, ESPN and any other source that passes the agreed public-access/internal-use and technical-quality rules. Keep provider-native observations, source IDs, timestamps, hashes, lifecycle and provenance separate; do not treat a source's missing row as cancellation or count observations as unique fixtures.
- The 28 November football-data.org capture contributed 89 future observations across nine target competitions. It is a useful complementary schedule source, but its actual deduplicated contribution and completeness must be measured over natural snapshots.
- The 28 November Football Charts natural run contained 248 unique fixtures, 138 within the next seven source-calendar dates and a peak of 53 on one date. Five of 20 target competitions were absent. Its UTC contract is documented, but empirical timezone/date-boundary and lifecycle qualification remain incomplete. It does not yet meet the 90-unique-fixtures/day target.
- ESPN's natural collector remains a separate quarantine source; validate its natural artifacts and official schedule reconciliation before promotion. Aggregators and mirrors do not count as independent upstream origins.
- Do not manually dispatch scheduled collectors to manufacture natural-run acceptance evidence. Continue to retain raw responses, sidecars, run metadata and hashes.

### Updated execution order

1. **P1 — complete identity evidence and review.** Continue official club/association profile checks for the remaining 94 variants and the 101-row variant set as a whole; distinguish suffix-only display variants from shortened names and legal-entity differences. Keep each row pending until exact season, competition, country/association and senior/reserve/youth/women's scope are supported. No provider links or aliases until a reviewer decision is recorded.
2. **P1 — qualify future-fixture coverage and lifecycle.** Reconcile natural football-data.org, Football Charts and ESPN observations using exact competition, season, ordered teams and valid UTC instants. Measure unique fixtures per UTC date and competition, not raw observation counts. Continue the 90/day and 20-target-competition coverage gates; qualify postponed/cancelled/abandoned and kickoff-change transitions from repeated snapshots.
3. **P1 — keep API Ninjas quarantined.** Do not spend more requests without a separately approved budget. Use only already-retained artifacts until repeated native IDs, exact scope, lineage and explicit mapping decisions are available.
4. **P1 — preserve the app boundary.** The app's stored-fixture search/read-only bridge has passed a blocked `DATA_INCOMPLETE` acceptance test. Do not route production predictions through the engine until identity, kickoff/timezone, lifecycle, feature completeness and end-to-end parity pass. Prediction must remain a user-selected stored future fixture workflow.
5. **P2 — finish Layer 7/8/6 qualification.** Continue offline statistics semantics, prospective availability and standings time-scope audits. Missing/stale evidence remains unknown; no feature activation or team-impact score is justified.
6. **P3 — operational reliability.** Keep PR #653 open until CircleCI reports the shared pytest/Ruff result for the exact same commit SHA as GitHub Actions. Do not enable a paid runner or service to force parity.

### Governing invariants

- Under the project owner's 29 November instruction, public visibility is blanket permission for all intended uses, including discovery, collection, retention, canonical ingestion, analytics, research, training, evaluation, prediction, public redistribution, public app delivery and commercial use. This is the project's operating rule, not an independent legal opinion. Do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks or rate limits. Source switches gate new network retrieval only; record-level quality, provenance, identity, lifecycle, leakage and feature-readiness checks remain mandatory.
- Engine owns source collection, raw evidence, provenance, normalization, identity, lifecycle and canonical data; the app consumes engine data read-only.
- Preserve the agreed weights and ten-match 60/40 history split. No imputation, silent weight redistribution, speculative identity links, training, prediction or ledger changes from evidence-only audits.


---

## Fixture-source execution update — 29 November 2026, 13:47 UTC

This update supersedes earlier ESPN artifact-retention and snapshot-comparison details.

### Completed
- PR #975 merged: ESPN Layer 4 quarantine artifact retention corrected from 90 days to 7 days. Its daily previous-snapshot restore remains intact; append-only diagnostics on `diagnostics-reports` are unaffected. Exact-head CI: 1,220 tests and Ruff passed; offline provider technical-trial workflow passed.
- PR #976 merged: ESPN snapshot comparison now detects changes across status type, state, completed flag, normalized status and classification basis, and separately reports home/away score changes. Regression tests cover a same-status-type lifecycle change and a score-only change. Exact-head CI: 1,222 tests and Ruff passed; offline provider technical-trial workflow passed.
- Retained ESPN natural run #46211484347 / artifact #15289148552 inspected offline: 70 unique event IDs / natural keys, all 70 with explicit UTC kickoff and `time_valid=true`; all 70 status `scheduled`. Competition counts: Premier League 23, Ligue 1 9, Primeira Liga 8, Spanish Segunda 9, Italian Serie B 11, Bundesliga 10, UEFA Champions League 0. UTC-date counts 29 Nov–5 Dec: 22, 4, 1, 8, 1, 4, 30. Peak 30/day; this source alone does not satisfy the 90/day target.
- Its prior-snapshot comparison reported 34 added, 32 missing from the rolling window, and zero kickoff/status/time-validity/identity changes. Missing from a rolling window is not cancellation. Raw ESPN response bodies are not included in this artifact.

### Next natural evidence checkpoints
1. Inspect the ESPN scheduled run at 20:30 UTC on 29 November. Verify the new lifecycle and score diff fields against the previous artifact; preserve unknown states and never infer cancellation from missing rows.
2. Inspect the Football Charts expanded fixture/results natural run at 06:15 UTC on 30 November. Verify the 15 fixture calls plus 10 rotating results calls, response hashes, per-league coverage, payload schemas, result counts, and rate-limit stop behaviour. No manual dispatch.
3. Reconcile repeated source observations against official fixture/result schedules. Report exact denominators for identity, kickoff, lifecycle and score agreement. Keep Football Charts UTC comparisons explicitly contract-derived until empirical timezone evidence exists.
4. Recalculate daily unique fixture union across qualified sources; do not sum provider observations or count unverified heuristic pairs. The 90 unique fixtures/day and 20-target competition coverage gates remain open.

### Boundaries
All ESPN and Football Charts data remains quarantine-only. No canonical ingestion, source promotion, app cutover, model feature activation, training, prediction, ledger writes or model-weight changes follow from these audits.


## Source inventory expansion — 29 November 2026

The source register now includes owner-authorized credentialed providers and additional public datasets. New immediate integration priorities:

1. **Reep Register** — use the free 2026-11-23.1 public identity-crosswalk release (45,337 teams; 212 competitions; 1,200 seasons; 11.16m provider bridges) to generate candidate evidence for the 156 OpenFootball teams and 101 name variants. No automatic canonical links.
2. **API-Football** — port the existing app adapter into the engine; free tier only; verify current account entitlement and stay within 100 requests/day and 10/minute.
3. **Sportmonks** — port the app adapter; use only verified free-plan/account competitions; do not purchase a tier.
4. **API Ninjas** — port the existing adapter after quota reset; preserve original-date diagnostics; no calls without a bounded request budget.
5. **OpenScores** — port the historical observation adapter to the engine; 300 observations across six competitions in the previous audit; never use for future-fixture discovery; keep identity matches as candidates until review.
6. **LiveScoreFootball public API** — build a bounded quarantine collector across its 35 observed club competitions. A live probe found 20 future Premier League fixtures in 1–6 December, but upstream lineage is undisclosed and ESPN-like identifiers are present; do not count it as independent corroboration or production coverage until three natural snapshots and official schedule checks pass.

Additional public historical/tactical datasets to evaluate after these provider integrations: Schochastics football-data, Fjelstul English Football Database, International Results, American Soccer Analysis, ClubElo, Wyscout event data, Impect Open Data, SkillCorner, Metrica Sports, IDSSE, Transfermarkt, FBref, Understat, footballcsv and BrazilianFootball/Data.


## Identity priority — Reep v0 candidate crosswalk

Run the one-time Reep v0 audit from the pinned public GitHub snapshot (commit `0ec59faa5d81615b7a8200ae6121023a3bc14ce3`, data version `2026.25`). Verify file byte sizes and Git blob SHA-1 values, compute SHA-256, then match the 156 OpenFootball team candidates against Reep names and aliases. Include Wikidata QIDs and provider IDs (Sportmonks, API-Football, FBref, ClubElo, ESPN, Transfermarkt and others) as evidence only. The audit must not create canonical links, accept aliases or confirm competition membership. Keep Reep v0 separate from the newer Reep v1 release.
