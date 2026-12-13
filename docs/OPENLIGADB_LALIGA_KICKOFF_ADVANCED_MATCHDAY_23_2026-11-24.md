# La Liga — advanced Matchday 23 kickoff evidence

**Audit date:** 24 November 2026  
**Affected clean-pairing provider event:** OpenLigaDB `la1` event `85563` — Real Sociedad vs Real Madrid  
**Disposition:** model-feature kickoff correction only; raw provider observation unchanged.

## Official schedule publication

LALIGA's official notice for the two fixtures advanced from Matchday 23 to 2 December 2026 states:

- Real Sociedad vs Real Madrid — 19:00
- Barcelona vs Atlético de Madrid — 21:30

Official LALIGA notice:
https://www.laliga.com/es-US/noticias/horarios-de-los-partidos-adelantados-de-la-jornada-23-de-laliga-ea-sports

The retained OpenLigaDB snapshot contains a clean ordered-pairing observation for Real Sociedad–Real Madrid:

- Provider event ID: `85563`
- Provider home team: `Real Sociedad`
- Provider away team: `Real Madrid`
- Raw provider kickoff: `2027-02-07T14:30:00Z` (the original Matchday 23 date)

Real Madrid's official schedule independently lists Real Sociedad–Real Madrid on Wednesday 2 December at 19:00:
https://www.realmadrid.com/en-US/schedule?filter-football=&filter-basketball=

## Timezone calibration

The official LALIGA English-GB Matchday 23 results page directly displays Real Sociedad–Real Madrid at 18:00 and Barcelona–Atlético at 20:30 on 2 December. The official Spanish advance notice displays 19:00 and 21:30 respectively. The prior Matchday 13 cross-locale audit calibrated LALIGA's English-GB results listing to GMT/UTC and Spanish-local pages to CET (+1 hour); on 2 December GMT is UTC. This directly establishes the two UTC instants. The Real Madrid schedule/UEFA comparison below is independent corroboration. The Real Madrid schedule page also lists its 24 November Real Madrid–PSV fixture at 21:00. UEFA's official 2026/27 Champions League fixture/results page specifies that all times are CET and lists Real Madrid–PSV at 21:00:
https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--202627-champions-league-all-the-league-phase-fixtures-and-results/

The same official Real Madrid schedule's 21:00 display matches UEFA's 21:00 CET kickoff. This calibrates the Real Madrid schedule display to CET. Therefore the 2 December Real Sociedad–Real Madrid kickoff is 19:00 CET, or `2026-12-02T18:00:00Z`.

As independent corroboration of the Spain-local schedule convention, FC Barcelona's official first-team schedule explicitly states that displayed times are in peninsular Spain time and lists Barcelona–Atlético de Madrid at 21:30:
https://www.fcbarcelona.com/en/football/first-team/schedule

## Correction applied

PR [#614](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/614) adds correction ID `openligadb-85563-laliga-md23-advanced-official-kickoff`:

- `model_feature_kickoff_utc`: `2026-12-02T18:00:00Z`
- `kickoff_utc` (raw provider): remains `2027-02-07T14:30:00Z`

The correction is bound to the exact provider event ID, competition shortcut and ordered provider-native team names. It is covered by regression tests. The next natural scheduled run must verify that the corrected feature value is present in the persisted schema-v6 CSV.

## Barcelona–Atlético row deliberately not corrected

LALIGA's same notice schedules Barcelona–Atlético at 21:30. FC Barcelona's official schedule explicitly uses peninsular Spain time. However, the retained provider row for that fixture is one of the team-ID 356 identity-conflict records (provider event `85561`, currently Excelsior Rotterdam–AZ Alkmaar). It remains quarantined under Issue [#171](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/issues/171). No correction, global remap or canonical promotion is applied to that row.

## Updated La Liga 240-row cohort

- 83 exact raw provider kickoff matches;
- 17 official scheduled-time corrections represented in the separate model-feature overlay (10 MD14–15, six MD16, one advanced MD23);
- 140 rows without exact official kickoff evidence.

The split is `83 + 17 + 140 = 240`. The 17 corrections remain pending natural-run persistence verification. No raw provider observation was changed and no timezone was inferred from an unqualified local-time string; the Real Madrid schedule timezone was calibrated against UEFA's explicit CET schedule.
