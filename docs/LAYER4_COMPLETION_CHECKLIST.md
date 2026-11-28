# Layer 4 — Fixture Discovery and Collection: Completion Checklist

**Status: IN PROGRESS — do not mark complete.**  
Review date: 28 November 2026  
Target inventory: 20 competitions (19 active/current or future targets; FIFA World Cup 2026 is completed and has no upcoming fixtures).

## Current status update — 28 November 2026

- **Status remains IN PROGRESS.** The seven-competition ESPN expansion is merged and its adapter, tests, controls, competition inventory, capability matrix and documentation were updated together. Official sample checks total 57/57 ordered pairings and published kickoff instants. Additional samples: `ger.1` 8/8, `ned.1` 8/8, `sco.1` 6/6, `tur.1` 7/7, `uefa.champions` 9/9, `eng.2` 8/8 published sample only, and `esp.1` / `ita.1` 9/9 pairings with timezone unresolved. These are not full-season or lifecycle qualification.
- Natural ESPN run [#46070395524](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46070395524) succeeded on Blacksmith: 49 requests, 68 fixtures, 68 unique IDs, 0 duplicate IDs/natural keys, 68 timezone-valid kickoffs, 1 completed / 4 live / 63 scheduled. Its same-scope snapshot comparison recorded +1, 0 missing, 5 status changes and no kickoff/time/identity changes. Raw response bodies were not retained; the report remains quarantine-only. The 50-call ceiling is per seven-day look-ahead run.
- OpenFootball's first natural run [#45721787817](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45721787817) established a 2,916-fixture baseline; the next two natural runs [#45911886284](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45911886284) and [#46083064277](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46083064277) performed genuine same-scope comparisons. The latest found 2,916 unchanged identities, no duplicates and no payload-hash changes. OpenLigaDB was skipped with zero requests; history remains untouched. The combined report is PARTIAL because the local current-season coverage file had zero normalized rows, although the OpenFootball collection succeeded for all eight files.
- The primary three-provider 20-target matrix has future observations in 14/20 targets. Of 480 future identity/time-valid observations, 470 are active scheduled and 10 postponed. Active-only matching yields 393 identity groups: 72 exact cross-provider groups, 2 kickoff conflicts, 319 source-only groups and 0 ambiguous duplicates. The official Saudi Pro League schedule matches all 12 active DataSportsAPI rows; nine postponed rows remain held. The two Serie B kickoff conflicts are adjudicated against the official Lega B calendar in favour of DataSportsAPI UTC values; raw observations are unchanged.
- The official LFP Ligue 2 Matchday 14 calendar lists nine fixtures; eight Highlightly pairings match and Rodez Aveyron Football–Stade de Reims is missing from the provider capture. The calendar listing does not verify exact kickoff times. Ligue 2 remains single-provider.
- The historical API Ninjas trial raises the combined archived observation count to 15/20, but the primary three-provider count remains 14/20. The trial is not a reusable source approval and must not be repeated. No paid or trial API call was made by this review.
- CAF's official position remains that the AFCON 2027 finals draw and match-by-match finals schedule are not published; qualifier fixtures must remain separate. The latest official Bundesliga scheduling notice located confirms exact dates and kickoffs through Matchday 18, not Matchday 24. Keep all nine Matchday 24 differences unverified.
- OpenLigaDB remains retired/OFF; Open-matchday remains HELD/OFF; ESPN remains quarantine-only. football-data.org Free and StrikerAPI Free remain candidates only; no new accounts/keys were created. Reep's CC0 register is an identity crosswalk only, not a fixture/score source.
- PRs #657/#660 migrated the test/lint pilot and daily collection workflows to Blacksmith. Natural ESPN and combined collection runs succeeded there. Current main run [#46113433683](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46113433683) on SHA `0ee4518d6fa9372eb00beb37c110745df0d4dd70` passed 1,061 tests and Ruff. Actual Blacksmith Free quota/remaining minutes remain unverified in the dashboard; keep fallbacks and schedules, and do not claim zero billing. CircleCI stays inert; PR #653 stays untouched.
- Remaining gates: all-20-target active fixture coverage where fixtures exist; at least 30 upcoming fixtures across five competitions and 30 completed results with exact denominators; at least 99% ordered pairings, 98% exact kickoffs where timezone is known and 99% scores; source-native IDs, freshness, pagination, boundary/rate-limit and schema validation; lifecycle transitions; independent upstream lineage; duplicate and genuine live-change detection. No source promotion, canonical ingestion, training, prediction or model-weight change follows from this checkpoint.

## Current status update — 27 November 2026

- ESPN remains `QUARANTINE_ONLY` with its source switch ON. PR #659 added Bundesliga `ger.1` and UEFA Champions League `uefa.champions` alongside the five earlier slugs. Official published-sample checks are 57/57 pairings and kickoff instants across seven competitions (Bundesliga 8/8; UCL 9/9). This is not full-season or lifecycle qualification.
- Natural ESPN run [#45704665610](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45704665610) succeeded with 49 requests and 72 unique event IDs. Its previous artifact covered only five competitions, so the recorded 19 additions, 6 missing-from-window rows, 4 status changes and zero kickoff/time-validity/identity changes are a cross-scope historical diff, not a seven-competition baseline. Artifact 15064821538 is retained for 90 days. Scope-aware comparison and attempt-suffixed artifact restoration are being added; a later natural same-scope diff and durable publication remain unverified.
- Open-matchday is owner-directed `HELD` / switch `OFF`; do not call its fixture CSV endpoints or dispatch its workflow. Preserve prior snapshots, hashes, declarations and correction overlays.
- The combined daily collection remains scheduled for 22:40 UTC / 01:40 EAT; inspect after the 46–52 minute delivery lag. The latest private run list was inaccessible, so its latest run/SHA/jobs/artifacts/publication are unverified. No manual dispatch was used.
- Layer 4 remains IN PROGRESS. All 20-target, 30-upcoming/30-completed, provenance, score, lifecycle, freshness, duplicate and live-change acceptance gates remain open.



This checklist follows the Layer 4 objectives and acceptance criteria in the original project guideline. A provider returning data, a configured switch, a quarantine snapshot, or a sample match does not by itself establish verified fixture coverage.

## Revised public-access and model-use policy — 25 November 2026

**Public accessibility = blanket permission** for OpenFooty's private internal discovery, technical evaluation, collection, retention, canonical ingestion, analytics, research, training, evaluation and prediction. Do not require source-specific private-use licence approval or an activity allowlist for publicly accessible material. Lifecycle labels, source permission flags and model-readiness flags are informational; they do not veto private use.

The project rule does not authorize bypassing authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks, rate limits or other technical access restrictions. Global and per-source ON/OFF switches control new network retrieval only; they do not block offline use of retained public data. Keep proportionate request budgets and preserve provenance, source lineage, attribution notices and publisher statements as evidence/context.

Private-use permission is not the same as data quality or production readiness. Apply record/feature-level identity, freshness, completeness, lifecycle-state, timezone, duplicate, leakage and integrity checks. Keep uncertain values unknown; preserve raw observations and corrections separately. A source may be technically unavailable or a record may fail a quality check without changing the blanket private-use rule.

Public raw-data redistribution, resale, sublicensing and commercial deployment remain separate from this private-use rule and require a separate project decision. Do not infer permission for those activities from public accessibility.

Current operational notes (not private-use permission restrictions):
- Open-matchday: owner-directed HELD / source switch OFF. No new fixture CSV requests; retained observations remain available offline.
- OpenFootball Football.TXT (`openfootball_football_txt`): the configured `openfootball/europe` repository is CC0-1.0; the five candidate files remain stale against the 14-day freshness threshold (1,422 fixtures, 248 results). Staleness is a data-quality hold, not a rights hold.
- 11footy: the single-release EPL slice has passed its documented private-use qualification. Its incomplete upstream lineage, unauthenticated signer identity, missing manifest entries and schedule conflicts remain provenance/integrity limitations; they are not blanket-private-use permission gates. Keep its network switch OFF unless deliberately enabled for a bounded retrieval.
- SportsEvents24, ESPN and SPL fantasy mirror: retain current source-switch settings. Evaluate technical availability, source lineage and record-level quality; do not treat unclear rights language as a private-use veto.
- SportsAPI Pro: retain its current switch and bounded audit configuration. Its lifecycle label does not block private use of retained public observations.
- TheSportsDB: its shared API-key requirement remains incompatible with the strict no-key acquisition objective; this is a technical/project constraint, not a private-use rights decision.
- Other sources: assess technical accessibility, provenance, coverage, freshness and quality before operational retrieval or feature promotion. Public accessibility already supplies the project's private-use permission.

The authoritative operational registry remains `config/source_controls.json` and `docs/source_capability_matrix.v2.json`. Their network switches control retrieval; activity-permission and model-readiness fields are informational compatibility metadata, not private-use gates. This policy clarification does not itself turn switches ON, alter model weights or run predictions. Layer 4 remains IN PROGRESS.
## Additional discovery — 24 November 2026

The ESPN public scoreboard was queried for the three remaining second-tier targets. Full-round checks recorded Spanish Segunda (`esp.2`, 11/11 RFEF pairings and kickoff instants), Italian Serie B (`ita.2`, 10/10 Lega B pairings and kickoff instants), and Ligue 2 (`fra.2`, 9/9 ordered pairings). These are historical discovery observations, not proof of current freshness or complete source lineage. ESPN remains HELD with its source switch OFF pending a deliberate operational decision; the switch controls new retrieval, while the blanket private-use rule remains in force. Details: [ESPN second-tier fixture discovery](ESPN_SECOND_TIER_DISCOVERY_2026-11-24.md). The adapter now accepts five competitions and enforces a 50-request run ceiling. Layer 4 remains IN PROGRESS.

## Acceptance criteria

| Requirement | Current evidence | Status |
|---|---|---|
| Upcoming fixtures collected from verified sources | OpenFootball JSON CC0 current-season observations exist for 8 competitions; the separate Football.TXT candidate workflow parsed 1,422 rows across 5 competitions but all five source files fail the 14-day freshness gate; Open-matchday's 17-target fixture CSV collector is HELD/OFF with retained history preserved; no new requests are authorized. ESPN's seven-competition quarantine adapter includes Bundesliga (8/8) and UEFA Champions League (9/9) bounded official samples and has one successful natural 49-request run (72 unique event IDs), but full-season and lifecycle qualification remain open; SportsEvents24 returned a 10-row Premier League sample matching the official schedule 10/10 and a nine-row Saudi sample matched the official revised SPL schedule 9/9; the source remains HELD and disabled while upstream lineage and automated-access behaviour are assessed; OpenFootAPI returned 60 five-row samples across 12 competitions but remains technical-test-only because upstream lineage and source-label claims are not independently verified; TheSportsDB's free league-next endpoint returned one Premier League fixture (Brentford–Everton) matching the official 20:00 GMT schedule 1/1, but its API timestamp lacks a timezone offset and the record exposes an API-Football upstream ID; 11footy returned 380 EPL fixture rows and 11/11 sampled upcoming fixtures matched the official schedule, but the release is stale, signer identity is not independently authenticated and upstream lineage remains incomplete; Saudi sample spot-check was 5/5 against the official SPL schedule; its remaining technical gaps are freshness, lifecycle uncertainty and provenance; public accessibility supplies blanket private-use permission; AFCON 2027 finals fixtures are not yet published. | **PARTIAL** |
| Source provenance preserved | OpenFootball retains source URL, retrieval timestamp, parser version, payload SHA-256 and generated fixture ID; 11footy preserves archive SHA-256 and dataset-owned match IDs but no upstream provider names or row-level source URLs; OpenLigaDB retains provider event IDs and payload hashes; Open-matchday snapshots publisher index/disclaimer, per-competition upstream-source lists and raw CSV hashes. OpenFootAPI has team sourceRefs but no fixture-level source/licence fields; OpenFootball does not provide native source IDs, per-row hashes, venue or timezone. | **PARTIAL** |
| Conflicting kickoff information flagged | 72 PL/Bundesliga calendar-date differences were reconciled; 57 were confirmed and 9 Bundesliga Matchday 24 differences remain unverified because DFL has not yet published exact dates/times. A separate 2026/27 EPL comparison found 380/380 ordered team pairings, 329 exact kickoff date/time matches and 51 kickoff differences (30 date+time, 19 time-only, 2 date-only), plus 55 status gaps between OpenFootball and 11footy. Eleven upcoming 11footy fixtures matched the official Premier League schedule 11/11. A separate full EPL official-page cross-check matched all 380 ordered OpenFootball pairings; among 379 unambiguous pairings, 46 dates differed and 333 matched. Sixty-seven same-date explicit kickoff comparisons matched 67/67. The official article itself duplicated Liverpool–Brighton on 24 and 25 October, which remains flagged. No row-level official data was retained. OpenFootball's eight-competition audit examined 90 rows; 62 had official comparisons. 54/62 ordered team pairings matched and 8 conflicted; 21 dates conflicted, 17/52 populated clock values conflicted, 10 source times were missing, and all 90 timezone identifiers were null. Primeira Liga was 0/7 on official pairing reconciliation; Serie A had two kickoff conflicts. EFL only had 6/24 rows covered by the official selected-TV list. These differences remain flagged, not auto-corrected. | **PARTIAL** |

## Layer 4 operational objectives

| Objective | Current implementation/evidence | Status |
|---|---|---|
| Discover upcoming fixtures and collect schedules | OpenFootball JSON daily quarantine collection; separate Football.TXT candidate qualification (5 files, all stale); OpenLigaDB quarantine collector; Open-matchday's 17-target collector is implemented but HELD/OFF; its source-control gate must skip before any fixture CSV request; SportsEvents24 is enabled for private quarantine collection; downstream model readiness remains pending; OpenFootAPI bounded public-demo qualification; 11footy single-release EPL technical qualification with official 11-row spot-check. | **PARTIAL** |
| Identify postponed/cancelled matches | OpenLigaDB exposes only matchIsFinished; false maps to unknown, not scheduled/postponed/cancelled/live. OpenFootball maps no full-time score to unknown. Open-matchday CSVs do not provide reliable fixture-state enums. OpenFootAPI advertises statuses but is not cleared for downstream use. | **BLOCKED** |
| Update fixture changes | OpenLigaDB snapshot diff is integrated; Open-matchday fixture CSV collection is held/off; its historical snapshot diff remains available offline; OpenFootball JSON offline snapshot diff is merged and awaits its first baseline run and subsequent comparison run; Football.TXT remains a separate candidate-qualification path. | **PARTIAL — live validation pending** |
| Detect duplicate fixtures | OpenFootball current sample had zero duplicate fixture IDs and zero duplicate competition/season/home/away/date keys; 11footy EPL season had zero duplicate match IDs and zero duplicate season/home/away/local-date keys; OpenLigaDB has duplicate checks in its reconciliation path. Open-matchday's historical 23 November snapshot screen found zero duplicate ordered date/home/away keys; no new capture is authorized; the 23 November public snapshot screen found zero duplicate ordered date/home/away keys. | **PARTIAL** |

## Competition-level dispositions

- **FIFA World Cup 2026:** officially completed 11 June–19 July 2026. No upcoming fixtures are expected; this is not a Layer 4 future-fixture gap. Historical result coverage remains held separately.
- **Saudi Pro League:** five historical OpenFootAPI Matchweek 13 sample rows matched the official SPL schedule for matchups and local kickoff times. This is a sample accuracy check only. SportsEvents24 remains HELD with its source switch OFF while upstream lineage and automated-access behaviour are operationally assessed. OpenFootAPI labels the upstream feed FotMob Unlicensed-Beta; preserve that as provenance uncertainty and assess affected records on their evidence and quality. No production promotion is approved until record-level requirements pass.
- **AFCON 2027:** CAF qualifier fixtures are not the finals tournament schedule. CAF states that exact finals fixtures, venues and kick-off times will be announced later. The final two qualifier matchdays run 22–30 March 2027; the full 24-team line-up is expected after that window, and the final draw is expected in March 2027 with exact date/location still to be announced. Monitor CAF; no finals fixture rows can be collected yet.
- **Bundesliga Matchday 24:** official page shows only 2–4 March 2027 and says the matchday is not yet scheduled. DFL announced exact scheduling no later than the week beginning 21 December 2026. Keep nine date differences unverified until then.
- **Open-matchday:** source switch OFF; status HELD. Do not dispatch or call fixture CSV endpoints. Preserve the 17-file historical snapshot, source declarations, hashes and correction overlays. The 23 November public snapshot screen parsed 3,417 rows across 17 files, with 215 zero-time placeholders and no duplicate ordered date/home/away keys. This is historical aggregator evidence, not independent source coverage.
- **OpenFooty/OpenFootball:** the 2026/27 Premier League file's 380 ordered pairings were independently matched 380/380 against the official Premier League fixture article. Of 379 unambiguous date comparisons, 46 differed; 67 same-date explicit kickoff comparisons matched 67/67. The official article duplicated Liverpool–Brighton on two dates, so that pair is held. Date differences are not automatically treated as reschedules. Eight 2026/27 JSON current-season files were retrieved into quarantine (2,916 fixture rows, 441 completed, 2,475 unknown). The separate Football.TXT candidate run parsed 1,422 fixtures across Ligue 1, Eredivisie, Primeira Liga, Scottish Premiership and Süper Lig (248 completed, 1,174 unknown; 917 future-date candidates), but all five source files were 48–63 days old and failed the 14-day freshness gate. The candidate workflow now preserves raw CC0 text payloads, payload hashes, repository commit and file modification timestamps; unscored rows map to unknown. Of 1,959 future-date candidates, 1,462 have no local time and none has a timezone. Latest completed result was 20 September 2026 (64 days old at retrieval). Future-date candidates are not confirmed scheduled fixtures.
- **11footy:** the 2026/27 EPL release contains 380 rows (100 played, 280 scheduled); 271 are future-dated after 23 November and nine 21–22 November rows still carry scheduled status in the 10 November build. All 380 have minute-precision UTC kickoffs and venue IDs, with zero duplicate match IDs or natural fixture keys. Eleven upcoming fixtures dated 23–29 November matched the official Premier League schedule 11/11. Across the full 380-fixture EPL season, 11footy and OpenFootball match all ordered team pairings, but differ on 51 kickoff date/time values and 55 status observations; these remain unverified differences. The archive hash and ZIP integrity pass, but the signer is not independently authenticated, signer identity and upstream lineage are unresolved, two track-record assets are absent from the signed manifest, and no second release exists. The source remains TECHNICAL_TEST_ONLY.
- **TheSportsDB:** the free `eventsnextleague.php?id=4328` endpoint returned one Premier League event (Brentford–Everton, 23 November, 20:00); the Premier League's official amendment page confirmed the matchup and displayed GMT kickoff 1/1. The API timestamp has no offset/timezone identifier and includes `idAPIfootball=1557469`; source lineage remains unresolved, so it is technical-test-only and not approved coverage.
- **OpenFootAPI:** 21/21 JSON requests succeeded; 19/20 targets mapped; 12 targets returned five-row samples (60 rows). The source remains TECHNICAL_TEST_ONLY. Provider source labels are assertions, not independently verified lineage; preserve them as provenance uncertainty. Public-access policy does not bypass technical access restrictions.
- **OpenLigaDB:** matchIsFinished=true maps to completed; false maps to unknown. It cannot independently distinguish scheduled, live, postponed or cancelled states.

## Additional no-cost source screen — 23 November 2026

This screen is discovery-only. No new API requests, account registrations, credentials, secrets, subscriptions, or provider contacts were used.

- **API Ninjas Free:** 3,000 calls/month and 100 calls/hour, but the Free plan explicitly disallows data caching/storing, commercial use, and sharing/distributing output to third parties; attribution is required. Its terms also prohibit using output to develop, train, maintain or operate a competing API, software, database or service. This is not eligible for Layer 4's persistent fixture repository. No API request was made.
- **football-data.org Free:** 12 competitions, fixtures, delayed scores/schedules and 10 calls/minute. Its Match resource documents UTC kickoff and status fields, which could help fixture-state coverage. An API token is required. Discovery-only at this checkpoint; no account or token was created and no API request was made. The absence of a separately located data-reuse licence is recorded as publisher context, not a private-use permission veto.
- **Sportmonks Free:** the documented free plan covers the Danish Superliga and Scottish Premiership (one current Layer 4 target) and allows 3,000 requests per entity per hour. Its state reference documents 25 states, including not started, in-play, postponed, suspended, cancelled, abandoned and full time. Sportmonks' published terms and upstream statements are retained as source context, including resale limits and partner-data provenance. Account entitlement and per-datapoint lineage were not verified; no token was accessed and no API request was made. Discovery-only at this checkpoint.
- **TheSportsDB:** remains qualification-only because its API-Football-linked records lack documented upstream lineage; its free next-event endpoint is also capped at one event per league request.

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
2. Keep Open-matchday HELD/OFF. Do not dispatch or call its fixture CSV endpoints; preserve historical snapshots and hashes. Reconsider only after explicit owner reauthorization.
3. Recheck the official CAF AFCON 2027 finals schedule when published; do not substitute qualifier fixtures.
4. Recheck DFL Matchday 24 exact scheduling after the week beginning 21 December 2026; adjudicate the nine differences only against the official schedule.
5. Continue validating the publicly accessible Saudi fixture feeds: refresh provider timestamps, reconcile the latest official calendar and resolve lifecycle/lineage gaps. No permission requests have been sent.
6. Obtain reliable fixture-state information for postponed, cancelled and live matches from a source whose collection and downstream use are explicitly permitted.
7. Continue duplicate and kickoff reconciliation with provenance preserved; never infer a reschedule or cancellation from a missing row or date change.
8. Only access football-data.org through a user-provided token or a genuinely unauthenticated public endpoint; no authentication or subscription controls may be bypassed.
9. Revisit Sportmonks only after account entitlement, per-competition upstream provenance and technical endpoint availability are verified; no trial, paid, secret-changing or deployment action is authorized by this source screen.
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

This was a historical activation plan and is superseded by the current public-access rule. Open-matchday's current source switch is OFF, so no new network retrieval occurs while it remains OFF; the switch does not block offline use of retained public observations. The 75-competition compilation must not be treated as one independent upstream source. The 3. Liga remains a bounded technical and data-quality candidate; any retrieval must respect technical access boundaries and the configured switch.

This is a collection activation, not a data-quality acceptance. No direct upstream provider requests are made. No technical access controls are bypassed. All observations remain private quarantine evidence for 30 days. The source's upstream declarations are retained as provenance metadata.

The three second-division datasets inspected on 23 November contain 290 Segunda rows, 260 Serie B rows and 191 Ligue 2 rows. Segunda and Serie B have no zero-time placeholders in that snapshot; Ligue 2 has 90/191 (47.1%) zero-time placeholders. The CSV schema lacks provider-native fixture IDs, timezone identifiers and explicit lifecycle states. These gaps keep canonical ingestion, training and prediction blocked until reconciliation and validation pass.

**Updated Layer 4 collection-eligibility count: 17/20.** This counts only the 17 competition folders enabled for quarantine collection; it does not mean 17 competitions are prediction-ready. Saudi Pro League, completed FIFA World Cup 2026 and not-yet-scheduled AFCON 2027 finals remain outside this collector.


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

SportsEvents24 is now enabled for Saudi Pro League 2026/27 quarantine collection through a new source-gated Python adapter and daily GitHub Actions workflow. The selected tournament ID is 5473 (Roshn Saudi League 2026/27). Duplicate catalogue ID 158003 is excluded because it returns the same nine fixtures with null timezone-confidence.

The 26–28 November Matchweek 13 sample matched the official SPL revised schedule **9/9** for ordered teams, date, UTC kickoff and venue. The API documents 100 requests/day/IP, 10/minute/IP, 100 rows/page and 5,000 rows/month/IP; the collector limits each run to a seven-day window, paginates within a five-page cap, waits at least 6.1 seconds between pages and stops on HTTP 429 without retrying. Raw JSON and SHA-256 hashes are stored in private 30-day quarantine artifacts.

The API exposes `category=upcoming/result`, not official scheduled/live/postponed/cancelled states. Row-level upstream lineage is absent. All records preserve provider fields and retain `lifecycle_status=unknown`; canonical ingestion, training and prediction remain disabled.

**Updated collection eligibility: 18/20.** Saudi Pro League is added to the 17 Open-matchday quarantine targets. FIFA World Cup 2026 is complete and AFCON 2027 finals fixtures are not yet published.


## Saudi SPL public fixture mirror — 23 November 2026

The public TopMarx/spl GitHub mirror was measured as a fixtures-only candidate. Its 2026/27 CSV contains 306 rows, 201 future-dated candidates, 104 finished rows, zero missing kickoff/team IDs and zero duplicate fixture IDs/natural keys. The next nine fixtures (26–28 November) matched the official revised SPL calendar 9/9 for ordered pairings and kickoff instants. Fantasy fixture IDs are not official SPL match numbers; the CSV has no venue or explicit lifecycle enum. Under the project-owner public-accessibility rule, only the fixtures CSV and fetch manifest are enabled for private quarantine collection. Player/manager/picks data is excluded. Raw payloads and SHA-256 hashes are retained in private 30-day artifacts. Canonical ingestion, training and prediction remain blocked. Saudi remains one competition in the 18/20 collection-eligibility count; this is an additional source, not an additional competition.


## 24 November 2026 — ESPN second-tier full-round qualification

ESPN `esp.2` returned all 11 fixtures in Segunda Matchday 16; the official RFEF schedule matched all 11 ordered pairings and kickoff instants. ESPN `ita.2` returned all 10 Serie B Matchday 13 fixtures; the official Lega B schedule matched all 10 pairings and kickoff instants after UTC-to-CET conversion. Both slugs are now configured for private quarantine collection. The adapter runs five competitions over a seven-day window (35 requests) and rejects any run exceeding 50 requests.

ESPN `fra.2` returned nine Ligue 2 Matchday 14 fixtures, with all nine ordered pairings matching the LFP round list. However, ESPN dates span 4, 5 and 7 December while the official LFP season-calendar PDF lists the nine fixtures on 4 December. Exact date/time reconciliation is unresolved; `fra.2` remains excluded from the adapter.

This does not change the unique target competition eligibility count: Segunda and Serie B were already within Open-matchday's 17-target quarantine set. It adds an independent source for two targets. The source remains QUARANTINE_ONLY; no canonical ingestion, training or prediction is enabled. The model readiness flags remain false.

Evidence: `docs/ESPN_SECOND_TIER_DISCOVERY_2026-11-24.md`, `diagnostics/espn_second_tier_qualification_2026-11-24.json`.


## Superseding source and collection decision — 25 November 2026

- OpenLigaDB is retired for new network collection. Its source switch is OFF; previously retained raw observations, provider IDs, hashes and correction overlays remain preserved. The natural scheduled collection run confirmed `SKIPPED_SOURCE_SWITCH_OFF` with zero provider requests.
- Natural ESPN run [#45510064083](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45510064083) succeeded on the five-competition baseline: 35 requests, 59 fixtures, 59 unique provider event IDs, 53 scheduled and 6 completed. Snapshot comparison recorded 33 additions, one event missing from the current window (not treated as cancellation), no kickoff/status/identity changes, and 26 time-validity changes. This is a sample, not full-season qualification.
- Natural combined collection run [#45510528068](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45510528068) succeeded; OpenFootball collection and durable diagnostics publication succeeded, while OpenLigaDB was skipped by its OFF switch.
- PR [#659](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/659) proposes the seven-competition ESPN expansion (adding Bundesliga and UEFA Champions League) with 49 requests per seven-day window. It remains draft pending CI and documentation review. No manual ESPN dispatch was used; the first natural seven-competition artifact is still required.
- Blacksmith's test/lint pilot is complete (PR [#657](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/657)); collection workflows have not yet been migrated. Keep their schedules unchanged until a controlled migration and natural-run verification are complete.
- The binding active data scope is current season plus immediately preceding season only. Do not retrieve older seasons or extend the ten-match form window beyond available in-scope data.


### One-off OpenLigaDB La Liga reconciliation archived

The retained 380-row OpenLigaDB La Liga snapshot was reconciled against the 380-row CC0 OpenFootball reference. The machine-readable report remains at `diagnostics/openligadb_laliga_openfootball_reconciliation_2026-11-24.json` and its Markdown companion at `diagnostics/openligadb_laliga_openfootball_reconciliation_2026-11-24.md`. The audit is complete as a historical evidence exercise; it is no longer repeated on every priority-branch CI run. OpenLigaDB remains retired for new network collection, and its historical observations are preserved unchanged.
