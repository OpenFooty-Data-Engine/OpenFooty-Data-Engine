# OpenLigaDB qualification and adapter status

## Scope decision

On 2026-11-17 the project owner explicitly authorized expansion from website-only collection to documented public APIs that require no API key, subscription or payment. OpenLigaDB is the first API adapter. It is permitted to collect provider-native observations, but those observations remain quarantined from canonical fixtures/results and the prediction pipeline.

## Live catalogue evidence

The corrected probe in GitHub Actions run `44053171617` parsed all four documented lower-camel-case catalogue fields for all 88 returned catalogue rows and found 88 distinct shortcuts. Of the seven configured target shortcuts, the 2026 catalogue contained:
- Premier League (`pl`): 380 matches, 100 finished flags/result rows, 280 future fixtures with explicit UTC kickoffs.
- La Liga (`la1`): 380 matches, 109 finished flags/result rows, 261 future fixtures with explicit UTC kickoffs.
- Bundesliga (`bl1`): 306 matches, 81 finished flags/result rows, 225 future fixtures with explicit UTC kickoffs.
- Serie A (`it1`), Ligue 1 (`fr1`), Eredivisie (`nl1`) and Primeira Liga (`pt1`) were absent from that catalogue response.

These are provider-returned counts, not independently verified fixture or score counts.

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
