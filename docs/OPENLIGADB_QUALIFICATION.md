# OpenLigaDB qualification and adapter status

> **Superseding project policy — 24 November 2026:** Public accessibility = blanket permission for private collection, retention, analysis, model training, evaluation and prediction. Earlier statements in this historical report saying training or prediction was not authorized are superseded. `probe_only`, `quarantined`, and `unverified` are descriptive data-quality/storage labels, not permission holds. Use the retained observations privately; assess identity, score, kickoff and result semantics at record/feature level. The adapter's quarantine storage path does not block private model use.


## Scope decision

OpenLigaDB is a documented public API. Under the 24 November 2026 project rule, public accessibility grants blanket permission for private collection, retention, analysis, training, evaluation and prediction. The adapter writes raw observations to a quarantine store for provenance; that storage boundary is not a private model-use restriction. Data-quality findings below remain relevant and must be represented at record/feature level.

## Live catalogue evidence

The corrected probe in GitHub Actions run `44053171617` parsed all four documented lower-camel-case catalogue fields for all 88 returned catalogue rows and found 88 distinct shortcuts. Of the seven configured target shortcuts, the 2026 catalogue contained:
- Premier League (`pl`): 380 matches, 100 finished flags/result rows, 280 future-kickoff candidates with explicit UTC kickoffs (not confirmed scheduled statuses).
- La Liga (`la1`): 380 matches, 109 finished flags/result rows, 261 future-kickoff candidates with explicit UTC kickoffs (not confirmed scheduled statuses).
- Bundesliga (`bl1`): 306 matches, 81 finished flags/result rows, 225 future-kickoff candidates with explicit UTC kickoffs (not confirmed scheduled statuses).
- Serie A (`it1`), Ligue 1 (`fr1`), Eredivisie (`nl1`) and Primeira Liga (`pt1`) were absent from that catalogue response.

These are provider-returned counts, not independently verified fixture or score counts.

## First combined collection run — 2026-11-17

The combined workflow completed successfully on `main` in [Actions run 44060793385](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44060793385), triggered by `workflow_dispatch`. Both `openfooty collect-openfootball` and `openfooty collect-openligadb` completed, followed by the artifact upload.

Artifact `openfooty-csv-44060793385` (ID `14316714630`) was downloaded and inspected. It contains eight CSV datasets and two JSON reports. OpenLigaDB contributed 1,066 provider-native observations: 380 Premier League, 380 La Liga and 306 Bundesliga rows. Of these, 100, 109 and 81 respectively contain result objects. All 290 result-bearing rows preserve per-match `HalfTime` and `After90Minutes` kinds. No compound-key duplicates, missing match IDs/kickoffs/team IDs/team names, or malformed result JSON were found. These are structural findings only; all rows remain unverified and `prediction_ready=false`.

The first run had the expected cache miss and successfully saved cache key `openligadb-state-44060793385` at 10:01:00 UTC. M1's first execution, artifact delivery and cache save are verified; a second run is still required to prove cache restoration, unchanged-marker skip behavior and persistence of all existing observations.

Full artifact evidence and OpenFootball freshness metrics are recorded in [docs/COMBINED_COLLECTION_AUDIT_2026-11-17.md](COMBINED_COLLECTION_AUDIT_2026-11-17.md).

## Full La Liga roster audit — 2026-11-17

A full-roster inspection of the 380 OpenLigaDB `la1` rows supersedes the earlier ten-row sample as the main qualification finding. OpenLigaDB reports 20 distinct clubs, but only 16 correspond to the official LALIGA EA SPORTS 2026/27 roster after common alias normalization.

Four non-La-Liga clubs appear in the provider roster: AFC Ajax, AZ Alkmaar, Excelsior Rotterdam and SC Cambuur. Four official clubs are absent: Athletic Club, Atlético de Madrid, CA Osasuna and FC Barcelona. Each foreign club appears in 38 provider fixtures; 140 of the 380 `la1` rows involve at least one of these foreign clubs (including 12 foreign-vs-foreign fixtures).

Official roster: https://www.laliga.com/en-US/laliga-easports/clubs  
Official calendar: https://www.laliga.com/calendar-2026-2027/laliga-easports

This confirms a competition/team-identity failure, not a club-name formatting issue. The earlier first-ten sample alignment (8/10 for La Liga) is not representative and must not be used as broad qualification evidence. Private model use is permitted. Preserve the original observations and represent the La Liga identity conflict explicitly; do not silently treat the 140 out-of-roster rows as confirmed La Liga fixtures or derive standings from unverified pairings.

## Premier League and Bundesliga roster checks — 2026-11-17

Alias-normalized roster comparison against official 2026/27 league club lists found:
- Premier League: 20/20 provider clubs align with the official list (https://www.premierleague.com/en/news/4365156).
- Bundesliga: 18/18 provider clubs align with the official list (https://www.bundesliga.com/en/bundesliga/clubs).

These checks establish roster-level correspondence only. They do not independently validate fixture pairings, kickoff instants, finished flags or result scores. The La Liga roster contamination documented above remains a hard source qualification failure.

## Historical first-ten fixture sample — superseded by full-roster audit

The qualification artifact from Actions run `44053171617` contains ten sample match records for each available target competition. These were compared with the OpenFootball live-source smoke artifact from run `44070147138`, using the UTC date and ordered home/away identities after normalizing common club-name variants:

| Competition | Sample rows aligned |
|---|---:|
| Premier League | 10/10 |
| La Liga | 8/10 |
| Bundesliga | 10/10 |

This narrow first-ten sample is retained only as historical evidence. It is superseded by the full 380-row La Liga roster audit above and must not be used to qualify the source. This is a small, first-record sample rather than a random or exhaustive audit. OpenFootball is itself only `parser_tested`, not an established ground truth, so the comparison is a discrepancy detector rather than proof that every matching row is correct.

Two La Liga sample records disagree with the official league schedule:

- OpenLigaDB match `85341` reports AZ Alkmaar vs FC Malaga on 2026-08-19. The official La Liga Matchday 1 record lists Atlético de Madrid vs Málaga CF on that date: https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-1
- OpenLigaDB match `85347` reports AFC Ajax vs FC Sevilla on 2026-08-22. The official La Liga Matchday 2 record lists Athletic Club vs Sevilla FC: https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-2

These are fixture/team-identity discrepancies, not merely club-name formatting differences. The qualification artifact does not include the sample matches' score values, so this comparison does not validate any OpenLigaDB result score.

Decision: `probe_only` is descriptive qualification metadata, not a private-use permission hold. Keep all provider observations quarantined. Resolve the two discrepancies and expand fixture, kickoff, and score reconciliation before considering any canonical mapping or promotion.

## Adapter operation

Run from the repository root:

```bash
openfooty collect-openligadb
```

The adapter:
1. Reads the documented 2026 season catalogue.
2. Reads the global result-type catalogue as semantic reference data.
3. Retrieves each available target league's group list.
4. Polls `getlastchangedate` for each group and fetches the full season payload only when a change is detected (or `--force` is supplied).
5. Uses staggered requests and bounded exponential backoff, with a descriptive User-Agent.
6. Upserts provider-native match observations to `provider_match_observations.csv` using the source ID, league shortcut, season and provider match ID.
7. Persists change-marker state in `data/cache/openligadb_state.json`.

The change-marker cache and observation CSV must both be persisted between scheduled runs. If either is missing, the adapter deliberately performs a fresh collection. Routine polling is intentionally limited to the current group; the weekly qualification probe performs the broader season review.

## Result semantics — mandatory before score reconciliation

OpenLigaDB announced the additive `resultTypeKind` field on 2026-08-10. Do not infer score meaning from `resultTypeID` alone: the provider explicitly documents that a per-match `resultTypeKind` can differ from the legacy numeric ID or its global catalogue entry.

The semantic kinds are:

- `HalfTime`: half-time score.
- `After90Minutes`: regulation-time score; use this for league tables and 90-minute match outcomes.
- `AfterExtraTime`: score after extra time.
- `AfterPenalties`: penalty-shootout score; use it for progression/winner questions, not as a replacement for the 90-minute score.
- `Unknown` or a missing kind: unresolved; do not guess from the numeric ID or silently substitute another result slot.

For a knockout match, preserve each result slot separately. If the `After90Minutes` value is absent or unknown, leave the regulation-time score unresolved. A highest `resultOrderID` can describe the final progression outcome, but it is not a substitute for the 90-minute score.

The current adapter already retains the complete per-match `matchResults` JSON and the global `/getresulttypes` catalogue in `provider_match_observations.csv`. It does not select or promote a score. A regression test now ensures that a per-match `After90Minutes` kind is preserved even when the legacy numeric catalogue labels that ID `Unknown`. All observations remain unverified pending independent reconciliation.

Provider reference: https://github.com/OpenLigaDB/OpenLigaDB-Samples/discussions/136

## Quarantine and non-promotion rules

- No canonical team IDs or fixture IDs are created.
- No rows are written to canonical `fixtures.csv` or `results.csv`.
- Raw `matchResults` JSON and result-type IDs are retained, with the result-type catalogue, for audit and later reconciliation.
- Every row has `result_verification_status=unverified`.
- No OpenLigaDB observation may feed derived standings, team performance, model training, or predictions at this stage.
- Team names, logos and crests must not be treated as licensed brand assets.

## Provider terms and licence

- API terms: https://www.openligadb.de/en/terms-of-use
- Data licence: https://www.openligadb.de/en/license
- API documentation: https://api.openligadb.de/index.html
- API access is currently free without registration or an API key.
- Poll change markers, cache responses, stagger requests, use a descriptive User-Agent and exponential backoff for HTTP 429/5xx.
- During live matches, the provider asks for no more than one request every 30–60 seconds per league; outside live matches, only a few requests per day are usually enough.
- Public attribution is mandatory. Redistribution of a modified database invokes ODbL 1.0 share-alike obligations.

The provider states that its data is entered and maintained by registered users without editorial review and carries no accuracy, completeness or timeliness warranty.

## Remaining acceptance gates

1. Pass adapter unit tests and the full project CI.
2. Run the live collection and retain the CSV/report artifact.
3. Reconcile representative provider-native teams, fixtures and kickoff instants against an independent permitted source.
4. Reconcile full-time score semantics using the documented result-type catalogue and an independent permitted reference.
5. Repeat collections on separate days to measure freshness, missing results and correction behaviour.
6. Only after those gates pass, propose a separate promotion/mapping PR. No automatic promotion is allowed.

A structurally valid API response is not proof of data correctness. Until the gates pass, OpenLigaDB is a quarantined observation source, not a validated or prediction-ready source.


## Additional official score spot-check — 2026-11-17

A read-only review of the repeat-collection artifact selected five completed Premier League matches and five completed Bundesliga matches at approximately even chronological intervals. Each score was extracted only from the per-match `After90Minutes` result kind and compared with official club/league match reports.

- Premier League: 5/5 additional scores agreed.
- Bundesliga: 5/5 additional scores agreed.
- Detailed provider-native match IDs, kickoff timestamps, scores, official references, and methodology: [OPENLIGADB_OFFICIAL_SCORE_SPOTCHECK_2026-11-17.md](OPENLIGADB_OFFICIAL_SCORE_SPOTCHECK_2026-11-17.md).
- This is a small systematic spot-check, not a random sample or full-season validation. It does not establish all fixture pairings, kickoff instants, source freshness, or correction reliability.
- The previously documented AFC Bournemouth vs Brentford conflict (OpenLigaDB 2-1 vs official 2-2) remains unresolved and must retain its source-specific conflict annotation. The ten additional agreements do not erase that conflict.

Decision unchanged: OpenLigaDB remains `probe_only`; all observations stay quarantined. Private training and prediction are permitted by project policy. This score spot-check does not validate all rows or establish dataset-wide accuracy; preserve conflicts and evaluate the relevant score feature at row level.


## Full contaminated-row provenance comparison — 2026-11-17

A read-only GitHub Actions audit compared every one of the 140 out-of-roster La Liga observations in the retained 2026-11-17 collection artifact against both a fresh `/getmatchdata/la1/2026` response and the documented `/getmatchdata/{matchId}` endpoint.

Baseline:
- Workflow run: 44079406971
- Artifact: `openfooty-csv-44079406971`, ID 14327160033
- Artifact SHA-256: `594111b12c840ed49a31a3a12b00321de94243a8d5f0334047431da8ce901b78`

Findings:
- The fresh season response returned 380 rows and 380 unique match IDs under the same `la1` / league ID 4936 / 2026 identity.
- All 140 contaminated rows were retrievable through the individual-match endpoint.
- **140/140** matched the retained CSV on the compared core fields: league identity, match ID, UTC kickoff, finished flag, team IDs/names, result JSON and last-update time.
- The fresh season and single-match endpoints agreed on those core fields for **140/140** records.
- The original retained CSV's raw record hash matched neither fresh endpoint for any of the 140 rows. The CSV does not retain the full original raw JSON, so the fields responsible for these baseline hash differences cannot be identified from the retained artifact.
- Fresh season and single-match full raw payload hashes agreed for **139/140** records in the initial comparison.
- Match **85382** was the sole full-payload hash discrepancy. The initial recursive comparison reported differences at positional paths `goals[1]` and `goals[2]`; a subsequent repeated audit established that the same three goal records and their fields were present in both endpoints, but in a different array order. See the follow-up below.

Interpretation:
The same out-of-roster fixture identities are present in both provider-native endpoints and match the persisted CSV's compared fields. This supports a provider-response contamination diagnosis rather than a CSV parser/upsert transformation. It does not identify how the records entered OpenLigaDB's database. The apparent match 85382 event discrepancy was later resolved as array ordering, not differing goal-event content.

The full match-level evidence, raw hashes, projections, differing JSON paths and safety flags are in Actions artifact [`openligadb-laliga-contamination-provenance-44140706673`](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44141785002/artifacts/14355166916).

No source rows were modified, filtered, mapped or promoted. All 380 La Liga observations retain their original `result_verification_status=unverified`. Private training and prediction remain permitted; the unresolved 140 identities and other missing fields must be carried as explicit uncertainty rather than silently treated as verified facts.


### Successful refined provenance rerun — 2026-11-17

The summary-key regression in the first refined workflow run was corrected in PR #75. The full 140-match probe then completed successfully in Actions run #3 (run ID 44141785002), with all 140 per-match requests completed and the report artifact uploaded (artifact ID 14355166916). The findings remained unchanged for the initial comparison: 140/140 core-field agreement, 0/140 baseline raw-hash matches, 139/140 fresh full-payload hash matches, and one positional goal-array discrepancy on match 85382. The subsequent repeated audit below clarifies that this was only ordering.


### Follow-up — repeated match 85382 endpoint audit (2026-11-17)

Actions run [#44155045595](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44155045595), artifact [#14360133868](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44155045595/artifacts/14360133868), repeated the season and individual-match endpoint comparison three times, with 60 seconds between each request. All six requests returned HTTP 200.

Both endpoints returned the same three goal records, with identical fields when matched by stable `goalID`. Only array order differed:
- Season endpoint: `148052, 148054, 148053`
- Individual-match endpoint: `148052, 148053, 148054`

Therefore the original positional JSON diff was misleading: no goal-event content mismatch was found. Exact raw JSON equality remains false because the arrays are ordered differently. The follow-up is read-only and does not validate the match's La Liga competition assignment or independently verify its 0-3 score. Compare goal events by `goalID`, not array index.

The 140 fixture observations remain a separate competition-identity contamination finding; all 380 La Liga observations remain quarantined and unverified.


## Expanded collection target set — 2026-11-20

The adapter's recurring collection target list now matches the 12 target shortcuts used by the qualification probe. The latest catalogue evidence identifies eight present target competitions: Premier League (`pl`), La Liga (`la1`), Bundesliga (`bl1`), 2. Bundesliga (`bl2`), Champions League (`ucl`), Europa League (`uel2026`), Conference League (`uecl2026`) and World Cup 2026 (`wm26`). The four domestic shortcuts `it1`, `fr1`, `nl1` and `pt1` remain configured targets but are reported as absent when the provider catalogue does not contain them.

The collector now reports configured, catalogue-present and catalogue-missing shortcuts separately. It retrieves full-season provider-native match payloads for every present target when the current-group change marker changes (or `--force` is used), preserving all result slots and source IDs in the quarantined observation dataset. This is an expansion of observation coverage, not a data-quality or rights promotion.

Known data-quality conflicts remain unresolved: La Liga roster contamination, UEFA duplicate/conflicting result rows, and World Cup `Unknown` result semantics. Private model use is permitted; preserve these conflicts and represent unknown values explicitly. OpenLigaDB does not supply detailed possession, shooting, passing, defensive or player datasets. OpenLigaDB's documented API does not provide the detailed possession, shooting, passing, defensive or player datasets; those categories must be supplied by other eligible sources.


## Fixture status semantics — corrected 2026-11-23

The observed OpenLigaDB match payload exposes `matchIsFinished` as a boolean, but the inspected payload does not expose a separate status field that distinguishes scheduled, postponed, cancelled or live matches. The normalizer therefore now applies only these defensible states:

- `matchIsFinished=true` → `status=completed`.
- `matchIsFinished=false` → `status=unknown`; it is not inferred to mean scheduled.
- `future_kickoff_candidate=true` is a separate observation only when the timezone-aware UTC kickoff is later than the collection timestamp and `matchIsFinished=false`. It is a candidate for upcoming review, not a confirmed scheduled status.

The prior normalizer incorrectly labelled every unfinished match as `scheduled`. The 23 November retained artifacts therefore contain a derived status label, not a provider-supplied schedule status. The historical artifacts are preserved unchanged; future artifacts use the corrected semantics. This leaves postponed/cancelled/live identification unresolved and keeps the Layer 4 status acceptance gate open.


## Latest 140-row identity reconciliation — 2026-11-24

The [24 November machine-readable audit](../diagnostics/openligadb_laliga_140_identity_reconciliation_2026-11-24.json) and [human-readable report](OPENLIGADB_LALIGA_140_IDENTITY_RECONCILIATION_2026-11-24.md) compare all 140 out-of-roster rows against the KNVB 2026/27 programme and official LALIGA match centre. Findings: 127 ordered pairings are absent from the KNVB programme, 11 pairings have source dates outside the published official date/date-window evidence, one row (85670) is a provisional date-window candidate, and event 85382 is a wrong-opponent La Liga fixture identity. The earlier 85382 goal-array difference is resolved as ordering only. The current OpenLigaDB season endpoint returned an empty array and the individual 85382 endpoint returned 404 on 24 November; the reason is unknown. Raw observations remain unchanged. Private model use is permitted under the blanket public-access rule; row/feature uncertainty must be preserved.
