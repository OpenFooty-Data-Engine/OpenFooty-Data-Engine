# Manual source switches and model-readiness gates

OpenFooty has one central control file: `config/source_controls.json`.

The registry has a repository-wide `global.enabled` master switch plus an independent `enabled` switch for every candidate source. The global switch blocks every configured source when OFF; when ON, each individual switch and operation allowlist still applies. Under the project-owner policy, publicly accessible data may be used for private model training and prediction. These switches and allowlists are operational controls; they do not establish data quality, provenance completeness or model readiness.

## Commands

Show all switches and operation gates:

```bash
openfooty source-status
```

Toggle the global master switch (OFF blocks every source; ON restores only individually enabled sources):

```bash
openfooty source-switch all-sources off
openfooty source-switch all-sources on
```

Turn one source off or on:

```bash
openfooty source-switch 11footy off
openfooty source-switch 11footy on
openfooty source-switch openligadb off
openfooty source-switch openligadb on
```

Check a permitted operation:

```bash
openfooty source-check openfootapi qualification
openfooty source-check statsbomb noncommercial_research
```

`all-sources` toggles only the global master switch; it does not rewrite individual source flags. Turning the global switch back ON therefore does not reactivate a source whose individual switch is OFF. The switch command edits `config/source_controls.json` in the current checkout. Commit and push that file for the same setting to govern GitHub Actions. The command does not silently commit or push changes.

## Initial controls

| Source | Initial switch | Permitted operation |
|---|---:|---|
| 11footy | ON | Qualification only |
| OpenLigaDB | ON | Qualification and quarantine collection only |
| ESPN | ON | Qualification and competition-scoped quarantine collection; private model use after readiness checks and explicit operation enablement |
| OpenFootball | ON | Current-season collection and separate quarantine collection |
| openplay | ON | Qualification only |
| StatsBomb | ON | Qualification and non-commercial research within its terms |
| Football-Data.co.uk | ON | Qualification and permission follow-up; private model use after readiness checks |
| open-matchday | ON | Qualification and quarantine collection only |
| worldcup26.ir | ON | Qualification only |
| OpenFootAPI | ON | Public-demo qualification only |
| SportsAPI Pro | OFF | No operations; user no-contact instruction |
| UEFA | ON | First-party UCL/UECL qualification only |
| Voetbal in België | ON | Quarantine fixture collection only |


ON means the source may perform only the listed operation. Private training/prediction is permitted by the project policy, but it remains disabled until the operation is explicitly allowlisted and its per-source model_readiness flag is true after the Model Data Readiness Gate passes.

## Safety behaviour

- OFF blocks all operations for that source, including scheduled qualification jobs.
- ON does not bypass the `allowed_operations` list.
- Rights/provenance status is displayed with each switch.
- OpenLigaDB records remain provider-native and quarantined; existing competition and match-level holds remain in force.
- 11footy remains qualification-only until release integrity, signer identity and layer provenance are verified; the project policy permits model use, but the dataset is not yet model-ready.
- OpenFootAPI remains public-demo qualification-only until live payloads and each underlying provider's terms are verified.
- Football-Data.co.uk remains subject to conservative public-access request limits; private model use is permitted by project policy once data quality passes and training/prediction operations are enabled.
- open-matchday remains an aggregator, not an independent upstream source; under the project-owner public-accessibility rule it is enabled for quarantine collection only.
- openplay and worldcup26 remain qualification-only until their upstream lineage and data-quality evidence are sufficient; public-access policy permission does not make an unverified payload model-ready.
- StatsBomb observations retain their dataset-specific provenance and attribution metadata; private model training/prediction is permitted by project policy after model-readiness checks.
- OpenFootball's existing collection is separate and is not controlled by these eight candidate-source switches.

## Candidate source qualification

Run bounded, read-only qualification probes for the new remote candidates:

```bash
openfooty qualify-candidate-source statsbomb
openfooty qualify-candidate-source openplay
openfooty qualify-candidate-source open-matchday
openfooty qualify-candidate-source worldcup26
openfooty qualify-candidate-source uefa
```

The manual Actions workflow `Qualify candidate football source` runs the same gated probes and stores reports as artifacts. A bounded live smoke workflow also exercises these four sources after relevant changes. These probes save raw response hashes and small samples only; reports count every attempted provider request in `provider_requests_attempted` (not requests confirmed received). They do not import complete datasets or mark any competition prediction-ready.

Football-Data.co.uk is deliberately local-file-only until its download and model-use permissions are resolved:

```bash
openfooty qualify-candidate-source football-data-co-uk --local-csv /path/to/league.csv
```

This checks CSV readability and row/column structure only; it does not fetch data or establish model readiness. Public-access policy permits private model use, but the data must pass the Model Data Readiness Gate and the training/prediction operation must be explicitly enabled.

## Extending the controls

Before connecting another adapter or workflow, it must call `require_source_operation(source_id, operation)` or the equivalent `operation_is_allowed` check before making network requests or writing data. A source must not be enabled for a broader operation merely because its switch is ON. Update the allowed operations when the corresponding operational and data-quality readiness checks are evidenced; a separate rights memo is not required solely for private model training or prediction under the project policy.


## Execution-path integration status — 2026-11-19

The central switch registry is implemented, but an ON/OFF setting is not the same as a completed adapter. Current wiring:

| Source | Wired execution path | Current scope |
|---|---|---|
| 11footy | Runtime-gated Python release downloader/metadata fetcher used by the workflow | Qualification only; every HTTP request checks global/source/operation gates |
| OpenLigaDB | Collection/reconciliation CLI and read-only qualification probe | Quarantined observations and reconciliation only |
| ESPN | `src/openfooty/adapters/espn.py` and manual quarantine workflow | Three independently checked competition feeds; model use is permitted by policy but remains disabled pending model-readiness checks |
| OpenFootAPI | Public-demo qualification probe | Public-demo qualification only |
| openplay | Bounded read-only README/data-dictionary qualification probe | Qualification metadata only; not a complete data adapter |
| StatsBomb | Bounded read-only competitions catalogue probe | Qualification metadata only; event/lineup data adapter not yet implemented |
| Football-Data.co.uk | Local user-supplied CSV structural audit; no network downloader | Qualification only; private model use permitted by policy after data-readiness checks; automated retrieval remains conservatively controlled |
| open-matchday | Bounded league-index and Premier League fixture-sample probe | Small sample only; no bulk league adapter |
| worldcup26.ir | Bounded fixtures and standings JSON endpoint probe | Qualification sample only; no canonical ingestion |

The scheduled Collect Football Data workflow continues to run the separate OpenFootball collector. OpenFootball is not one of the eight candidate-source switches. Its existing behaviour is not disabled by changing one of these eight settings.

A source OFF must prevent new network retrieval through every applicable adapter/workflow. Offline audits of already archived evidence may remain available. As each adapter is added, its first network call and every write path must be guarded by require_source_operation or operation_is_allowed, with tests proving that OFF causes zero requests and no data writes.

The manual GitHub Actions workflow updates only the selected source's enabled field. It does not modify allowed_operations, source provenance or verification state.


The P0 runtime boundaries have been tested at the request-gating/qualification layer. The latest bounded run (2026-11-20, Actions run 44732005430) returned HTTP 200 for StatsBomb (80 catalogue records) and open-matchday (280 fixture rows); openplay returned HTTP 404 on both attempted raw URLs; worldcup26 returned HTTP 500 on both fixtures and standings endpoints. These are endpoint observations, not data-quality or model-readiness approvals. OFF/no-call and ON/mock-call tests cover all four new remote probes and 11footy's release downloader/metadata requests. The Football-Data.co.uk local audit sends zero network requests. Full source-specific collection, normalization, lineage, freshness and prediction-readiness remain subsequent milestones and are not claimed complete.


## Project-owner operating decision — full use within switch scope (2026-11-21)

The project owner has confirmed that the absence of a separate legal-review memo must not, by itself, block technical progress or use of an enabled source. When the global switch and the individual source switch are ON, and the requested operation is explicitly present in `allowed_operations`, use the source to the full supported capacity of that operation. Do not arbitrarily reduce a permitted qualification run to a small sample solely because a separate legal-review milestone has not been completed.

The operational controls remain mandatory:

- Global switch OFF or individual source switch OFF means zero provider requests for that source.
- ON permits only the operations explicitly listed in `allowed_operations`; it does not silently add collection, ingestion, training or prediction.
- Every network request and data-write path must enforce the corresponding operation gate.
- Technical data-quality, identity, conflict and lineage checks still govern whether observations can be promoted into canonical datasets or used for prediction. These are engineering controls, not a separate legal-review milestone.
- Unknown upstream lineage must remain labelled unknown; full source use does not justify claiming independent corroboration.

**Current SportsAPI Pro configuration:** global switch ON, source switch ON, and `qualification` is the only configured operation. The full 27-page qualification capture was used for Layer 9; this did not change the operation allowlist or authorize canonical ingestion/model use.


## SportsAPI Pro full-pagination schedule budget — 2026-11-21

The project-owner decision to use an enabled source to the full supported capacity of its allowed operation is now applied to the recurring qualification freshness monitor.

- The 06:00 and 18:00 UTC captures use full schedule pagination, not the six-page sampled mode.
- The qualification command's page cap is 30; the current full schedule contains 27 pages and the full qualification capture used 30 provider requests.
- A runtime validation step rejects a run if request accounting or the maximum page limit exceeds 30.
- Two scheduled captures therefore use at most 60 of the account's 100 requests/day, leaving 40 requests/day of headroom.
- Global and individual SportsAPI Pro switches are checked before any provider request. OFF still means zero requests.
- The operation allowlist remains `qualification` only. This change does not authorize canonical collection, ingestion, training or prediction.


## UEFA first-party source — 2026-11-21

The `uefa` switch gates bounded read-only probes against UEFA's own match API for the 2026/27 Champions League and Conference League. Live samples returned stable match IDs, FAME team identifiers, competition IDs, UTC kickoff values and status fields. The Europa League test endpoint returned an empty array and is not included in the current coverage claim.

The source is first-party and suitable for official fixture reconciliation, but independence from SportsAPI Pro's undisclosed upstream is not yet proven. The current switch therefore permits qualification only. Full pagination, repeated freshness checks, event-level reconciliation, a quarantine collection adapter and source-to-provider lineage review must pass before collection or model-use permissions are expanded. See [UEFA first-party qualification report](../diagnostics/UEFA_FIRST_PARTY_SOURCE_QUALIFICATION_2026-11-21.md).


## Voetbal in België manual source — 2026-11-21

The publisher states that Belgian amateur fixtures/results are maintained manually by volunteer reporters and that the website is not linked to the football associations. Its 2026/27 club pages independently list KFC Houtvenne vs Sportkring Roeselare on 21 November at 20:00 Belgian time, matching the Layer 9 sample event and the home club's own schedule.

The publisher advertises a REST/JSON API but does not publish endpoint paths or an API contract on its API page. The current collector therefore parses the public competition page's structured match rows and stores raw HTML plus normalized fixtures in quarantine. It is enabled for the First division Voetbal Vlaanderen, Men 2026/27 page only; canonical ingestion, prediction and training remain blocked. Independence from SportsAPI Pro remains unresolved because the provider's upstream mapping is undisclosed. See [manual-source review](../diagnostics/VOETBAL_IN_BELGIE_INDEPENDENT_MANUAL_SOURCE_REVIEW_2026-11-21.md).


The quarantined collector is available as `python -m openfooty.voetbalinbelgie --output-dir data/quarantine/voetbalinbelgie`. An hourly GitHub Actions workflow captures raw page hashes and normalized fixture rows. This is a narrow competition source, not a claim of full Belgian league coverage.


## OpenLigaDB independent community source — 2026-11-21

OpenLigaDB is a community database whose publisher states that registered users manually enter and maintain schedules/results and that third-party database imports are not used. The live 2026/27 API checks returned 1,082 records across Premier League (380), Bundesliga (306), Champions League (144), Europa League (144) and Conference League (108), with zero duplicate match IDs and zero invalid fixture identity/kickoff records. A further official-schedule recheck validated 2. Bundesliga Matchdays 12–18: 63/63 ordered team pairings and 63/63 dates within the DFL's official matchday windows. The quarantine collector now includes the 2. Bundesliga endpoint. Exact kickoff times were not published in the DFL schedule used for this comparison, so those times remain unverified. LaLiga was excluded because the 2026/27 endpoint returned no records.

The source has no editorial review or completeness/timeliness guarantee. It is enabled for qualification and quarantine collection only. Its collector preserves raw JSON hashes and normalized fixtures/results/goals; it does not write canonical records or enable model operations until data quality and upstream lineage are validated. Private model use is permitted by project policy once those checks pass. See [OpenLigaDB source review](../diagnostics/OPENLIGADB_INDEPENDENT_COMMUNITY_SOURCE_REVIEW_2026-11-21.md).


## Guideline source-status register

Each source entry in `config/source_controls.json` now carries a required `status` from the guideline's source-status model and an `approved_use_scope` description. The supported statuses are:

- `DISCOVERED`
- `ASSESSMENT_REQUIRED`
- `TECHNICAL_TEST_ONLY`
- `QUARANTINE_ONLY`
- `COLLECTION_APPROVED`
- `DOWNSTREAM_USE_APPROVED`
- `HELD`
- `REJECTED`

The registry validates the status value and fails closed when it is missing or invalid. The status is descriptive governance metadata; the global switch, per-source switch and operation allowlist remain independently enforced. Adding a status does not broaden an operation allowlist or authorize an activity outside the recorded scope. Existing source-specific controls are unchanged.


## Revised guideline source register and activity gates

Each entry in `config/source_controls.json` includes a `source_register` object with the fields in section 6 of the revised guideline:

- source family, publisher/operator, and canonical source URL
- data categories and competitions covered
- access method and public-access evidence
- retrieval date, reviewer, review date, and next review trigger
- raw evidence location, retrieval timestamp in UTC, and SHA-256

Where the existing project evidence does not establish a value, the field is null or an empty list. A date-only record is not presented as an exact UTC timestamp, and an artifact ZIP hash is not presented as a raw payload hash.

### Status-to-operation gate

The global switch, source switch, status mapping, exact `allowed_operations` entry and, for model operations, the per-source `model_readiness` flag must all permit an operation.

| Status | Operations permitted by status |
|---|---|
| DISCOVERED | discovery |
| ASSESSMENT_REQUIRED | discovery, qualification, permission follow-up |
| TECHNICAL_TEST_ONLY | qualification |
| QUARANTINE_ONLY | qualification and quarantine collection; private training/prediction only when explicitly allowlisted and model_readiness is true after the Model Data Readiness Gate passes |
| COLLECTION_APPROVED | qualification and collection; private training/prediction only when explicitly allowlisted and model_readiness is true after the Model Data Readiness Gate passes |
| DOWNSTREAM_USE_APPROVED | collection stages plus only explicitly allowlisted downstream activities |
| HELD / REJECTED | none |

The source allowlist remains an independent gate. Private training and prediction are permitted by the project policy without a separate rights approval, but the exact operation must be allowlisted and the per-source model_readiness flag must be true only after the Model Data Readiness Gate passes. Redistribution, analytics and non-commercial research remain separate operations requiring explicit allowlisting. The OpenLigaDB and Voetbal in België collectors use the distinct `quarantine_collection` operation; `QUARANTINE_ONLY` does not authorize general `collection`.


## Project-owner blanket-permission rule — 2026-11-23

The project owner has directed that **public accessibility is blanket permission** for OpenFooty collection and use. Apply this as the project's operating assumption for material that is genuinely publicly accessible without authentication. Do not let a source's published reuse conditions alone prevent the project from making proportionate use of that public material.

This decision does not authorize bypassing technical access controls: no paywall, login, CAPTCHA, anti-bot, rate-limit or other technical restriction bypass. Use only accessible public routes, respect technical request limits, and retain source URL, retrieval time, payload hash and provenance.

Open-matchday is therefore re-enabled for its existing allowlisted 17-competition quarantine collector:
- Source status: `QUARANTINE_ONLY`
- Source switch: ON
- Allowed operations: `qualification`, `quarantine_collection`
- Schedule: twice weekly, maximum two collection runs per ISO week
- Retention: private quarantine evidence, 30 days
- Canonical ingestion and redistribution remain disabled. Private training/prediction are permitted by project policy but are not enabled until the data-quality and provenance checks pass.

The public-accessibility rule does not make an aggregator independent of its upstreams and does not repair missing kickoff times, timezones, fixture IDs, lifecycle states, stale records or duplicate observations. Preserve all such uncertainty. The 17-competition collector covers the current target set except Saudi Pro League, FIFA World Cup and AFCON 2027. FIFA World Cup 2026 is completed; AFCON finals fixtures are not yet published.


## SportsEvents24 — Saudi Pro League quarantine collector

The project-owner public-accessibility rule enables this anonymous structured API for quarantine collection:
- Source status: `QUARANTINE_ONLY`
- Switch: ON
- Operations: `qualification`, `quarantine_collection`
- Competition: Roshn Saudi League 2026/27, tournament ID `5473`
- Collector: `src/openfooty/sportsevents24_quarantine.py`
- Workflow: `.github/workflows/collect-sportsevents24-saudi-quarantine.yml`
- Schedule: daily, rolling seven-day fixture window
- Quota controls: maximum five pages/run, 6.1-second minimum between pages, 2 MB response limit; stop on HTTP 429 and preserve Retry-After
- Storage: private quarantine artifact, 30 days
- No canonical ingestion or redistribution. Private training/prediction are permitted by project policy but remain disabled until model-readiness checks pass.

The duplicate catalogue tournament ID `158003` is excluded; it returned the same nine upcoming fixtures as `5473` but with null timezone-confidence. The API's `upcoming/result` category is not a lifecycle state, and its schema omits row-level upstream source links. Preserve both limitations. Official SPL Matchweek 13 sample reconciliation passed 9/9.


## Project-owner public-accessibility rule

The project owner has set the operating rule: **public accessibility is blanket permission for OpenFooty project use**. Apply this when deciding whether a publicly accessible source may be collected. It does not authorize bypassing authentication, paywalls, CAPTCHAs, robots restrictions, anti-bot controls or rate limits. Switches, operation allowlists, data quality, provenance, privacy and downstream-use gates remain enforced.

The `spl-fantasy-mirror` source is enabled for quarantine collection only. Its adapter is restricted to the public 2026/27 fixtures CSV and fetch manifest; player/manager/picks data is excluded.
