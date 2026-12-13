# Combined target-source coverage and qualification matrix

Reviewed: 2026-11-18. OpenLigaDB live probe observed 2026-11-17.

This matrix combines current-season source discovery across the OpenFootball public Git family and OpenLigaDB. A source candidate is not an approved source, and fixture/result presence does not establish accuracy or prediction readiness.

| # | Target competition | Current source evidence | Current status |
|---:|---|---|---|
| 1 | England — Premier League | OpenFootball JSON; OpenLigaDB `pl`: 380 rows, 100 finished, 280 future, latest finished 2026-11-08 | Candidate; OpenLigaDB has one previously identified score conflict; independently reconcile before promotion |
| 2 | England — Championship | OpenFootball JSON 2026/27 | Existing source-family candidate; no new independent source |
| 3 | Spain — La Liga | OpenFootball JSON; OpenLigaDB `la1`: 380 rows, 109 finished, 261 future, latest finished 2026-11-02 | Held; existing audit found 140/380 contaminated fixture rows; freshness also exceeds 14 days |
| 4 | Spain — Segunda División | No current 2026/27 candidate found in screened sources | Missing |
| 5 | Germany — Bundesliga | OpenFootball JSON; OpenLigaDB `bl1`: 306 rows, 81 finished, 225 future, latest finished 2026-11-08 | Candidate; needs independent score/identity reconciliation |
| 6 | Germany — 2. Bundesliga | OpenLigaDB `bl2`: 306 rows, 99 finished, 207 future, latest finished 2026-11-08 | New candidate; no independent reconciliation yet |
| 7 | Italy — Serie A | OpenFootball JSON; OpenLigaDB shortcut `it1` absent from 2026 catalogue | Existing source-family candidate; no OpenLigaDB feed found |
| 8 | Italy — Serie B | No current 2026/27 candidate found in screened sources | Missing |
| 9 | France — Ligue 1 | OpenFootball JSON and duplicate Football.TXT file; OpenLigaDB shortcut `fr1` absent | Existing source-family candidate; Football.TXT file is stale |
| 10 | France — Ligue 2 | No current 2026/27 candidate found in screened sources | Missing |
| 11 | Europe — UEFA Champions League | OpenLigaDB `ucl`: 144 rows, 72 finished, 72 future, latest finished 2026-11-04 | New candidate; all 72 finished matches have After90Minutes results; one duplicate conflicting halftime record |
| 12 | Europe — UEFA Europa League | OpenLigaDB `uel2026`: 144 rows, 72 finished, 72 future, latest finished 2026-11-05 | New candidate; all 72 finished matches have After90Minutes results, but one match has conflicting duplicate full-time rows (2-1 and 0-0); quarantine that match |
| 13 | Europe — UEFA Conference League | OpenLigaDB `uecl2026`: 108 rows, 54 finished, 54 future, latest finished 2026-11-05 | New candidate; all 54 finished matches have After90Minutes results; one duplicate conflicting halftime record |
| 14 | Netherlands — Eredivisie | OpenFootball JSON and duplicate Football.TXT file; OpenLigaDB shortcut `nl1` absent | Existing source-family candidate; Football.TXT file is stale |
| 15 | Portugal — Primeira Liga | OpenFootball JSON and duplicate Football.TXT file; OpenLigaDB shortcut `pt1` absent | Existing source-family candidate; Football.TXT file is stale |
| 16 | Scotland — Premiership | OpenFootball Football.TXT: 198 fixtures, 42 results; latest result 2026-09-20 | New source-family candidate; stale |
| 17 | Türkiye — Süper Lig | OpenFootball Football.TXT: 306 fixtures, 36 results; latest result 2026-09-07 | New source-family candidate; stale |
| 18 | Saudi Arabia — Saudi Pro League | No current 2026/27 candidate found in screened sources | Missing |
| 19 | International — FIFA World Cup | OpenLigaDB `wm26`: 104 finished matches, latest 2026-07-19 | Historical candidate held: 95 finished matches have no After90Minutes result; all 104 carry `resultTypeKind=Unknown` in addition to halftime rows. Do not infer the Unknown type's meaning |
| 20 | Africa — Africa Cup of Nations | No current 2027 candidate found in screened sources | Missing |

## Coverage summary

- OpenFootball has current-season files for 10/20 unique domestic targets: the original eight JSON competitions plus Scotland and Türkiye. Three Football.TXT files (Ligue 1, Eredivisie, Primeira Liga) duplicate the existing JSON competitions.
- OpenLigaDB's read-only 2026 probe found eight available target shortcuts: Premier League, La Liga, Bundesliga, 2. Bundesliga, Champions League, Europa League, Conference League and World Cup.
- Three OpenLigaDB competitions overlap OpenFootball's existing targets (Premier League, La Liga, Bundesliga). Five additional target competitions are newly covered by an independent provider: 2. Bundesliga, Champions League, Europa League, Conference League and World Cup.
- Combined candidate coverage is therefore **15/20 target competitions**. Five targets remain without a current-season candidate in the screened sources: Segunda División, Serie B, Ligue 2, Saudi Pro League and AFCON 2027.
- This is source-discovery coverage, not 15 prediction-ready competitions. OpenFootball's five text files fail freshness; OpenLigaDB remains community-entered and requires independent reconciliation.

## OpenLigaDB result semantics

The probe calls the public `/getresulttypes` endpoint and records the provider's `resultTypeKind` mapping:

| ID | Kind | Provider label | Treatment |
|---:|---|---|---|
| 1 | `HalfTime` | Halbzeit | Half-time only; not the final result |
| 2 | `After90Minutes` | nach 90 Minuten | Regulation-time score for 1X2 result evaluation |
| 3 | `Unknown` | nach Nachspielzeit | Unresolved; do not infer or train on it |
| 4 | `AfterExtraTime` | nach Verlaengerung | Extra-time result; keep separate from 90-minute outcome |
| 5 | `AfterPenalties` | nach Elfmeterschießen | Penalty decision; keep separate from 90-minute outcome |

The probe must use `resultTypeKind`, not assume numeric IDs have stable semantics. The 2026 World Cup sample shows why: all 104 matches have an Unknown result row, but only 9 After90Minutes, 9 AfterExtraTime and 4 AfterPenalties. The 95 matches without After90Minutes remain unresolved for regulation-time model evaluation.

The expanded probe also records duplicate result kinds and exact score evidence. In the 2026/27 UEFA sample:
- UCL match 87412 (Viking vs Bayern, 2026-10-13) has duplicate halftime scores 2-0 and 0-0.
- UEL match 87778 (AZ Alkmaar vs Hapoel Beer Sheva, 2026-10-15) has duplicate halftime rows and conflicting After90Minutes scores 2-1 and 0-0.
- UECL match 88290 (Brighton vs FK Kauno Žalgiris, 2026-10-15) has duplicate halftime scores 2-0 and 0-0.

These records are not silently resolved. The UEL match must be quarantined; the UCL/UECL halftime duplicates are recorded for manual review while their regulation-time result coverage remains complete in this probe.

## Initial independent spot-checks

After PR #116 added score-level sample evidence, five clean OpenLigaDB samples were compared with official competition sources:
- 2. Bundesliga match 83509, VfL Bochum 0-1 Hertha BSC (2026-08-07), confirmed by [DFB matchday data](https://datencenter.dfb.de/competitions/3/seasons/current/matchday).
- 2. Bundesliga match 83513, 1. FC Heidenheim 4-3 VfL Osnabrück (2026-08-08), confirmed by [DFB matchday data](https://datencenter.dfb.de/competitions/3/seasons/current/matchday).
- UCL match 87388, Club Brugge 2-3 Aston Villa (2026-09-08), confirmed by [UEFA results](https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--champions-league-league-phase-fixtures-and-results/).
- UEL match 87762, Omonia 1-0 Celta (2026-09-16), confirmed by [UEFA results](https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-the-league-phase-fixtures-and-results/).
- UECL match 88279, Lugano 3-2 Crvena Zvezda (2026-10-15), confirmed by [UEFA results](https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--2026-27-conference-league-all-the-league-phase-fixtures/).

The three previously flagged anomalies also have independently confirmed final scores: Viking 3-3 Bayern; AZ Alkmaar 2-1 Hapoel Beer Sheva; Brighton 4-0 Kauno Žalgiris. The UEL duplicate 0-0 After90Minutes row is wrong and remains quarantined; the UCL/UECL halftime conflicts remain unresolved. These spot-checks do not validate whole competitions or all fixtures, kickoffs, halftime scores, team identities, or the rest of the feed.

## Rights, access and limitations

- OpenFootball's regional repositories are dedicated CC0, but all are one source family and cannot independently corroborate each other. Five current-season text files remain quarantined because their file and result freshness fail the 14-day gate.
- OpenLigaDB publishes ODbL 1.0 terms, allows commercial use with attribution and share-alike obligations for distributed modified databases, and currently exposes its API without registration or an API key. Private internal storage and derived forecasts are distinct from redistributing raw/modified databases; preserve attribution and do not redistribute raw data without following ODbL.
- OpenLigaDB data is community-entered, not editorially reviewed, and the provider disclaims accuracy, completeness and timeliness guarantees. The probe is read-only and does not activate any competition.
- OpenLigaDB provides fixtures, scores and goal/result details, not the broad possession, shots, corners, passing and tactical data required for Layer 7.
- Layer 7 remains BLOCKED. No source in this matrix is approved as a full match-statistics feed.


## Follow-up source screen — 2026-11-18

The five discovery gaps remain unchanged after a second rights/provenance screen:

| Target gap | Additional lead checked | Finding | Qualification outcome |
|---|---|---|---|
| Segunda División | AIDb downloadable results | AIDb identifies OpenFootball football.json as its source; it is a repackaged source-family view, not independent corroboration | No new source credit |
| Serie B | AIDb downloadable results | Same OpenFootball lineage; historical/results view does not establish a qualified current-season fixture source | No new source credit |
| Ligue 2 | AIDb and FixtureDownload 2026/27 | AIDb duplicates OpenFootball; FixtureDownload's terms restrict use to personal/non-commercial purposes and prohibit storing its content in another electronic retrieval system | Excluded absent written permission |
| Saudi Pro League | Official SPL site and third-party Fantasy SPL CSV repository | SPL terms restrict automated bulk collection and commercial copying/derivatives without written permission; third-party CSV code does not grant rights to underlying API data | Held/rejected absent upstream permission |
| AFCON 2027 | CAF official qualifier publications and terms | Qualifier schedules are published, but public terms do not expressly grant bulk storage, model training or commercial model use; finals schedule not yet published | No ingestion source approved |

AIDb's displayed results must not be counted as a new provider where it republishes OpenFootball data. FixtureDownload's visible CSV/JSON export is not a licence for OpenFooty's use. The third-party Saudi Fantasy SPL repository is not an upstream data-use grant. CAF's public fixture announcements are suitable for manual reference, not a bulk model-data adapter under the terms reviewed.

**Discovery coverage remains 15/20 (75%).** The count is not prediction readiness. No competition was added or removed, and no source was promoted.

## Wyscout historical dataset audit scope

The research publication documents seven JSON datasets and CC BY 4.0, with approximately 1,941 matches, 3,251,294 events and 4,299 players. The published schema documents event IDs/names, sub-event IDs/names, tags, elapsed seconds, match/period/player/team IDs and pitch positions; seven top-level event classes are pass, foul, shot, duel, free kick, offside and touch. The public loader identifies the matches and events archives plus team/player reference files by Figshare file IDs. These are publication/loader claims, not an OpenFooty file-level validation.

OpenFooty has not yet completed byte-level retrieval, item metadata and file-hash verification, schema parsing, referential-integrity checks, identity mapping or per-match event-completeness sampling. Wyscout therefore remains **HOLD — historical candidate only**, with no canonical ingestion or Layer 7 credit. Layer 7 remains **BLOCKED**.


## OpenFootball live recheck — 2026-11-18

PR #123's live smoke run 44274810307 successfully parsed the eight configured 2026/27 JSON catalogues and uploaded artifact 14413592832. Structural audit: 8 competitions, 8 seasons, 156 teams, 2,916 fixtures and 441 completed results; zero structural errors. This is a parser/structure pass only.

| Competition | Completed results | Past-dated fixtures | Past fixtures with results | Latest result | Age at retrieval |
|---|---:|---:|---:|---|---:|
| Premier League | 45 | 100 | 45 | 2026-09-20 | 59 days |
| Bundesliga | 33 | 81 | 33 | 2026-09-20 | 59 days |
| La Liga | 64 | 120 | 64 | 2026-09-20 | 59 days |
| Serie A | 50 | 110 | 50 | 2026-09-20 | 59 days |
| Ligue 1 | 41 | 90 | 41 | 2026-09-20 | 59 days |
| Championship | 88 | 180 | 88 | 2026-09-20 | 59 days |
| Eredivisie | 62 | 108 | 62 | 2026-09-20 | 59 days |
| Primeira Liga | 58 | 99 | 58 | 2026-09-20 | 59 days |

There are 447 past-dated fixtures without result rows across these competitions and 16 freshness/completeness warnings. The workflow's `passed=true` reflects warning-only freshness policy; it does not mean the data is fresh or prediction-ready. Fixture kickoff timezone fields are blank in this artifact, so exact kickoff instants remain unverified.

**Decision unchanged:** OpenFootball remains parser-tested, not validated or active. The latest results are 59 days old against the 21-day threshold. Do not promote results into model inputs or training. Discovery coverage remains 15/20 and prediction readiness is unchanged.


## Public-source recheck — 2026-11-23

This section records new public-source discovery and bounded fixture checks. It does not change source-control status or grant canonical/model-use approval. A discovery candidate is not an eligible production source.

### Newly discovered current-season coverage

| Target | Public source evidence | Bounded technical result | Decision |
|---|---|---|---|
| Spain — Segunda División | open-matchday 2026/27 fixture CSV; LALIGA official schedule and match page | CSV: 290 upcoming rows, 0 duplicate natural keys, 0 `00:00` kickoff placeholders. Independent check: AD Ceuta–UD Almería, 2026-11-23 20:30, matches LALIGA's published fixture/time. | New candidate; one match checked only. Keep quarantined pending broader reconciliation and row-level lineage. |
| Italy — Serie B | open-matchday 2026/27 fixture CSV; Lega B official calendar | CSV: 260 upcoming rows, 0 duplicate natural keys, 0 `00:00` placeholders. Independent check: Juve Stabia–Catanzaro, 2026-11-24 19:00, matches Lega B's official calendar. | New candidate; one match checked only. Keep quarantined pending broader reconciliation and row-level lineage. |
| France — Ligue 2 | open-matchday 2026/27 fixture CSV; LFP official calendar and rescheduling notice | CSV: 191 upcoming rows, 0 duplicate natural keys, but 90/191 rows (47.1%) use `00:00` as kickoff. FC Nantes–Grenoble, 2026-11-23 20:45, matches the LFP rescheduling notice. | Candidate fails kickoff completeness. Do not use its placeholder times as real kickoffs; seek a better feed or independently repair every affected row. |
| Saudi Arabia — Saudi Pro League | Official SPL 2026/27 fixture/results page and season announcement | SPL states the 2026/27 season is a 306-match schedule running 2026-08-13 to 2027-05-29. The public page is organized by matchweek; no automated extraction or independent row-level comparison was completed in this pass. | New official-source lead; not yet technically qualified for canonical ingestion. |

### AFCON 2027 distinction

CAF has published the AFCON 2027 qualifying schedule and matchday windows. The current qualifying competition must be represented separately from the AFCON 2027 finals. The finals are scheduled for 2027-06-19 to 2027-07-17, but a finals match-by-match schedule was not established in this recheck. Do not count qualifier fixtures as finals fixtures.

### Updated discovery accounting

- Previous screened target coverage: 15/20.
- New current-season target source leads: Segunda División, Serie B, Ligue 2 and Saudi Pro League.
- Target competitions with at least one newly identified public source lead: **19/20**; AFCON 2027 finals remains the outstanding target.
- This is a discovery count only. It is **not** 19 eligible or prediction-ready competitions. The three open-matchday CSV leads remain subject to the source's own published disclaimer and upstream lineage; Ligue 2 also fails kickoff completeness. Saudi SPL still needs an adapter and row-level qualification.
- No source status was changed by this recheck. No held/quarantine source was promoted. The existing source-control register remains authoritative for operational enablement.

### Evidence URLs

- open-matchday fixture index: https://github.com/oladeeayo/open-matchday/blob/master/LEAGUE_INDEX.md
- open-matchday disclaimer and upstream lineage: https://github.com/oladeeayo/open-matchday/blob/master/DISCLAIMER.md
- Segunda División CSV: https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data/ESP_2_segunda-division/fixtures_2627.csv
- Serie B CSV: https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data/ITA_2_serie-b/fixtures_2627.csv
- Ligue 2 CSV: https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data/FRA_2_ligue-2/fixtures_2627.csv
- LALIGA official Segunda schedule: https://www.laliga.com/laliga-hypermotion
- LALIGA official Ceuta–Almería match: https://www.laliga.com/en-US/match/temporada-2026-2027-laliga-hypermotion-ad-ceuta-fc-ud-almeria-15
- Lega B official Juve Stabia calendar: https://www.legab.it/seriebkt/calendario/2026-2027/stagione-regolare/juve-stabia
- LFP official Ligue 2 calendar: https://www.lfp.fr/article/ligue-2-bkt-le-calendrier-de-la-saison-2026-2027
- LFP official Nantes–Grenoble rescheduling notice: https://www.lfp.fr/article/fc-nantes-grenoble-foot-38-decale-au-lundi-23-novembre-a-20-h45
- Saudi Pro League official fixtures: https://www.spl.com.sa/en/fixtures-results
- Saudi Pro League 2026/27 schedule announcement: https://www.spl.com.sa/en/news/spl-announces-2026-27-rsl-fixture-schedule
- CAF official AFCON 2027 qualifier schedule: https://www.cafonline.com/afcon2025/news/totalenergies-caf-afcon-pamoja-2027-md-1-2-qualifiers-fixtures-kick-off-times-and-venues/
