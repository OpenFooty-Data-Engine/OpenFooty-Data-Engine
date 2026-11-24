# Layer 4 revalidation — 24 November 2026

**Status: IN PROGRESS.** This report records the latest official schedule checks, naturally scheduled snapshot runs, source-discovery gaps and source-operation holds. It does not approve production ingestion, canonical promotion, training, prediction or redistribution.

## Official schedules

### AFCON 2027 finals versus qualifiers

CAF's 18 November 2026 update confirms nine finalists and says the remaining places will be decided in qualifier Matchdays 5 and 6, scheduled for 22–30 March 2027. Those are **qualifier fixtures**, not finals fixtures: [CAF — six nations book AFCON PAMOJA 2027 places](https://www.cafonline.com/afcon2025/news/six-nations-book-totalenergies-caf-afcon-pamoja-2027-places-as-matchday-4-concludes/).

CAF's tournament guide states that the exact finals match schedule, venues and kick-off times will be announced later. The tournament dates are 19 June–17 July 2027, but the final draw date/location and finals schedule are not published in the checked official material: [CAF — AFCON PAMOJA 2027 guide](https://www.cafonline.com/afcon2025/news/everything-you-need-to-know-about-totalenergies-caf-africa-cup-of-nations-pamoja-2027/).

**AFCON 2027 finals draw and match schedule are not published.** Decision: no finals fixture import or finals coverage credit. Keep qualifier observations separate. Recheck only when CAF publishes the final draw and finals schedule.

### Bundesliga Matchday 24

The DFL/Bundesliga announcement dated 5 November 2026 confirms exact dates and kick-off times through Bundesliga Matchday 18. It says the next exact scheduling round will be published no later than the week beginning 21 December 2026: [Bundesliga — fixture times confirmed up until Matchday 18](https://www.bundesliga.com/en/bundesliga/news/confirmed-kick-off-times-dates-2026-27-fixtures-23955/).

**nine Bundesliga Matchday 24 differences remain unverified.** All nine cross-source differences remain **UNVERIFIED**. Do not correct, select or infer exact dates/times until the DFL publishes the relevant official schedule.

## Naturally scheduled snapshot runs

### OpenFootball

- Workflow run: `45289548764` — success.
- Artifact: `14873716382`.
- Captured: 2,916 fixture observations across eight competitions; no duplicate fixture IDs reported.
- First diff report: `baseline_available=false`, with no added/missing/changed comparison counts. This is expected for the first baseline run.
- Post-job log confirms Actions cache saved under `openfootball-fixture-state-45289548764`.
- **Next step:** the next naturally scheduled full run must restore this baseline and produce a genuine snapshot comparison. Do not dispatch or rerun the workflow.

### OpenLigaDB

- Workflow run: `45288984305` — success.
- Artifact: `14871689885`.
- Captured: 1,276 observations across six competitions; 1,276 unique source event IDs; 810 future-kickoff candidates; 852 lifecycle statuses remain unknown; 371 rows lack timezone identifiers.
- First diff report: `baseline_available=false`, as expected for the first baseline.
- Post-job log confirms cache saved under `openligadb-fixture-snapshot-45288984305-1`.
- The diff semantics explicitly keep `missing_from_latest_means_cancelled=false` and `kickoff_change_means_rescheduled=false`.
- **Next step:** inspect the next naturally scheduled comparison. Missing records must remain missing/unknown unless official status evidence confirms cancellation or postponement.

## Source discovery for priority gaps

OpenFootball describes its datasets as free public-domain football data. However, the checked 2026/27 directories do not provide current-season fixture files for the priority second divisions:

- The [OpenFootball football.json 2026/27 directory](https://github.com/openfootball/football.json/tree/master/2026-27) lists `es.1.json`, `it.1.json` and `fr.1.json`, but no `es.2.json`, `it.2.json` or `fr.2.json`.
- The [Spain 2026/27 directory](https://github.com/openfootball/espana/tree/master/2026-27) contains `1-liga.txt` only; no Segunda fixture file was present in the checked listing.
- The [Italy 2026/27 directory](https://github.com/openfootball/italy/tree/master/2026-27) contains `1-seriea.txt` only; no Serie B fixture file was present in the checked listing.
- The [OpenFootball France directory](https://github.com/openfootball/europe/tree/master/france) contains `2026-27_fr1.txt` but no `2026-27_fr2.txt`.

These are current-season file-availability checks, not a claim that the repositories have never published historical second-division data. Historical catalogue entries, team lists and provider assertions do not count as current verified fixture coverage.

No qualifying free openly licensed Saudi Pro League fixture source was identified in this scan. SportsEvents24 remains technical-test-only because its data-reuse licence and upstream lineage are unresolved. No API Ninjas Free, football-data.org or Sportmonks API calls were made; Sportmonks credentials were not accessed.

## Current source-operation restrictions

| Source | Current status | Permitted scope |
|---|---|---|
| Open-matchday | HELD; switch OFF | No fixture CSV endpoint calls; no collection |
| SportsEvents24 | TECHNICAL_TEST_ONLY | Qualification only; no retention, recurring collection, canonical ingestion, redistribution, training or prediction |
| OpenFootAPI | TECHNICAL_TEST_ONLY | Manual, per-run 18+ qualification only; no raw response retention or downstream use |
| TheSportsDB | TECHNICAL_TEST_ONLY | Qualification only; API-Football upstream rights unresolved and observed timestamp lacked an offset |
| 11footy | TECHNICAL_TEST_ONLY | Release-integrity/parser qualification only; signer identity and upstream lineage/reuse rights unresolved |
| OpenFootball | COLLECTION_APPROVED | Configured collection only; competition-specific quality holds remain; no canonical promotion/model use |
| OpenLigaDB | QUARANTINE_ONLY | Quarantine collection and snapshot comparison only; no canonical promotion/model use |

API Ninjas Free is not used for persisted fixture data because its free-plan terms prohibit caching/storing. football-data.org remains discovery-only until explicit data-reuse/storage rights are established. Sportmonks remains discovery-only; do not call it or access its token until non-paid entitlement and per-competition upstream rights are verified.

## Retained SportsEvents24 artifact

A naturally scheduled SportsEvents24 run `45288760322` created artifact `14871809028` containing a bounded Saudi fixture observation. The recurring workflow is being changed to manual-only, and future artifact upload remains gated off unless a separately permitted operation is enabled.

The existing artifact could not be deleted through the available GitHub connector actions in this run. It remains retained until manually deleted or its configured expiry on **23 December 2026**. This is an outstanding no-retention cleanup blocker; no new SportsEvents24 artifact should be created.

## Existing quality holds that remain open

- Premier League: preserve date/kick-off conflicts; the official article's duplicate Liverpool v Brighton ordered pairing on 24 and 25 October remains flagged.
- LaLiga: missing kick-off times and date conflicts remain unresolved.
- Primeira Liga: 0/7 ordered pairings remain reconciled.
- Serie A: sample conflicts remain unresolved.
- Championship: 18 rows remain unverified.
- Bundesliga: nine Matchday 24 differences remain unverified.
- AFCON 2027: qualifier fixtures are not finals fixtures; finals schedule is not published.

No source values were auto-corrected. Unknown lifecycle/status values remain unknown.

## Acceptance state

- 20-target verified fixture coverage is not met.
- Source provenance and upstream rights are only partially evidenced.
- Lifecycle/status and timezone evidence remain incomplete.
- Kick-off/date conflict resolution is incomplete.
- Duplicate detection is partially evidenced; the Liverpool v Brighton official-article duplicate remains flagged.
- Live-change detection is pending the next natural OpenFootball and OpenLigaDB snapshot comparisons.
- Canonical ingestion, training, prediction and redistribution remain **NOT APPROVED**.

**Layer 4 remains IN PROGRESS.** Do not mark complete until all 20-target coverage, provenance, status, kick-off conflict, duplicate-detection and live-change-detection acceptance criteria are evidenced and the required tests pass.
