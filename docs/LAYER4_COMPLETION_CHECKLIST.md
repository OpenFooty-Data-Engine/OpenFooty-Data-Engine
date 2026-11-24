> **Current status — 24 November 2026: IN PROGRESS.** The current user instruction supersedes the earlier blanket-private-use rule for Layer 4. Quarantine/test-only data must not be promoted. Runtime lifecycle/readiness gates are enforced: TECHNICAL_TEST_ONLY = discovery/qualification only; QUARANTINE_ONLY = quarantine collection and offline quality review only; COLLECTION_APPROVED = collection only; DOWNSTREAM_USE_APPROVED plus the matching readiness flag is required for training/evaluation/prediction. Canonical ingestion and redistribution require separate explicit flags.
>
> **Source controls:** Open-matchday = HELD/OFF (no fixture CSV calls); SportsEvents24 = TECHNICAL_TEST_ONLY/OFF (no recurring collection or retention); OpenFootAPI = manual per-run 18+ qualification only; TheSportsDB = qualification-only with upstream rights unresolved; OpenFootball = CC0 collection-only and not model-ready; OpenLigaDB/ESPN/11footy = quarantine-only and not model-ready; TopMarx Saudi mirror = HELD/OFF because the data is not openly licensed.
>
> **Coverage and schedule blockers:** 11/20 unique target competitions remain in the active OpenFootball/OpenLigaDB collection scope; this is not verified complete coverage. CAF AFCON 2027 finals draw/schedule remains unpublished; Bundesliga Matchday 24 has nine exact kickoff differences still unverified pending DFL's release in the week beginning 21 December 2026. The two required natural OpenFootball/OpenLigaDB runs are pending at 24 November 22:40 UTC and 25 November 22:40 UTC. No workflow dispatch or rerun is permitted.

# Layer 4 — Fixture Discovery and Collection: Completion Checklist

**Status: IN PROGRESS — do not mark complete.**  
Review date: 23 November 2026  
Target inventory: 20 competitions (19 active/current or future targets; FIFA World Cup 2026 is completed and has no upcoming fixtures).

This checklist follows the Layer 4 objectives and acceptance criteria in the original project guideline. A provider returning data, a configured switch, a quarantine snapshot, or a sample match does not by itself establish verified fixture coverage.

## Updated project model-use policy — 24 November 2026

The project owner has extended **public accessibility = blanket permission** to include private model feature use, training, evaluation, back-testing, calibration and prediction. This supersedes earlier internal statements in this checklist that treated a separate rights approval as a prerequisite for private model use. Redistribution and public release remain separate. The policy is recorded in [Public Accessibility and Model-Use Policy](PUBLIC_ACCESSIBILITY_COLLECTION_POLICY.md).

This policy change does **not** make any current Layer 4 source automatically model-ready. Quarantine records remain excluded until the [Model Data Readiness Gate](MODEL_DATA_READINESS_GATE.md) passes for the relevant source, competition, fields and time window, and the relevant model_readiness flag is true after the Model Data Readiness Gate passes. Stale, incomplete, conflicting, timezone-unknown or lifecycle-unknown records must remain excluded from affected model runs. No model weights or prediction logic are changed by this policy update.

## Additional discovery — 24 November 2026

The ESPN public scoreboard was queried for the three remaining second-tier targets. Full-round checks now pass for Spanish Segunda (`esp.2`, 11/11 RFEF pairings and kickoff instants) and Italian Serie B (`ita.2`, 10/10 Lega B pairings and kickoff instants); both are enabled for quarantine collection. Ligue 2 (`fra.2`) returned 9/9 ordered pairings, but ESPN dates span 4, 5 and 7 December while the official LFP calendar lists 4 December, so exact date/time reconciliation remains open and `fra.2` is not enabled. Details: [ESPN second-tier fixture discovery](ESPN_SECOND_TIER_DISCOVERY_2026-11-24.md). The adapter now accepts five competitions and enforces a 50-request run ceiling. Layer 4 remains IN PROGRESS.

## Acceptance criteria

| Requirement | Current evidence | Status |
|---|---|---|
| Upcoming fixtures collected from verified sources | OpenFootball JSON CC0 current-season observations exist for 8 competitions; the separate Football.TXT candidate workflow parsed 1,422 rows across 5 competitions but all five source files fail the 14-day freshness gate; Open-matchday's 17-target fixture CSV collector is enabled for quarantine collection under the project-owner public-accessibility rule; the first expanded integrated capture is pending and row-level lineage remains incomplete; SportsEvents24 returned a 10-row Premier League sample matching the official schedule 10/10 and a nine-row Saudi sample matched the official revised SPL schedule 9/9; public accessibility permits private collection under project policy, but row-level upstream lineage and freshness remain unresolved; OpenFootAPI returned 60 five-row samples across 12 competitions but remains technical-test-only because upstream lineage and source-label claims are not independently verified; TheSportsDB's free league-next endpoint returned one Premier League fixture (Brentford–Everton) matching the official 20:00 GMT schedule 1/1, but its API timestamp lacks a timezone offset and the record exposes an API-Football upstream ID; 11footy returned 380 EPL fixture rows and 11/11 sampled upcoming fixtures matched the official schedule, but the release is stale, signer identity is not independently authenticated and upstream lineage remains incomplete; Saudi sample spot-check was 5/5 against the official SPL schedule; its remaining technical gaps are freshness, lifecycle uncertainty and provenance; no downstream use is authorized; AFCON 2027 finals fixtures are not yet published. | **PARTIAL** |
| Source provenance preserved | OpenFootball retains source URL, retrieval timestamp, parser version, payload SHA-256 and generated fixture ID; 11footy preserves archive SHA-256 and dataset-owned match IDs but no upstream provider names or row-level source URLs; OpenLigaDB retains provider event IDs and payload hashes; Open-matchday snapshots publisher index/disclaimer, per-competition upstream-source lists and raw CSV hashes. OpenFootAPI has team sourceRefs but no fixture-level source/licence fields; OpenFootball does not provide native source IDs, per-row hashes, venue or timezone. | **PARTIAL** |
| Conflicting kickoff information flagged | 72 PL/Bundesliga calendar-date differences were reconciled; 57 were confirmed and 9 Bundesliga Matchday 24 differences remain unverified because DFL has not yet published exact dates/times. A separate 2026/27 EPL comparison found 380/380 ordered team pairings, 329 exact kickoff date/time matches and 51 kickoff differences (30 date+time, 19 time-only, 2 date-only), plus 55 status gaps between OpenFootball and 11footy. Eleven upcoming 11footy fixtures matched the official Premier League schedule 11/11. A separate full EPL official-page cross-check matched all 380 ordered OpenFootball pairings; among 379 unambiguous pairings, 46 dates differed and 333 matched. Sixty-seven same-date explicit kickoff comparisons matched 67/67. The official article itself duplicated Liverpool–Brighton on 24 and 25 October, which remains flagged. No row-level official data was retained. OpenFootball's eight-competition audit examined 90 rows; 62 had official comparisons. 54/62 ordered team pairings matched and 8 conflicted; 21 dates conflicted, 17/52 populated clock values conflicted, 10 source times were missing, and all 90 timezone identifiers were null. Primeira Liga was 0/7 on official pairing reconciliation; Serie A had two kickoff conflicts. EFL only had 6/24 rows covered by the official selected-TV list. These differences remain flagged, not auto-corrected. | **PARTIAL** |

## Layer 4 operational objectives

| Objective | Current implementation/evidence | Status |
|---|---|---|
| Discover upcoming fixtures and collect schedules | OpenFootball JSON daily quarantine collection; separate Football.TXT candidate qualification (5 files, all stale); OpenLigaDB quarantine collector; Open-matchday is HELD/OFF; its scheduled workflow skips before any fixture CSV request and artifact upload is gated; SportsEvents24 is TECHNICAL_TEST_ONLY/OFF with no recurring collection or artifact retention; downstream model readiness remains pending; OpenFootAPI bounded public-demo qualification; 11footy single-release EPL technical qualification with official 11-row spot-check. | **PARTIAL** |
| Identify postponed/cancelled matches | OpenLigaDB exposes only matchIsFinished; false maps to unknown, not scheduled/postponed/cancelled/live. OpenFootball maps no full-time score to unknown. Open-matchday CSVs do not provide reliable fixture-state enums. OpenFootAPI advertises statuses but is not cleared for downstream use. | **BLOCKED** |
| Update fixture changes | OpenLigaDB snapshot diff is integrated; Open-matchday fixture CSV collection is HELD/OFF; no endpoint calls are permitted; OpenFootball JSON offline snapshot diff is merged and awaits its first baseline run and subsequent comparison run; Football.TXT remains a separate candidate-qualification path. | **PARTIAL — live validation pending** |
| Detect duplicate fixtures | OpenFootball current sample had zero duplicate fixture IDs and zero duplicate competition/season/home/away/date keys; 11footy EPL season had zero duplicate match IDs and zero duplicate season/home/away/local-date keys; OpenLigaDB has duplicate checks in its reconciliation path. Open-matchday duplicate checks apply only to historical snapshots; no new capture is permitted; the 23 November public snapshot screen found zero duplicate ordered date/home/away keys. | **PARTIAL** |

## Competition-level dispositions

- **FIFA World Cup 2026:** officially completed 11 June–19 July 2026. No upcoming fixtures are expected; this is not a Layer 4 future-fixture gap. Historical result coverage remains held separately.
- **Saudi Pro League:** five OpenFootAPI Matchweek 13 sample rows matched the official SPL schedule for matchups and local kickoff times. This is a sample accuracy check only. The public SportsEvents24 API is collected within its documented request limits; upstream lineage and lifecycle semantics remain unresolved. OpenFootAPI labels the upstream feed FotMob Unlicensed-Beta; preserve that as provenance uncertainty, not a separate private-use permission gate. No production promotion is approved.
- **AFCON 2027:** CAF qualifier fixtures are not the finals tournament schedule. CAF states that exact finals fixtures, venues and kick-off times will be announced later. The final two qualifier matchdays run 22–30 March 2027; the full 24-team line-up is expected after that window, and the final draw is expected in March 2027 with exact date/location still to be announced. Monitor CAF; no finals fixture rows can be collected yet.
- **Bundesliga Matchday 24:** official page shows only 2–4 March 2027 and says the matchday is not yet scheduled. DFL announced exact scheduling no later than the week beginning 21 December 2026. Keep nine date differences unverified until then.
- **Open-matchday:** source switch ON; status QUARANTINE_ONLY; `qualification` and `quarantine_collection` are allowed under the project-owner public-accessibility rule. The 17-target collector runs twice weekly with a two-run ISO-week cap and private 30-day artifact retention. The integrated collector preserves upstream declarations, raw payload hashes, per-file failures and snapshot differences; it does not call upstream providers directly. The 23 November public snapshot screen parsed 3,417 rows across 17 files, with 215 zero-time placeholders and no duplicate ordered date/home/away keys. No canonical or model use is enabled.
- **OpenFooty/OpenFootball:** the 2026/27 Premier League file's 380 ordered pairings were independently matched 380/380 against the official Premier League fixture article. Of 379 unambiguous date comparisons, 46 differed; 67 same-date explicit kickoff comparisons matched 67/67. The official article duplicated Liverpool–Brighton on two dates, so that pair is held. Date differences are not automatically treated as reschedules. Eight 2026/27 JSON current-season files were retrieved into quarantine (2,916 fixture rows, 441 completed, 2,475 unknown). The separate Football.TXT candidate run parsed 1,422 fixtures across Ligue 1, Eredivisie, Primeira Liga, Scottish Premiership and Süper Lig (248 completed, 1,174 unknown; 917 future-date candidates), but all five source files were 48–63 days old and failed the 14-day freshness gate. The candidate workflow now preserves raw CC0 text payloads, payload hashes, repository commit and file modification timestamps; unscored rows map to unknown. Of 1,959 future-date candidates, 1,462 have no local time and none has a timezone. Latest completed result was 20 September 2026 (64 days old at retrieval). Future-date candidates are not confirmed scheduled fixtures.
- **11footy:** the 2026/27 EPL release contains 380 rows (100 played, 280 scheduled); 271 are future-dated after 23 November and nine 21–22 November rows still carry scheduled status in the 10 November build. All 380 have minute-precision UTC kickoffs and venue IDs, with zero duplicate match IDs or natural fixture keys. Eleven upcoming fixtures dated 23–29 November matched the official Premier League schedule 11/11. Across the full 380-fixture EPL season, 11footy and OpenFootball match all ordered team pairings, but differ on 51 kickoff date/time values and 55 status observations; these remain unverified differences. The archive hash and ZIP integrity pass, but the signer is not independently authenticated, signer identity and upstream lineage are unresolved, two track-record assets are absent from the signed manifest, and no second release exists. The source remains TECHNICAL_TEST_ONLY.
- **TheSportsDB:** the free `eventsnextleague.php?id=4328` endpoint returned one Premier League event (Brentford–Everton, 23 November, 20:00); the Premier League's official amendment page confirmed the matchup and displayed GMT kickoff 1/1. The API timestamp has no offset/timezone identifier and includes `idAPIfootball=1557469`; source lineage remains unresolved, so it is technical-test-only and not approved coverage.
- **OpenFootAPI:** 21/21 JSON requests succeeded; 19/20 targets mapped; 12 targets returned five-row samples (60 rows). The source remains TECHNICAL_TEST_ONLY. Provider source labels are assertions, not independently verified lineage; preserve them as provenance uncertainty. Public-access policy does not bypass technical access restrictions.
- **OpenLigaDB:** matchIsFinished=true maps to completed; false maps to unknown. It cannot independently distinguish scheduled, live, postponed or cancelled states.

## Additional no-cost source screen — 23 November 2026

This screen is discovery-only. No new API requests, account registrations, credentials, secrets, subscriptions, or provider contacts were used.

- **API Ninjas Free:** 3,000 calls/month and 100 calls/hour, but the Free plan explicitly disallows data caching/storing, commercial use, and sharing/distributing output to third parties; attribution is required. Its terms also prohibit using output to develop, train, maintain or operate a competing API, software, database or service. This is not eligible for Layer 4's persistent fixture repository. No API request was made.
- **football-data.org Free:** 12 competitions, fixtures, delayed scores/schedules and 10 calls/minute. Its Match resource documents UTC kickoff and status fields, which could help fixture-state coverage. However, no separate data-reuse licence or permission for persistent storage, redistribution or downstream prediction use was located in the official documentation reviewed. An API token is required. Discovery-only; no account or token was created and no API request was made.
- **Sportmonks Free:** the documented free plan covers the Danish Superliga and Scottish Premiership (one current Layer 4 target) and allows 3,000 requests per entity per hour. Its state reference documents 25 states, including not started, in-play, postponed, suspended, cancelled, abandoned and full time. Sportmonks' terms allow storage, transfer and distribution of API data but prohibit reselling it; its integrity page says it does not claim official rights on behalf of leagues and that some data comes from specialist partners, with provenance available per datapoint. Account entitlement and upstream/competition rights were not verified; no token was accessed and no API request was made. Discovery-only.
- **TheSportsDB:** remains qualification-only because its API-Football-linked records lack a documented upstream permission chain; its free next-event endpoint is also capped at one event per league request.

These candidates do not change source controls or approved coverage. No paid plan, trial, subscription, secret, or deployment was changed. The only currently collection-approved current-season feed remains the CC0 OpenFootball family, subject to the recorded freshness, date, timezone and lifecycle-status limitations.

## ESPN public scoreboard — five-competition quarantine qualification (24 November 2026)

The no-key ESPN scoreboard adapter is enabled for private quarantine collection under the public-accessibility blanket-permission policy. Its source switch is ON with `QUARANTINE_ONLY` status. There is no per-source operation allowlist; the adapter itself accepts only the five competitions that passed bounded independent official-schedule checks:

- **Premier League:** 10/10 ordered pairings and kickoff date/time values matched the official November fixture amendments.
- **Ligue 1:** 5/5 ordered pairings and kickoff date/time values matched the official Matchday 12 broadcast schedule.
- **Primeira Liga:** 4/4 ordered pairings and kickoff date/time values matched Liga Portugal's official Matchday 12 scheduling circular.
- **Spanish Segunda División:** full Matchday 16, 11/11 ordered pairings and kickoff instants matched the official RFEF schedule.
- **Italian Serie B:** full Matchday 13, 10/10 ordered pairings and kickoff instants matched the official Lega B schedule after UTC-to-CET conversion.

Across these five checks, 40/40 upcoming fixtures matched ordered pairings and kickoff instants. The adapter preserves event IDs, UTC kickoffs, team IDs, venue, `timeValid`, raw status type, request URL and retrieval time. A seven-day run makes 35 requests and the adapter enforces a 50-request ceiling. It writes only a separate quarantine report and compares each daily snapshot with the last successful artifact. It does not update canonical fixtures, training data or prediction inputs.

**Ligue 2 remains excluded:** ESPN `fra.2` returned nine Matchday 14 fixtures and all nine pairings match the official LFP list, but ESPN dates span 4, 5 and 7 December while the official LFP calendar PDF lists 4 December. Exact current date/time reconciliation remains open. LaLiga first division, Serie A, Bundesliga, Eredivisie, Scottish Premiership and Saudi Pro League also remain outside the ESPN adapter pending their separate competition-specific checks.

Evidence: `docs/ESPN_FIXTURE_SOURCE_QUALIFICATION_2026-11-24.md`, `docs/ESPN_SECOND_TIER_DISCOVERY_2026-11-24.md` and `diagnostics/espn_second_tier_qualification_2026-11-24.json`.

## Required next evidence

1. Inspect the next two daily OpenFootball runs: first run must establish a baseline; second run must produce a real comparison. Verify openfootball_fixture_change_report.json.
2. Inspect the expanded 17-target Open-matchday quarantine run after 29 November 2026 22:40 UTC (30 November 2026 01:40 EAT). Validate all per-file source metadata and hashes; do not promote the data.
3. Recheck the official CAF AFCON 2027 finals schedule when published; do not substitute qualifier fixtures.
4. Recheck DFL Matchday 24 exact scheduling after the week beginning 21 December 2026; adjudicate the nine differences only against the official schedule.
5. Continue validating the publicly accessible Saudi fixture feeds: refresh provider timestamps, reconcile the latest official calendar and resolve lifecycle/lineage gaps. No permission requests have been sent.
6. Obtain reliable fixture-state information for postponed, cancelled and live matches from a source whose collection and downstream use are explicitly permitted.
7. Continue duplicate and kickoff reconciliation with provenance preserved; never infer a reschedule or cancellation from a missing row or date change.
8. Only access football-data.org through a user-provided token or a genuinely unauthenticated public endpoint; no authentication or subscription controls may be bypassed.
9. Revisit Sportmonks only after account entitlement and per-competition upstream provenance/rights are verified; no trial, paid, secret-changing or deployment action is authorized by this source screen.
10. Do not use API Ninjas Free for persisted Layer 4 fixtures because its terms prohibit caching/storing and sharing output.

## Non-promotion guardrails

- TECHNICAL_TEST_ONLY, ASSESSMENT_REQUIRED, QUARANTINE_ONLY and HELD are distinct states; do not promote a source solely to improve competition coverage.
- No restricted upstream source is activated for canonical ingestion, redistribution, training or prediction.
- No permission requests or third-party outreach are sent.
- All unknown statuses, absent timezones, missing native IDs and unresolved kickoff differences remain explicitly unknown/unverified.


## Live source recheck — 23 November 2026

The Firecrawl retrieval path was unavailable, so fresh public API checks were completed through an alternative browser/research connector.

- **OpenLigaDB Premier League Matchweek 12:** 10/10 ordered team pairings and fixture dates matched the official Premier League schedule. The official article explicitly published eight kickoff times; OpenLigaDB's UTC kickoff matched all 8/8. The other two times remain unverified because the official article does not publish them. All ten rows had a one-hour discrepancy between `matchDateTime` and `matchDateTimeUTC` despite the `GMT Standard Time` label; use `matchDateTimeUTC` and flag the local-time inconsistency.
- **OpenLigaDB Bundesliga Matchdays 12–18:** 63/63 ordered team pairings matched the official DFL schedule; 62/63 kickoff date/time values matched. Match 83298, FC Schalke 04–SV Werder Bremen, differs by one day (OpenLigaDB 13 January 2027, DFL 14 January 2027). Keep it flagged; do not auto-correct.
- **WorldCup26:** rejected for Premier League fixture scheduling. Its 28 November scoreboard query returned ten Matchweek 12 fixtures all on 28 November at 15:00 UTC, while the official schedule distributes those matches across 27–29 November with different kickoff times; seven date/time assignments conflict.
- **OpenLigaDB status limitation:** `matchIsFinished=false` does not distinguish scheduled, postponed, cancelled or live. Lifecycle-state coverage remains incomplete.

The existing switch-gated OpenLigaDB collection/snapshot-diff path remains the retained source path for the tested EPL and Bundesliga fixture observations. This is competition-specific technical evidence, not whole-provider validation. Other OpenLigaDB competitions remain unqualified pending their own checks. Full evidence: `docs/LAYER4_LIVE_FIXTURE_SOURCE_RECHECK_2026-11-23.md` and `diagnostics/layer4_live_fixture_source_recheck_2026-11-23.json`.


## OpenLigaDB 2. Bundesliga added to fixture collection — 23 November 2026

A fresh sample of OpenLigaDB 2. Bundesliga Matchdays 12–18 returned 63 fixture records. All 63 ordered home/away pairings matched the official DFL 2. Bundesliga season schedule, and all 63 kickoff dates fell within the official DFL matchday date ranges. The DFL schedule used for this check publishes date windows, not exact kickoffs, so exact kickoff times are not claimed as verified.

The existing daily OpenLigaDB quarantine collector has been extended to include the bl2 endpoint. The source remains under its existing quarantine collection switch; no canonical ingestion or prediction path is changed. This increases OpenLigaDB's collection scope from five to six competitions. Status remains limited: matchIsFinished=false is unknown, not a scheduled/postponed/cancelled/live state.

Official DFL reference: https://media.dfl.de/sites/2/2026/07/DE_mgKX2qjj_2.-Bundesliga_Spielplan_2026_27.pdf
Machine-readable evidence: diagnostics/layer4_openligadb_2bundesliga_recheck_2026-11-23.json.

## GitHub implementation checkpoint — 23 November 2026

- PR #550 (live EPL/Bundesliga source reconciliation and WorldCup26 rejection) merged to main as cfc91c10c421f9946debb43969862901f7033035. Tests workflow #45232338665 passed.
- PR #551 (add OpenLigaDB 2. Bundesliga endpoint to the daily quarantine collector) merged to main as d40f6b9bf0282e2cd6fb0609a8f1a43311e08c09. Tests workflow #45233786344 passed.
- The OpenLigaDB source switch remains ON with QUARANTINE_ONLY status. The daily collector requests six competitions, including 2. Bundesliga; no per-source operation allowlist is required under the public-accessibility policy. The next naturally scheduled run will verify the full-season 2. Bundesliga response and snapshot diff; no manual dispatch was used.
- Layer 4 remains IN PROGRESS; fixture accuracy evidence does not yet establish scheduled/live/postponed/cancelled lifecycle coverage or full 20-competition coverage.

## OpenLigaDB UEFA endpoint recheck — 23 November 2026

The live OpenLigaDB 2026 catalogue showed that the Champions League shortcut is `ucl2026`, not `ucl`; the old endpoint returned an empty array. The collector configuration and regression test have been corrected. The corrected UCL endpoint returns 32 records, all in group 1, last updated 27 August, and zero future-date candidates; it does not contain the official 24–25 November Matchday 5 schedule and is not qualified for upcoming UCL fixtures. The Europa League endpoint returned 144 season records (72 future-date candidates); its 18 Matchday 5 pairings and UTC kickoffs matched UEFA 18/18, but the rows were last updated 14 September. The Conference League endpoint returned 108 records (54 future-date candidates); its 18 Matchday 4 pairings and UTC kickoffs matched UEFA 18/18, but the rows were last updated 12 October. These are sample reconciliations only; freshness, full-season completeness, lifecycle states and repeat-run change detection remain unproven. OpenLigaDB remains quarantine-only and Layer 4 remains IN PROGRESS. Evidence: `docs/LAYER4_OPENLIGADB_UEFA_ENDPOINT_RECHECK_2026-11-23.md` and `diagnostics/layer4_openligadb_uefa_endpoint_recheck_2026-11-23.json`.


## Project-owner public-accessibility decision — 23 November 2026

The project owner has directed that public accessibility is blanket permission for OpenFooty use. Open-matchday's public GitHub CSV collector has therefore been re-enabled for **quarantine collection** across its 17 allowlisted target competitions. The source-control state is `QUARANTINE_ONLY` and the individual switch is ON; public accessibility grants blanket private-use permission. The existing twice-weekly schedule and two-runs-per-ISO-week budget remain in force; the next scheduled window is 25 November 2026 at 22:40 UTC (26 November 2026 01:40 EAT).

This is a collection activation, not a data-quality acceptance. No direct upstream provider requests are made. No technical access controls are bypassed. All observations remain private quarantine evidence for 30 days. The source's upstream declarations are retained as provenance metadata.

The three second-division datasets inspected on 23 November contain 290 Segunda rows, 260 Serie B rows and 191 Ligue 2 rows. Segunda and Serie B have no zero-time placeholders in that snapshot; Ligue 2 has 90/191 (47.1%) zero-time placeholders. The CSV schema lacks provider-native fixture IDs, timezone identifiers and explicit lifecycle states. These gaps keep canonical ingestion, training and prediction blocked until reconciliation and validation pass.

**Historical Open-matchday count: 17/20 (superseded).** Open-matchday is HELD/OFF; its 17-target capture is historical evidence only and no new collection is permitted. Saudi Pro League, completed FIFA World Cup 2026 and not-yet-scheduled AFCON 2027 finals remain outside this collector.


### 23 November 2026 — full 17-file public snapshot screen

All 17 allowlisted 2026/27 fixture CSVs were retrieved from the public Open-matchday GitHub repository and structurally parsed through the connected GitHub integration. This was an aggregate screening capture; raw CSV payloads were not retained.

- Total rows: **3,417** across 17 competition files.
- Date candidates after 23 November: **3,410**.
- Duplicate ordered date/home/away keys: **0**.
- Missing dates, home teams or away teams: **0**.
- Zero-time placeholders: **215** (Ligue 1: 62; Primeira Liga: 63; Ligue 2: 90).
- Blank time fields: **0**.
- The five-column schema still has no timezone identifier or explicit fixture lifecycle state. No UTC conversion or inferred lifecycle status was applied.
- The repository blob identifiers are Git SHA-1 object IDs, not SHA-256 payload hashes. The integrated collector must capture raw payload SHA-256 hashes in its private artifact on its next scheduled run.

Evidence: `diagnostics/open_matchday_17_competition_public_snapshot_screen_2026-11-23.json`.

Decision: the 17 competition files are present and structurally parseable, but remain quarantine-only. The 3,410 future-date candidates are not confirmed scheduled fixtures until official reconciliation; the 215 zero-time rows remain unresolved.


### 23 November 2026 — Saudi Pro League quarantine collector

SportsEvents24 is TECHNICAL_TEST_ONLY/OFF; its prior sample remains qualification evidence only, the recurring trigger is removed, and no new collection or artifact retention is permitted. The selected tournament ID is 5473 (Roshn Saudi League 2026/27). Duplicate catalogue ID 158003 is excluded because it returns the same nine fixtures with null timezone-confidence.

The 26–28 November Matchweek 13 sample matched the official SPL revised schedule **9/9** for ordered teams, date, UTC kickoff and venue. The API documents 100 requests/day/IP, 10/minute/IP, 100 rows/page and 5,000 rows/month/IP; the collector limits each run to a seven-day window, paginates within a five-page cap, waits at least 6.1 seconds between pages and stops on HTTP 429 without retrying. Raw JSON and SHA-256 hashes are stored in private 30-day quarantine artifacts.

The API exposes `category=upcoming/result`, not official scheduled/live/postponed/cancelled states. Row-level upstream lineage is absent. All records preserve provider fields and retain `lifecycle_status=unknown`; canonical ingestion, training and prediction remain disabled.

**Historical collection eligibility: 18/20 (superseded).** Open-matchday and SportsEvents24 are now excluded from active collection. The current active collection scope is 11/20 unique targets through OpenFootball/OpenLigaDB, and none is thereby model-ready.


## Saudi SPL public fixture mirror — 23 November 2026

The public TopMarx/spl GitHub mirror was measured as a fixtures-only candidate. Its 2026/27 CSV contained 306 rows and the next nine fixtures matched the official revised SPL calendar 9/9, but fantasy fixture IDs are not official SPL match numbers and the CSV has no venue or explicit lifecycle enum. Its repository licence is MIT for code only; the data remains property of SPL/providers and is subject to their terms. The source is now HELD/OFF; no new collection or downstream use is permitted. Saudi remains one competition in the 18/20 collection-eligibility count; this is an additional source, not an additional competition.


## 24 November 2026 — ESPN second-tier full-round qualification

ESPN `esp.2` returned all 11 fixtures in Segunda Matchday 16; the official RFEF schedule matched all 11 ordered pairings and kickoff instants. ESPN `ita.2` returned all 10 Serie B Matchday 13 fixtures; the official Lega B schedule matched all 10 pairings and kickoff instants after UTC-to-CET conversion. Both slugs are now configured for private quarantine collection. The adapter runs five competitions over a seven-day window (35 requests) and rejects any run exceeding 50 requests.

ESPN `fra.2` returned nine Ligue 2 Matchday 14 fixtures, with all nine ordered pairings matching the LFP round list. However, ESPN dates span 4, 5 and 7 December while the official LFP season-calendar PDF lists the nine fixtures on 4 December. Exact date/time reconciliation is unresolved; `fra.2` remains excluded from the adapter.

This does not change the unique target competition eligibility count: Segunda and Serie B were already within Open-matchday's 17-target quarantine set. It adds an independent source for two targets. The source remains QUARANTINE_ONLY; no canonical ingestion, training or prediction is enabled. The model readiness flags remain false.

Evidence: `docs/ESPN_SECOND_TIER_DISCOVERY_2026-11-24.md`, `diagnostics/espn_second_tier_qualification_2026-11-24.json`.
