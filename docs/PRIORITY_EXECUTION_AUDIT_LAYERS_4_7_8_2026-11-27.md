# Priority execution audit — Layers 4, 7 and 8

**Review date:** 27 November 2026  
**Status:** Natural-run review completed; provider qualification remains in progress  
**Machine-readable evidence:** `data/verification/priority_execution_layer4_7_8_2026-11-27.json`

## Executive outcome

This review advances the specialist-source programme by inspecting the first natural Football Charts fixture probe, comparing its fixture observations with retained DataSportsAPI, Highlightly and football-data.org artifacts, and consolidating the current Layer 7 and Layer 8 evidence.

- **Layer 4:** Football Charts is useful as a complementary schedule source, but its first natural run does not meet the aggregate daily fixture-volume target and still has unresolved timezone semantics. A conservative offline comparison found 87 distinct Football Charts fixtures also present in at least one of the three retained provider artifacts.
- **Layer 8:** DataSportsAPI supplies useful injury/suspension observations, but only one sampled snapshot exists and many records are stale. FPL has begun a prospective archive, but it remains Premier League-only and many records lack news timestamps.
- **Layer 7:** DataSportsAPI has a substantial retained statistics sample (1,433 observations / 50 native keys), but official validation remains narrow. BigBallsData advertises relevant free statistics endpoints, but the documentation's last-ingested dates are stale and a bearer key is required; no account or key was created.
- No new provider is qualified. No canonical ingestion, feature activation, training, prediction, imputation or weight change occurred.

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

The provider returns `match_date` and `time`, but does not document a timezone or provide `kickoff_utc`. A separate official-club sample check now supports UTC semantics for three fixtures across three countries: Southampton–Middlesbrough (official 20:00 GMT; Football Charts 20:00), FC Groningen–Willem II (official 20:00 CET; Football Charts 19:00 UTC), and Venezia–Bologna (official 20:45 CET; Football Charts 19:45 UTC). This is useful timezone evidence, but three checks do not establish a global contract across all 15 competitions. Keep source values unchanged and do not assign UTC to unverified rows. On this evidence Football Charts remains a complementary candidate, not a canonical fixture source. Its free tier remains for private research/qualification, not public app deployment. Its model probabilities were not used.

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

The next FPL natural run is scheduled for 27 November at 23:00 UTC (28 November 02:00 EAT). Continue prospective timestamped collection and compare status changes with official Premier League injury-news publications. Do not infer availability from a missing injury/news object.

### 2.3 Specialist-source direction

Sportmonks documents a `sidelined` include with injury/suspension category, player, start/end dates, games missed and type, plus historical sidelined history. It is a promising specialist extension, but it is not currently registered as an OpenFooty-Data-Engine source. It should be added only as a separately identified adapter if an accessible project credential is already available; preserve raw IDs, update timestamps and validity intervals.

The next DataSportsAPI standings/squad snapshot is scheduled for 28 November at 04:00 UTC (07:00 EAT). Compare it with the 27 November sample only after confirming comparable team/competition scope and timestamps. Build repeated snapshots first; no player-impact formula is ready.

## 3. Layer 7 — match statistics

### 3.1 Existing DataSportsAPI evidence

Workflow: [#45956895120](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45956895120)  
Artifact: `15178948035`  
Artifact SHA-256: `ab82c084cabbb1930b29e19f0c7481c6223fe60c7b3c0f2ab885357d0b3b7eba`

The 11 retained raw responses contain 1,433 nested statistic observations across 50 provider-native metric keys. All 11 raw payload hashes verify. The data covers three periods (`all`, `period1`, `period2`) and seven groups (match overview, shots, attack, passes, duels, defending and goalkeeping).

The consolidated official comparison baseline remains 34 exact values and six conflicts across 40 scalar comparisons on three fixtures/three competitions. Separate audits remain separate denominators:
- Tenerife–Mallorca: four of five scalar comparisons exact; one pass-count conflict.
- St. Pauli–Bochum: yellow-card match total exact, but home/away allocation conflicts (official 4/1; provider 3/2).
- Newcastle–Arsenal FPL addendum: two further exact match-total checks; do not silently add them to the 40-value denominator.

Layer 7 still needs at least ten fixtures across five competitions and five comparable metric families. Continue from retained raw artifacts and official match centres before spending additional provider calls. Keep metric definitions, period, unit and home/away side explicit. Do not infer equivalence between similarly named metrics or overwrite conflicts.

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
