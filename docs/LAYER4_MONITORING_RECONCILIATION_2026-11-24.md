# Layer 4 monitoring reconciliation — 24 November 2026

**Status: IN PROGRESS.** No source has been promoted. No production ingestion, canonical promotion, training, prediction or redistribution was performed by this review.

## Official schedule checks

### AFCON 2027: qualifiers are not finals fixtures

- The latest CAF news page item checked on 24 November is a 23 November tournament/partner announcement; it does not publish the finals draw or a match-by-match finals schedule.
- CAF's latest competition-specific qualification update confirms qualified teams and the remaining qualifier window. The 22–30 March 2027 dates are for AFCON 2027 **qualifiers**, not the finals tournament.
- CAF's one-year-to-go announcement said the final draw was expected in March 2027, while the exact date and host venue for the draw were still to be determined.
- **Decision unchanged:** no final draw date, draw venue or finals match-by-match fixture schedule has been published. Do not ingest qualifier fixtures as finals fixtures and do not create AFCON finals fixture rows from them.

Official reference: [CAF AFCON 2027](https://www.cafonline.com/afcon2027/).

### Bundesliga Matchday 24

- The official Bundesliga matchday page continues to show the 2–4 March 2027 window as not yet scheduled.
- DFL has not published exact dates and kick-off times for the nine unresolved Matchday 24 fixtures.
- **Decision unchanged:** all nine differences remain UNVERIFIED. Do not infer a Tuesday/Wednesday/Thursday assignment or a kick-off from the broad matchday window.

Official reference: [Bundesliga matchday schedule](https://www.bundesliga.com/en/bundesliga/matchday).

## Natural snapshot-diff monitoring

No workflow was dispatched or rerun. The following evidence came from naturally scheduled GitHub Actions runs.

### OpenFootball

- Run: 45289548764; event: schedule; started 2026-11-23 23:31:31 UTC; conclusion: success.
- Artifact: 14873716382, openfootball-csv-45289548764; 8,675,217 bytes; SHA-256 eece9f6651d65a23fbaa917779c6b0b38816b50000fbf2dc1e036e51b69c5639.
- Snapshot report: baseline_available=false; 2,916 fixtures; 2,916 unique fixture IDs; 0 duplicate fixture IDs; eight competition payload hashes; no change counts because this was the first baseline.
- Report interpretation explicitly says the run establishes the first snapshot. Canonical ingestion and prediction authorization are false.
- **Result:** first natural full run established the baseline. The next natural daily run must restore this baseline and produce a genuine comparison; a second baseline is not acceptable.

### OpenLigaDB

- Run: 45288984305; event: schedule; started 2026-11-23 23:27:33 UTC; conclusion: success.
- Artifact: 14871689885, openligadb-quarantine-45288984305; 377,207 bytes; SHA-256 a78cb12fbcfeda59a106f8115be0ece1ca7cf4a36e5574f76cb1654017bec9a2.
- Snapshot report: baseline_available=false; 1,276 fixtures; 1,276 unique source event IDs; six competition endpoint hashes; no change counts because this was the first baseline.
- The report explicitly sets missing_from_latest_means_cancelled=false, kickoff_change_means_rescheduled=false, and canonical promotion/training/prediction authorization to false.
- **Result:** first natural full run established the baseline. The next natural run must produce a real snapshot comparison. Missing records must remain “missing from snapshot” unless official status evidence proves cancellation.

Both workflows are scheduled for 22:40 UTC daily. GitHub started these two runs approximately 47–51 minutes after the scheduled time. The next natural run is expected on 24 November UTC; no dispatch or rerun was made.

## Source discovery for the five priority competitions

### Saudi Pro League

- The inspected OpenFootball world repository contains a Saudi Arabia 2024–25 file, not a current 2026–27 fixture file.
- The TopMarx/spl mirror is fresh as a repository, but its README states that the underlying data belongs to the SPL and its providers. The repository's MIT licence covers code, not the underlying fixture data.
- Its 2026 manifest was updated on 24 November and reports 306 fixture records, 76 completed matches and current gameweek 13. The CSV has a UTC kickoff field and boolean started/finished fields, but no independently evidenced source-native lifecycle/status contract. The latest convenience manifest is older than the season manifest.
- **Decision:** mirror is HELD and its source switch is OFF. Do not call the Fantasy SPL API or retain new mirror payloads. The official SPL schedule remains a manual ground-truth reference, not an automated reuse licence.

References: [OpenFootball world — Saudi Arabia](https://github.com/openfootball/world/tree/master/middle-east/saudi-arabia), [TopMarx/spl](https://github.com/TopMarx/spl), [2026 fetch manifest](https://github.com/TopMarx/spl/blob/main/data/2026/fetch-manifest.json).

### Spanish Segunda and Italian Serie B

- OpenFootball Espana 2026–27 contains a current 1-liga file only; no current Segunda file was present in the inspected season directory. The repository licence is CC0.
- OpenFootball Italy 2026–27 contains a current 1-seriea file only; no current Serie B file was present in the inspected season directory. The repository licence is CC0.
- ESPN's Segunda and Serie B quarantine samples passed the recorded full-round pairing checks (11/11 and 10/10 respectively), but ESPN is not an explicit open-data licence and the source remains quarantine-only.
- **Decision:** no current open-licensed second-tier feed is qualified. Do not count the ESPN samples as verified, production-ready coverage or promote them from quarantine.

References: [OpenFootball Espana 2026–27](https://github.com/openfootball/espana/tree/master/2026-27), [OpenFootball Italy 2026–27](https://github.com/openfootball/italy/tree/master/2026-27).

### French Ligue 2

- No current 2026–27 Ligue 2 file with an explicit open-data licence was verified in the inspected OpenFootball-derived material.
- The official LFP calendar remains a manual reconciliation reference. The ESPN fra.2 sample has a date conflict: its rows span 4, 5 and 7 December while the official LFP schedule places the relevant round on 4 December.
- **Decision:** keep Ligue 2 HELD; do not auto-correct ESPN dates or enable collection.

### AFCON 2027 finals

- No finals match-by-match schedule exists to collect until CAF publishes the final draw and finals schedule.
- Qualifier fixtures remain a separate competition phase and are not AFCON finals fixtures.
- **Decision:** no finals source can be qualified yet.

## Coverage accounting — do not overstate

- **11/20** target competitions have an identified current-season candidate feed with explicit open terms in the existing baseline: eight OpenFootball CC0 competitions plus three OpenLigaDB ODbL competitions. This is source availability/collection evidence, not 20-target verified fixture coverage.
- **Two additional targets** (Spanish Segunda and Italian Serie B) have ESPN quarantine-only candidates. They are not counted as open-licensed coverage and are not promotion-ready.
- The earlier 17/20 and 18/20 counts depended on Open-matchday and SportsEvents24 collection. Those counts are historical and are superseded by the current source holds below.

## Source-control and downstream-use safeguards

- Open-matchday is **HELD** and its source switch is **OFF**. Its workflow checks the switch before any fixture CSV request.
- SportsEvents24 remains **TECHNICAL_TEST_ONLY**, its source switch is **OFF**, its recurring schedule has been removed, and its artifact-upload step has been removed.
- One pre-existing SportsEvents24 artifact remains: run 45288760322, artifact 14871809028, 3,935 bytes, expires 2026-12-23 23:26:10 UTC. It contains a raw event payload and normalized fixture rows. The connected GitHub action set does not expose artifact deletion; the browser deletion attempt did not start. This is an outstanding no-retention blocker. Do not create another artifact. [Open the exact run](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45288760322).
- OpenFootAPI remains manual-only technical qualification with a per-run 18+ gate; raw response artifact upload remains disabled. The previously restricted raw artifact was deleted and verified 404; only sanitized aggregate metadata remains.
- TheSportsDB remains qualification-only because the free next-event endpoint is limited and its API-Football-linked upstream rights are unresolved.
- SportsAPI Pro and the TopMarx Fantasy SPL mirror are OFF; no external contact or API requests are authorized.
- Runtime gates now enforce model readiness: training/prediction require COLLECTION_APPROVED or DOWNSTREAM_USE_APPROVED plus the matching model_readiness flag. Canonical ingestion and redistribution require DOWNSTREAM_USE_APPROVED. Only OpenFootball and StatsBomb are currently model-ready; this does not approve any Layer 4 quarantine source.

## Existing quality holds remain unchanged

- Premier League date/kick-off conflicts and the official duplicate Liverpool–Brighton listing on 24 and 25 October remain flagged.
- LaLiga missing kick-off times and date conflicts remain unresolved.
- Primeira Liga remains 0/7 pairings in the audited sample.
- Serie A sample conflicts remain unresolved.
- The 18 Championship rows remain unverified.
- Bundesliga Matchday 24 retains nine unverified exact date/time differences.
- AFCON finals draw and schedule remain unpublished.

## Completion blockers

1. All 20 targets still lack fully evidenced fixture coverage, provenance, lifecycle status, timezone/kick-off reconciliation, duplicate detection and live-change detection.
2. The next natural OpenFootball and OpenLigaDB runs must produce genuine comparisons against the baselines above.
3. Saudi, Segunda, Serie B and Ligue 2 still lack a qualified current-season open-licensed source; AFCON finals fixtures cannot be sourced until CAF publishes them.
4. The Bundesliga Matchday 24 and other competition-specific quality holds remain unresolved.
5. The pre-existing SportsEvents24 raw artifact remains until manually deleted or it expires; no-retention is not yet fully satisfied.

**Layer 4 remains IN PROGRESS.** No source promotion or model-use authorization is implied by this reconciliation.
