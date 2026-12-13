# Priority execution audit — Layers 4, 7 and 8

**Review date:** 27 November 2026  
**Last updated:** 27 November 2026, 15:30 UTC  
**Status:** Natural-run review completed; provider qualification remains in progress  
**Machine-readable evidence:** `data/verification/priority_execution_layer4_7_8_2026-11-27.json`

## Executive outcome

This review advances the specialist-source programme by inspecting the first natural Football Charts fixture probe, comparing its fixture observations with retained DataSportsAPI, Highlightly and football-data.org artifacts, and consolidating the current Layer 7 and Layer 8 evidence.

- **Layer 4:** Football Charts remains a complementary candidate and the 90-unique-fixtures/day target is unmet. Its public developer documentation now explicitly states UTC; PR #841 implements derived UTC normalization for future probes while preserving raw values. The 27 November artifact predates that code change, and broader cross-competition empirical checks remain open. The offline overlap still finds 87 distinct Football Charts fixtures in at least one retained comparator artifact.
- **Layer 8:** DataSportsAPI still has one squad snapshot across 14 sampled teams/competitions. FPL now has two verified snapshots: 674/674 player records match; six status/chance transitions and three news-timestamp changes are observed; 283/674 news timestamps remain missing. PR #843 adds an aggregate-only comparison step to the next natural collection.
- **Layer 7:** The retained DataSportsAPI sample remains 1,433 observations / 50 native keys. PR #842 consolidated six official fixture audits across six competitions: 33 comparison records (26 exact, one rounding match, six conflicts) and 61 scalar values (50 exact, two rounding matches, nine conflicts). The ten-fixture target remains open.
- No new provider was qualified. No canonical ingestion, feature activation, training, prediction, imputation or weight change occurred.

## 1. Layer 4 — fixture-source comparison

### 1.1 Football Charts natural scheduled run

Workflow: [#45958438700](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45958438700)  
Artifact: `15179523589`  
Artifact SHA-256: `1dcefeedbebab60a43096880de9c67183e523b6f2b3afd3b7168bf1ab38bbb2d`

The 27 November scheduled probe completed all 15 no-key league requests successfully.

| Measure | Observed |
|---|---:|
| Successful league responses | 15/15 |
| Total fixture rows | 253 |
| Unique provider fixture keys | 253 |
| Duplicate rows | 0 |
| Fixtures in 27 Nov–3 Dec source-calendar window | 134 |
| Days with at least one fixture | 7/7 |
| Peak daily count | 53 |
| Days reaching 90 fixtures | 0 |
| Rows with verified `kickoff_utc` | 0/253 |

The next-seven-date distribution was 13, 53, 40, 7, 1, 16 and 4 fixtures. The endpoint also returned five target competitions outside its catalogue: UEFA Champions League, UEFA Europa League, UEFA Conference League, FIFA World Cup and AFCON.

The captured 27 November response supplied `match_date` and `time` but no provider-native `kickoff_utc`. A subsequent first-party documentation check established that the API publishes an API-wide UTC contract. PR [#841](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/841) implements a derived normalized UTC value for subsequent probes while preserving raw source values and distinguishing provider-native from derived fields. The 27 November artifact predates that change and is not rewritten. A separate official-club sample check supports UTC semantics for three fixtures across three countries: Southampton–Middlesbrough (official 20:00 GMT; Football Charts 20:00), FC Groningen–Willem II (official 20:00 CET; Football Charts 19:00 UTC), and Venezia–Bologna (official 20:45 CET; Football Charts 19:45 UTC). This is useful empirical corroboration, but three checks do not independently validate every competition. The documented UTC contract supports normalization; malformed or missing date/time values remain unassigned. Football Charts remains a complementary candidate, not a canonical fixture source. Its free tier remains for private research/qualification, not public app deployment. Its model probabilities were not used.

Official schedule evidence:
- Southampton FC: https://www.southamptonfc.com/en/news/article/match-pack-saints-vs-middlesbrough-nov (20:00 GMT)
- FC Groningen / Willem II: https://www.fcgroningen.nl/wedstrijd/fc-groningen-vs-willem-ii-4/ and https://www.willem-ii.nl/artikel/verkoopinformatie-fc-groningen-willem-ii (20:00 local CET)
- Venezia FC: https://www.veneziafc.it/news/date-e-orari-dalla-13-alla-19-giornata-di-serie-a (20:45 local CET)

Raw payloads and the dated report are retained by the workflow on the private `source-archive` and `diagnostics-reports` branches:
- `source-archive/football-charts/fixtures/2026-11-27/`
- `diagnostics/football-charts/fixtures_2026-11-27_run_45958438700.json`
- `diagnostics/football-charts/fixtures_2026-11-27_run_45958438700.md`

### 1.2 Offline overlap with general sources

Comparison artifact: [free-tier qualification run #45939359065](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45939359065)  
Artifact: `15172465291`  
Artifact SHA-256: `7682feaebd0404eff008c8803f7dd73643a18dfb2b6fa292bbb74729fd914bb9`

The retained qualification report contained 64 DataSportsAPI, 150 Highlightly and 90 football-data.org future target observations. The offline comparison was restricted to 27 November–3 December and used exact source date, ordered home/away teams, competition mapping and conservative normalization of Unicode/punctuation plus common FC/AFC/CF tokens. It did not use fuzzy matching or create entity links.

| Comparator | Exact competition/team/date matches | HH:MM equal to provider timestamp |
|---|---:|---:|
| DataSportsAPI | 20 | 20/20 |
| Highlightly | 86 | 86/86 |
| football-data.org | 13 | 13/13 |

Across the three sources, **87 distinct Football Charts fixtures** matched at least one retained provider artifact: 59 matched one provider, 24 matched two, and four matched all three. Forty-seven of the 134 Football Charts fixtures in the seven-date window did not match these particular provider artifacts.

All 119 source-to-source comparisons had identical `HH:MM` strings. The three official-club checks independently support the UTC interpretation for those sample fixtures, but do not prove the endpoint's timezone contract across every league. No bulk conversion or canonical kickoff assignment is made. The 47 unmatched rows are not proven omissions: provider pagination, competition coverage and retrieval windows differ.

The football-data.org source is already enabled for bounded private quarantine collection through its existing GitHub Actions secret; it returned 90 future target observations across nine target competitions in the 27 November natural qualification run. Its per-record upstream lineage remains unestablished, so it is not counted as a proven independent upstream origin.

### 1.3 Layer 4 decision

- Keep Football Charts as a complementary private research feed.
- Keep football-data.org in the existing bounded scheduled qualification workflow.
- Continue DataSportsAPI and Highlightly under their current request caps and natural-run schedule.
- Use ESPN as a separate direct scoreboard candidate where configured; do not count aggregator mirrors as independent origins.
- Do not promote any Football Charts row until official schedule reconciliation establishes exact competition, ordered teams, kickoff timezone/instant and lifecycle.
- Keep the aggregate 20-competition and daily unique-fixture target open. Provider observations are not unique fixtures, and the current evidence does not establish 90 unique fixtures per day across 20 competitions.

## 2. Layer 8 — player information and availability

### 2.1 DataSportsAPI squad snapshot

Workflow: [#45955383797](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45955383797)  
Artifact: `15179070900`

The snapshot sampled 14 teams across 14 competitions and returned 403 unique player IDs, 34 injury records (29 `out`, five `dayToDay`) and one suspension entry.

- 17 of 34 injury updates were older than seven days.
- Six were older than 14 days; three were older than 30 days.
- The oldest update was 78.46 days old.
- 369 players had no injury object. They remain UNKNOWN/NOT_REPORTED, not available.
- The one suspension entry ended on 27 November; no active state after that date is inferred.

This is one team per sampled competition, not full-team coverage or a repeated availability history. It is not sufficient to estimate player impact.

### 2.2 FPL prospective snapshot archive

Workflow: [#45912518009](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45912518009)  
Artifact: `15160283727`

The archive contains two snapshots, 20 Premier League teams and 674 unique player IDs. In the latest snapshot, 283/674 records lacked a `news_added` timestamp. The feed is Premier League-only; it cannot fill availability gaps in the other target competitions.

#### Two-snapshot comparison — PR #843

The snapshots are 86,545 seconds apart. All 674 player records match across both snapshots; no records were added or removed. Six records changed status and next-round chance codes; three also had a changed `news_added` timestamp. Season minutes and starts did not change. Both snapshots have 283 missing news timestamps, zero future-dated news timestamps and zero validation errors. The aggregate report does not expose player names, IDs or free-text news. These are FPL observations, not official injury confirmations or guaranteed match availability.

PR [#843](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/843) adds a reusable verifier/comparator that runs after the next natural FPL collection without extra source requests. The next run is scheduled for 27 November at 23:00 UTC (28 November 02:00 EAT).

### 2.3 Specialist-source direction

Sportmonks documents a `sidelined` include with injury/suspension category, player, start/end dates, games missed and type, plus historical sidelined history. It is a promising specialist extension, but it is not currently registered as an OpenFooty-Data-Engine source. It should be added only as a separately identified adapter if an accessible project credential is already available; preserve raw IDs, update timestamps and validity intervals.

The next DataSportsAPI standings/squad snapshot is scheduled for 28 November at 04:00 UTC (07:00 EAT). Compare it with the 27 November sample only after confirming comparable team/competition scope and timestamps. Build repeated snapshots first; no player-impact formula is ready.

## 3. Layer 7 — match statistics

### 3.1 Existing DataSportsAPI evidence

Workflow: [#45956895120](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45956895120)  
Artifact: `15178948035`  
Artifact SHA-256: `ab82c084cabbb1930b29e19f0c7481c6223fe60c7b3c0f2ab885357d0b3b7eba`

The 11 retained raw responses contain 1,433 nested statistic observations across 50 provider-native metric keys. All 11 raw payload hashes verify. The data covers three periods (`all`, `period1`, `period2`) and seven groups (match overview, shots, attack, passes, duels, defending and goalkeeping).

#### Consolidated official validation — PR #842

The consolidated ledger now covers six unique fixtures across six competitions. It records 33 metric/period/scope comparison records: 26 exact, one documented rounding match and six conflicts. At scalar-value level, 61 values were compared: 50 exact, two rounded matches and nine conflicts. The denominators are deliberately separate; match-total checks and home/away scalar values are not conflated. The Newcastle–Arsenal FPL addendum is deduplicated under the same fixture identity.

Key retained conflicts remain visible: Napoli–Torino possession/xG/total shots; St. Pauli–Bochum yellow-card home/away split; Tenerife–Mallorca one-count home pass discrepancy. No raw provider values are overwritten. Excluded fields are not treated as agreement or conflict.

Layer 7 still needs at least ten fixtures across five competitions and five comparable metric families. The current six-fixture sample spans six competitions but remains below the fixture target. Continue from retained raw artifacts and official match centres before spending additional provider calls. Keep metric definitions, period, unit and home/away side explicit. Do not infer equivalence between similarly named metrics or overwrite conflicts.

### 3.2 BigBallsData candidate

The public documentation advertises free endpoints for stored match statistics, match statistics, lineups and player season statistics. The documented routes include:
- `/v1/stored/matches/:id/stats`
- `/v1/matches/:id/statistics`
- `/v1/stored/matches/:id/lineups`
- `/v1/players/:id/stats?sport=football`

The API requires a bearer key. The site advertises 1,000 free requests/day, but its own freshness section says team match statistics were last ingested 16 September 2026 and player season statistics 15 September 2026. Expected-goals fields require the Solo plan or above. No account or key was created, and no API call was made.

Decision: keep BigBallsData as a candidate for later technical testing, but do not treat its documented field list as current coverage. Its published statistics freshness is too old to support current pre-match features without a fresh response check. Football Charts per-match advanced statistics are paid and are not part of the no-spend path.

The next DataSportsAPI match-statistics snapshot is scheduled for 28 November at 04:30 UTC (07:30 EAT).

## 4. Next execution order

1. **28 November natural fixture run:** inspect date-balanced DataSportsAPI/Highlightly pagination, football-data.org capture, source-only fixtures, unique reconciled fixture groups, 20-competition activity, lifecycle states and artifact publication. Do not manually dispatch.
2. **28 November natural availability snapshots:** inspect DataSportsAPI squads and FPL status changes; measure freshness, missing timestamps and comparable team coverage. Compare a small stratified sample with official club/league injury publications.
3. **28 November natural statistics snapshot:** inspect the DataSportsAPI statistics artifact and add official comparisons from already-retained fixtures. Expand metric families only where official sources publish comparable values.
4. **BigBallsData:** defer endpoint calls until a current data timestamp can be verified and a project key is available without paid access. Do not create an account or buy a plan as part of this pass.
5. **Capability matrix:** update observed coverage by competition, field, provider, freshness and unique fixture identity after the natural runs.

## 5. Model and data safeguards

- Missing values remain missing; no imputation or zero substitution.
- Provider model probabilities from Football Charts are not OpenFooty model inputs.
- Provider agreement does not establish upstream independence.
- No canonical promotion, model feature activation, training, scoring or prediction was performed.
- Preserve the agreed weights and ten-match recency split: latest five 60%, preceding five 40%.
- The player-availability component remains 5% but is not activated; tactical and match-statistics readiness remain separate gates.

**Conclusion:** specialist sources are beginning to complement the general-source network. Football Charts contributes additional fixture observations, DataSportsAPI contributes player and match-statistics depth, and BigBallsData is a documented but currently stale candidate. The next meaningful acceptance evidence will come from the scheduled 28 November natural runs, not manual dispatches.


## 6. Superseding execution update — 27 November 2026, 15:30 UTC

### Merged and verified work

- [PR #842](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/842) merged as `930723dc7b920aaeebcf129cdfaa423dbf20b664`; the consolidated Layer 7 report and tests passed CI.
- [PR #843](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/843) merged as `4ab5cb0310217529c7033c2c345e8fdbde68312d`; the FPL snapshot comparison, workflow integration and tests passed CI.
- [PR #841](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/841) documents and implements Football Charts UTC normalization from its published contract. The 27 November raw artifact remains unchanged.

### Current priority position

1. **Layer 4:** wait for the next natural fixture capture. Reconcile date-balanced unique fixture groups, 20-competition activity, lifecycle states and UTC normalization. Do not manually dispatch or count observations as unique fixtures.
2. **Layer 8:** inspect the natural FPL and DataSportsAPI snapshots. Continue official pre-kickoff injury/lineup corroboration and track freshness/missing timestamps. The new FPL change report runs automatically after collection.
3. **Layer 7:** continue offline sampling of the retained statistics archive to reach ten independently identified completed fixtures, five competitions and comparable metric families. Do not spend provider calls just to increase sample size.
4. **Layer 6:** continue adjudicating official standings conflicts and as-of timestamp coverage after natural feature snapshots.
5. **Layer 9/source lineage:** preserve source independence as a separate gate; matching values do not prove independent upstream origin.

### Next natural collection windows (EAT)

- ESPN fixture quarantine: 23:30 on 27 November.
- FPL availability: 02:00 on 28 November.
- Free-tier fixture qualification: 06:17 on 28 November.
- DataSportsAPI squad/feature snapshot: 07:00 on 28 November.
- DataSportsAPI fixture statistics: 07:30 on 28 November.
- Football Charts fixture probe: 09:15 on 28 November.

No schedule changes, manual provider dispatches, new provider calls, source promotion, model-feature activation, training, prediction, imputation or model-weight changes were made in this update.
