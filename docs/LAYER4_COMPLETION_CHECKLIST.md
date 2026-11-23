# Layer 4 — Fixture Discovery and Collection: Completion Checklist

**Status: IN PROGRESS — do not mark complete.**  
Review date: 23 November 2026  
Target inventory: 20 competitions (19 active/current or future targets; FIFA World Cup 2026 is completed and has no upcoming fixtures).

This checklist follows the Layer 4 objectives and acceptance criteria in the original project guideline. A provider returning data, a configured switch, a quarantine snapshot, or a sample match does not by itself establish verified fixture coverage.

## Acceptance criteria

| Requirement | Current evidence | Status |
|---|---|---|
| Upcoming fixtures collected from verified sources | OpenFootball JSON CC0 current-season observations exist for 8 competitions; the separate Football.TXT candidate workflow parsed 1,422 rows across 5 competitions but all five source files fail the 14-day freshness gate; Open-matchday has 17 target folders identified from publisher metadata, but fixture CSV retrieval is HELD because upstream terms and row-level lineage are unresolved; SportsEvents24 returned a 10-row Premier League sample matching the official schedule 10/10 and a nine-row Saudi sample matched the official revised SPL schedule 9/9, but no reuse licence or upstream lineage is documented; OpenFootAPI returned 60 five-row samples across 12 competitions but remains technical-test-only and upstream rights are unresolved; 11footy returned 380 EPL fixture rows and 11/11 sampled upcoming fixtures matched the official schedule, but the release is stale and upstream rights/signature identity remain unresolved; Saudi sample spot-check was 5/5 against the official SPL schedule but reuse rights remain held; AFCON 2027 finals fixtures are not yet published. | **PARTIAL** |
| Source provenance preserved | OpenFootball retains source URL, retrieval timestamp, parser version, payload SHA-256 and generated fixture ID; 11footy preserves archive SHA-256 and dataset-owned match IDs but no upstream provider names or row-level source URLs; OpenLigaDB retains provider event IDs and payload hashes; Open-matchday snapshots publisher index/disclaimer, per-competition upstream-source lists and raw CSV hashes. OpenFootAPI has team sourceRefs but no fixture-level source/licence fields; OpenFootball does not provide native source IDs, per-row hashes, venue or timezone. | **PARTIAL** |
| Conflicting kickoff information flagged | 72 PL/Bundesliga calendar-date differences were reconciled; 57 were confirmed and 9 Bundesliga Matchday 24 differences remain unverified because DFL has not yet published exact dates/times. A separate 2026/27 EPL comparison found 380/380 ordered team pairings, 329 exact kickoff date/time matches and 51 kickoff differences (30 date+time, 19 time-only, 2 date-only), plus 55 status gaps between OpenFootball and 11footy. Eleven upcoming 11footy fixtures matched the official Premier League schedule 11/11. OpenFootball's eight-competition audit examined 90 rows; 62 had official comparisons. 54/62 ordered team pairings matched and 8 conflicted; 21 dates conflicted, 17/52 populated clock values conflicted, 10 source times were missing, and all 90 timezone identifiers were null. Primeira Liga was 0/7 on official pairing reconciliation; Serie A had two kickoff conflicts. EFL only had 6/24 rows covered by the official selected-TV list. These differences remain flagged, not auto-corrected. | **PARTIAL** |

## Layer 4 operational objectives

| Objective | Current implementation/evidence | Status |
|---|---|---|
| Discover upcoming fixtures and collect schedules | OpenFootball JSON daily quarantine collection; separate Football.TXT candidate qualification (5 files, all stale); OpenLigaDB quarantine collector; Open-matchday fixture CSV collection is held behind a source-control gate; SportsEvents24 is technical-test-only with no downstream use; OpenFootAPI bounded public-demo qualification; 11footy single-release EPL technical qualification with official 11-row spot-check. | **PARTIAL** |
| Identify postponed/cancelled matches | OpenLigaDB exposes only matchIsFinished; false maps to unknown, not scheduled/postponed/cancelled/live. OpenFootball maps no full-time score to unknown. Open-matchday CSVs do not provide reliable fixture-state enums. OpenFootAPI advertises statuses but is not cleared for downstream use. | **BLOCKED** |
| Update fixture changes | OpenLigaDB snapshot diff is integrated; Open-matchday diff is integrated; OpenFootball JSON offline snapshot diff is merged and awaits its first baseline run and subsequent comparison run; Football.TXT remains a separate candidate-quarantine path. | **PARTIAL — live validation pending** |
| Detect duplicate fixtures | OpenFootball current sample had zero duplicate fixture IDs and zero duplicate competition/season/home/away/date keys; 11footy EPL season had zero duplicate match IDs and zero duplicate season/home/away/local-date keys; OpenLigaDB and Open-matchday have duplicate checks in their reconciliation paths. Expanded 17-target Open-matchday run is pending. | **PARTIAL** |

## Competition-level dispositions

- **FIFA World Cup 2026:** officially completed 11 June–19 July 2026. No upcoming fixtures are expected; this is not a Layer 4 future-fixture gap. Historical result coverage remains held separately.
- **Saudi Pro League:** five OpenFootAPI Matchweek 13 sample rows matched the official SPL schedule for matchups and local kickoff times. This is a sample accuracy check only. SPL terms require written permission for automated collection/reuse; OpenFootAPI labels the upstream feed FotMob Unlicensed-Beta. No production use is approved.
- **AFCON 2027:** CAF qualifier fixtures are not the finals tournament schedule. CAF states that exact finals fixtures, venues and kick-off times will be announced later. The final two qualifier matchdays run 22–30 March 2027; the full 24-team line-up is expected after that window, and the final draw is expected in March 2027 with exact date/location still to be announced. Monitor CAF; no finals fixture rows can be collected yet.
- **Bundesliga Matchday 24:** official page shows only 2–4 March 2027 and says the matchday is not yet scheduled. DFL announced exact scheduling no later than the week beginning 21 December 2026. Keep nine date differences unverified until then.
- **Open-matchday:** 17 of 20 target folders are configured in QUARANTINE_ONLY mode, maximum two collection runs per ISO week. Expanded capture is pending; next eligible run is 30 November 2026 at 05:17 UTC (08:17 EAT). The source publisher's disclaimer says upstream terms apply; ESPN and FixtureDownload restrictions remain material.
- **OpenFooty/OpenFootball:** eight 2026/27 JSON current-season files were retrieved into quarantine (2,916 fixture rows, 441 completed, 2,475 unknown). The separate Football.TXT candidate run parsed 1,422 fixtures across Ligue 1, Eredivisie, Primeira Liga, Scottish Premiership and Süper Lig (248 completed, 1,174 unknown; 917 future-date candidates), but all five source files were 48–63 days old and failed the 14-day freshness gate. The candidate workflow now preserves raw CC0 text payloads, payload hashes, repository commit and file modification timestamps; unscored rows map to unknown. Of 1,959 future-date candidates, 1,462 have no local time and none has a timezone. Latest completed result was 20 September 2026 (64 days old at retrieval). Future-date candidates are not confirmed scheduled fixtures.
- **11footy:** the 2026/27 EPL release contains 380 rows (100 played, 280 scheduled); 271 are future-dated after 23 November and nine 21–22 November rows still carry scheduled status in the 10 November build. All 380 have minute-precision UTC kickoffs and venue IDs, with zero duplicate match IDs or natural fixture keys. Eleven upcoming fixtures dated 23–29 November matched the official Premier League schedule 11/11. Across the full 380-fixture EPL season, 11footy and OpenFootball match all ordered team pairings, but differ on 51 kickoff date/time values and 55 status observations; these remain unverified differences. The archive hash and ZIP integrity pass, but the signer is not independently authenticated, upstream rights/lineage are unresolved, two track-record assets are absent from the signed manifest, and no second release exists. The source remains TECHNICAL_TEST_ONLY.
- **OpenFootAPI:** 21/21 JSON requests succeeded; 19/20 targets mapped; 12 targets returned five-row samples (60 rows). The source remains TECHNICAL_TEST_ONLY. Provider source labels are assertions, not independently verified rights; FotMob and FixtureDownload/Football-Data upstream restrictions remain unresolved.
- **OpenLigaDB:** matchIsFinished=true maps to completed; false maps to unknown. It cannot independently distinguish scheduled, live, postponed or cancelled states.

## Required next evidence

1. Inspect the next two daily OpenFootball runs: first run must establish a baseline; second run must produce a real comparison. Verify openfootball_fixture_change_report.json.
2. Inspect the expanded 17-target Open-matchday quarantine run after 30 November 2026 05:17 UTC. Validate all per-file source metadata and hashes; do not promote the data.
3. Recheck the official CAF AFCON 2027 finals schedule when published; do not substitute qualifier fixtures.
4. Recheck DFL Matchday 24 exact scheduling after the week beginning 21 December 2026; adjudicate the nine differences only against the official schedule.
5. Find a source with documented rights for Saudi Pro League fixtures, or retain the current held/manual-reference disposition. No permission requests have been sent.
6. Obtain reliable fixture-state information for postponed, cancelled and live matches from a source whose collection and downstream use are explicitly permitted.
7. Continue duplicate and kickoff reconciliation with provenance preserved; never infer a reschedule or cancellation from a missing row or date change.

## Non-promotion guardrails

- TECHNICAL_TEST_ONLY, ASSESSMENT_REQUIRED, QUARANTINE_ONLY and HELD are distinct states; do not promote a source solely to improve competition coverage.
- No restricted upstream source is activated for canonical ingestion, redistribution, training or prediction.
- No permission requests or third-party outreach are sent.
- All unknown statuses, absent timezones, missing native IDs and unresolved kickoff differences remain explicitly unknown/unverified.
