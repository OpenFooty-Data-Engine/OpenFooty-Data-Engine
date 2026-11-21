# Stratified Fixture Verification — Interim Progress

**As of:** 2026-11-21  
**Repository:** [OpenFooty-Data-Engine](https://github.com/CyGhJa002/OpenFooty-Data-Engine)  
**Tracking issue:** [#253 — Build a reproducible stratified fixture-accuracy audit](https://github.com/CyGhJa002/OpenFooty-Data-Engine/issues/253)

## Scope and interpretation

## Current status — 46 structured evidence records; latest private artifact reconciled (21 Nov 2026, 03:51 EAT)

The latest successful offline rebuild has joined the 46th public evidence case into the private six-field ledger. The new record is Viktoria Mitte U17–SC Borsigwalde U17. FUSSBALL.DE supports the pairing, country and competition alias, but explicitly labels the fixture provisional and not yet approved by the league administrator. Its kickoff is minute-aligned (11:15 CET / 10:15 UTC) but remains uncertain; status also remains uncertain. It is evidence, not a confirmed scheduled fixture.

- Latest successful offline workflow run: [#44846575643](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44846575643), private artifact `sportsapipro-stratified-fixture-sample-44846575643` (ID `14683575600`).
- Artifact SHA-256: `54c44b9488a0313053353311f93e2948c3fb0f89cc49400f9f0a1526b2ed75f7`; the downloaded ZIP was independently hashed and matched GitHub's artifact digest.
- The artifact retains the frozen 548-event manifest and 6,149-event frame (frame SHA-256 `d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec`; snapshot captured `2026-11-20T19:15:07.068670Z`). It contains **46** fixtures with structured evidence.
- **273/3,288** field outcomes are populated; **3,015** remain `not_checked`; 502 fixtures have no structured evidence.
- Field outcomes: home 24 match / 20 alias-only / 2 mismatch; away 29 / 16 / 1; competition 15 match / 29 alias-only / 1 mismatch / 1 uncertain; country 43 match / 505 not checked; kickoff 27 match / 8 mismatch / 10 uncertain / 1 not found; status 39 match / 2 mismatch / 4 uncertain / 1 not found.
- Separate administrative status adjudications remain **33** (23 scheduled, 6 postponed, 3 awarded, 1 walkover); 515 remain unclassified. The provisional 46th record is not counted as a confirmed scheduled fixture.
- The evidence packet identifies **55 publisher/source families and zero technically verified independent families**. The lineage register maps all 55/55 packet family IDs; this is register completeness only, not an independence upgrade.
- **FA Full-Time lineage finding:** The FA confirms that league/club administrators manage fixtures and results in its Full-Time administration system, but also allows external spreadsheet uploads. The Wells City–Sidmouth Town record is therefore hosted in an official FA system, while its event-specific upstream remains unknown. Public feed snippets were removed after unlicensed bulk scraping; do not scrape or reuse bulk feeds without permission. This does not establish independence from the Western League or SportsAPI Pro.
- **Raw-payload provenance check:** inspection of 30 saved qualification response files found no event-level upstream source/provider identifier. The only `source` values were 30 `timezone.source=auto` settings and one root-level request `source=live`; no `provider` keys were present. The raw payload therefore does not resolve the provider's upstream chain.
- **SportsAPI Pro upstream disclosure:** its public terms describe an aggregator using public sources, internal processing and licensed third-party providers, but do not identify provider names or event-level source mappings. The terms permit internal audit retention of raw responses but prohibit public/bulk redistribution and ask customers not to name upstream providers publicly without written permission. A confidential per-event lineage attestation plus permission to retain provenance is now the required route to resolve independence; until then all 55 families remain unknown. Source: https://sportsapipro.com/terms
- **DFB/FUSSBALL.DE lineage finding:** DFB's official disclosures identify DFBnet as the source database for FUSSBALL.DE amateur-football schedules/results. This resolves the upstream for the sampled FUSSBALL.DE U17 listing to DFBnet, but does not establish SportsAPI Pro's own upstream; the DFB family therefore contributes zero independent confirmations. DFB terms restrict database content to private use absent permission and reserve commercial reuse/data mining; no ingestion or commercial-use rights are inferred.
- The one-event-per-stratum design still reports `NOT_ESTIMABLE_FROM_CURRENT_DESIGN`. No global accuracy rate or conventional confidence interval is claimed.
- This offline rebuild made zero provider/API requests. The earlier 45-record artifact remains retained as historical evidence; its counts must not be mixed with this 46-record checkpoint.
- Canonical ingestion remains false, model use remains unauthorized, and prediction readiness remains false. Layer 9 remains IN PROGRESS.

### Per-stratum summary backfill — completed (21 Nov 2026, 04:44 EAT)

The new offline summary code was merged in PR [#340](https://github.com/CyGhJa002/OpenFooty-Data-Engine/pull/340) and the backfill job in PR [#341](https://github.com/CyGhJa002/OpenFooty-Data-Engine/pull/341). The test suite, formatting and lint passed. The backfill downloaded only the retained private 46-record artifact; all live source/provider probes were skipped.

- Workflow: [#44851859677](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44851859677).
- Private artifact: `fixture-verification-summary-by-stratum-44851859677` (ID `14685671628`).
- ZIP SHA-256: `cdc589dd11271f3c95dccd9a7683382eccde94d6fa3599a57eb7837e1e6b7519`; independently recomputed and matched GitHub's artifact digest.
- The JSON contains **548 stratum summaries** for 548 sampled fixtures; all 548 are singleton strata. The stratum frame counts sum to **6,149** events. Each stratum includes frame event/competition counts, sample count, sampling fraction and six field-level summaries.
- Summary ledger: 548 recorded fixtures, zero pending records, 55 source families, **zero technically verified independent families**.
- Field-level decided denominators and raw mismatch rates (denominator = match + alias-only + mismatch):

| Field | Decided n | Mismatch n | Raw mismatch rate | Not checked | Uncertain | Not found | Weighted mismatch rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| Home team | 46 | 2 | 4.35% | 502 | 0 | 0 | 0.33% |
| Away team | 46 | 1 | 2.17% | 502 | 0 | 0 | 0.17% |
| Competition | 45 | 1 | 2.22% | 502 | 1 | 0 | 9.35% |
| Country | 43 | 0 | 0.00% | 505 | 0 | 0 | 0.00% |
| Kickoff UTC | 35 | 8 | 22.86% | 502 | 10 | 1 | 4.25% |
| Status | 41 | 2 | 4.88% | 502 | 4 | 1 | 0.36% |

These rates are descriptive among decided evidence only; weighted rates use decided weight only. They are **not** global accuracy estimates. Alias-only outcomes remain separate from exact matches. Strata with no decided evidence return null mismatch rates. Because every stratum has one sampled event, confidence intervals remain `NOT_ESTIMABLE_FROM_CURRENT_DESIGN`.

The backfill made zero provider/API requests. The 502 fixtures without structured evidence remain a major evidence-coverage gap. Canonical ingestion remains false, model use remains unauthorized and Layer 9 remains IN PROGRESS.

### Next freshness checkpoint

The natural freshness captures are scheduled for 06:00 and 18:00 UTC (09:00 and 21:00 EAT). At 03:51 EAT the first capture had not yet occurred. Inspect the natural 09:00 EAT run and its artifact, then inspect the 21:00 EAT capture. Do not manually dispatch the provider freshness workflow.


## Historical checkpoint — anomaly-only evidence (21 Nov 2026, 01:10 EAT; superseded by current status above)

### All seven sampled anomalies now have structured evidence records

[PR #276](https://github.com/CyGhJa002/OpenFooty-Data-Engine/pull/276) added a private join step that matches public observations to the private manifest by exact home-team, away-team, competition and UTC-date keys. The public packet contains no provider event IDs; ambiguous or unmatched joins fail closed.

[PR #277](https://github.com/CyGhJa002/OpenFooty-Data-Engine/pull/277) added a private field-level summary to the Actions artifact.

Latest offline workflow run: [#44828911094](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44828911094), artifact `sportsapipro-stratified-fixture-sample-44828911094` (ID `14675307403`).

The private artifact contains 548 manifest rows, 548 six-field templates, 548 verification records and a machine-readable verification summary. Seven sampled anomaly records contain source evidence:

1. **AEZ Zakakiou–Kedros Ayia Marina Skylloura:** Cyprus FA schedule supports the pairing/date and 14:30 Cyprus local kickoff (= 12:30 UTC); the source lists it as scheduled, contradicting the provider's prior-day `finished` status.
2. **Chadlington–Stonesfield:** official Hartwell & Witney District League page confirms the pairing, Premier Division, 21 Nov 2026 at 14:00 GMT and an away walkover.
3. **AO Pyrgos Pyrgiou–AO Leon Afrodision:** official EPS Chios match record confirms the pairing, B Category, 21 Nov at 12:00 local and `0–3 α.α.` (administrative award); seconds in the provider timestamp are not corroborated.
4. **AMS Nikopoli B–Makedonikos Litis B:** the official EPS Macedonia team schedule lists the 21 Nov pairing with no score/time, while INSPORT's reproduction of the EPSM weekend programme lists `3–0 α.α.`. Retain status `uncertain` and kickoff `uncertain`; do not force a scheduled or awarded classification.
5. **AO Arkadi Aggelianon–AO Talos Melidoniou:** RethNea's 6th-round report places the fixture on Sunday 22 Nov and records `0–3 α.α.` (administrative award), while the provider snapshot dated it 21 Nov at 13:00:13 UTC. The source does not report an actual kickoff for the awarded match.
6. **Mineros de Zacatecas Femenil–Agaveros F.C. Femenil:** an NTR Zacatecas preview says Mineras will host Agaveros on 21 Nov at Campo Empastado Minera Fresnillo. FMF confirms Liga TDP Femenil is an official competition. The preview does not give a kickoff time; Sofascore and CheckLive both show 22:00 UTC, but their upstream independence is unknown. The provider's prior-day `finished` status is contradicted by the dated preview.
7. **Klub Futbolli Dymbëdhjeta–Antigonean FT:** FSHF's official first-, second- and third-week reports confirm both clubs' participation in Group B, but none of those reviewed reports lists this exact pairing or a 21 Nov kickoff/result. The exact kickoff and status fields are recorded as `not_found` within the reviewed source set, not as proof that the fixture does not exist.

The official EPS Rethymnou homepage also explicitly credits Sofascore for its embedded A' EPSR live-score/fixture widget. That widget is a Sofascore presentation surface, not an independent confirmation; this attribution is recorded in the source-lineage register. It does not establish that EPSR-authored reports share the same upstream feed.

### Structured evidence counts

- 7 of 7 sampled temporal anomalies now have structured evidence records; the Dymbëdhëta–Antigonean exact pairing/kickoff/status remain `not_found` in the reviewed official FSHF reports.
- 39 of 3,288 field outcomes are populated; 3,249 remain `not_checked`.
- Twelve source families appear in the evidence, but every independence state remains `unknown`; verified-independent family count is zero.
- Status adjudications: 2 scheduled, 1 walkover and 3 awarded. AMS Nikopoli is now `awarded` based on the current official EPSM 21–22 November programme (`3–0 α.α.`); the older team-specific page is superseded. Its actual kickoff remains `uncertain`. Dymbëdhëta remains `not_found` within the reviewed FSHF reports.
- The generated summary explicitly reports the confidence interval as `NOT_ESTIMABLE_FROM_CURRENT_DESIGN`.

This was the anomaly-only checkpoint before the 13 broad cases were added. The later 38-record status and counts are given at the top of this report.

### Freshness checkpoint

At 01:10 EAT, the first natural freshness capture (06:00 UTC / 09:00 EAT) is not yet due. Inspect the scheduled run and artifact after 09:00 EAT, then inspect the second capture after 21:00 EAT. No provider freshness workflow was manually dispatched.



## Update — verification tooling and lineage progress (21 Nov 2026, 01:02 EAT)

### Tooling hardening merged

- [PR #270](https://github.com/CyGhJa002/OpenFooty-Data-Engine/pull/270) rejects unexpected or misspelled field names rather than silently ignoring them.
- [PR #271](https://github.com/CyGhJa002/OpenFooty-Data-Engine/pull/271) preserves the exact SportsAPI Pro value for each of the six fields, requires each evidence item to include the source-observed value, and rejects provider-value edits that differ from the private manifest.
- [PR #271] also adds a deterministic private verification-template generator and includes the template in the stratified-sample Actions artifact.
- [PR #274](https://github.com/CyGhJa002/OpenFooty-Data-Engine/pull/274) records new public publisher disclosures for Stadiro/SportStatsAPI, TopikoScore, Sofascore and CheckLive. These findings do not establish event-level technical independence; no source family was upgraded to `verified_independent`.
- [PR #282](https://github.com/CyGhJa002/OpenFooty-Data-Engine/pull/282) corrected the Mineros evidence join to use the provider's exact `tournament_name` (`Grupo 4`) separately from `unique_tournament_name` (`Liga TDP Femenil`); the offline workflow then completed successfully.
- [PR #284](https://github.com/CyGhJa002/OpenFooty-Data-Engine/pull/284) added the final FSHF not-found evidence record for Dymbëdhëta–Antigonean; the exact pairing/kickoff/status remain `not_found` within the three official weekly reports reviewed.
- [PR #286](https://github.com/CyGhJa002/OpenFooty-Data-Engine/pull/286) corrected the AMS Nikopoli status record to `uncertain`, preserving the conflict between the official EPSM team page and INSPORT's reproduced `3–0 α.α.` programme entry.
- [PR #289](https://github.com/CyGhJa002/OpenFooty-Data-Engine/pull/289) replaces that uncertainty with an `awarded` adjudication using the newer official EPSM programme; the kickoff remains uncertain.
- [PR #291](https://github.com/CyGhJa002/OpenFooty-Data-Engine/pull/291) groups alternate INSPORT and RethNea source IDs under their publisher families and expands the lineage register to the 29 source families in the evidence packet.

### Private verification template generated and checked

The existing full-pagination qualification artifact was reused; this was an offline workflow run and made **zero provider/API requests**.

- Workflow run: [#44825426093](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44825426093) — completed successfully.
- Private artifact: `sportsapipro-stratified-fixture-sample-44825426093` (artifact ID `14674220691`).
- Manifest: 548 unique event IDs, identical selected rows and order to the previously verified sample.
- Template: 548 records × 6 fields = **3,288 pending field outcomes**.
- Every field result is pre-populated with the exact provider-side snapshot value and remains `not_checked` with an empty evidence array.
- Independent comparison of all 3,288 template field values against the manifest found **zero mismatches**.
- Canonical manifest SHA-256: `466868e1c84c2a2ec4a7c3fb9ae12775980450be3b5c90a4b0391fdbbc0f0400`.
- Verification template raw-file SHA-256: `bd5ace315a143c6661cc159d7372ff050cf2c3547154047e5c0f1c2aa17bf9e1`.

**Interpretation:** template generation and integrity checking are complete. The 3,288 field outcomes are still pending independent source verification; a populated template is not evidence of accuracy.

### Freshness capture checkpoint

At 01:02 EAT on 21 Nov, the natural 06:00 UTC / 09:00 EAT capture is still ahead. The 18:00 UTC / 21:00 EAT capture is also ahead. Do not manually dispatch the provider freshness workflow. Inspect the natural run and its artifact after 09:00 EAT, then compare the second capture after 21:00 EAT.


The private deterministic sample contains **548 fixtures across 548 non-empty strata**. The audit has completed **16 broad schedule/publisher checks** and, separately, **7 anomaly-specific investigations** for sampled rows. These are distinct records, so **23 of the 548 sampled fixtures have received targeted public-source review**.

The 16 broad checks are an evidence-development subset selected because relevant public schedule/decision records could be located; the 7 anomaly-specific reviews focus on temporal-status conflicts. They are now represented as structured six-field records, with `uncertain`, `mismatch` and `not_found` retained where appropriate. They are **not a new random sample**. Do not use them to estimate accuracy for the 548-event sample or the full provider frame.

No source family has yet been upgraded to `verified_independent`. Official publisher status, competition authority, and technical upstream independence are separate questions. Where a publisher or aggregator's upstream data lineage is unknown, retain `unknown`.

The current one-event-per-stratum design still does not support conventional design-based variance estimation. Do not publish a confidence interval or a weighted accuracy rate from this interim subset.

## Sixteen broad sampled fixtures reviewed

These 16 broad checks are targeted evidence-development cases, not a random sample. Each now has six field-level outcomes in the private ledger; uncertainty, mismatches and postponements remain explicit.

### Pairing, date and kickoff instant corroborated — 9 cases

1. **United vs Al Wahda (UAE Pro League):** official club schedule shows 21 Nov at 19:25 UAE time, matching 15:25 UTC. Sources: [UAE Pro League fixtures](https://www.uaeproleague.ae/en/fixtures), [United FC fixtures](https://utdfc.ae/en/matches/upcoming).
2. **Teuta vs KF Laçi (Albania Abissnet Superiore):** FSHF notices specify 21 Nov at 16:00 Albania time, matching 15:00 UTC. Sources: [FSHF calendar](https://fshf.org/sq/abissnet-superiore-percaktohet-kalendari-nga-java-e-12-te-deri-ne-javen-e-18-te/), [FSHF matchweek preview](https://fshf.org/sq/rikthehet-abissnet-superiore-java-e-12-te-nis-te-premten-dhe-mbyllet-te-diele/), [FSHF regulations](https://fshf.org/wp-content/uploads/2024/08/Rregullore-e-Aktivitetit-Abissnet-Superiore-2025-2026.pdf).
3. **Interclube vs Atlético Petróleos de Luanda (Angola Girabola):** official calendar lists 21 Nov at 16:00 Angola time, matching 15:00 UTC. Sources: [Girabola calendar](https://www.ligaunitelgirabola.com/competicao/2026-27?tab=calendario), [ANCAF scheduling notice](https://www.ligaunitelgirabola.com/news/comunicado-oficial-004-dce-ancaf-2026).
4. **Şamaxı vs Turan Tovuz (Azerbaijan Misli Premier League):** AFFA and PFL list 21 Nov at 14:30 Baku time, matching 10:30 UTC. Treat AFFA/PFL as one competition-authority family. Sources: [AFFA appointments](https://www.affa.az/index.php/news/misli-premyer-liqas-xii-turun-tyinatlar/81878), [PFL calendar](https://pfl.az/t%C9%99qvim).
5. **Central Coast Mariners vs Perth Glory (A-League Men):** official club previews list 17:00 AEDT and 14:00 AWST; both convert to 06:00 UTC. Sources: [Central Coast Mariners](https://ccmariners.com.au/news/mariners-own-diesel-herrington-makes-socceroos-debut/), [Perth Glory](https://perthglory.com.au/news/alm-match-preview-refreshed-glory-ready-to-replicate-home-success-on-the-road/).
6. **1. FC Nürnberg vs Eintracht Braunschweig (Germany 2. Bundesliga):** DFB Datencenter lists 21 Nov at 13:00 CET, matching 12:00 UTC. Sources: [DFB matchweek](https://datencenter.dfb.de/competitions/3/seasons/current/current_matchweek?datacenter_name=datencenter), [Nürnberg team schedule](https://datencenter.dfb.de/teams/1-fc-nuernberg), [DFB referee appointments](https://datencenter.dfb.de/global_referee_schedule).
7. **FC Nantes vs Grenoble Foot 38 (France Ligue 2):** club notices confirm the original 21 Nov 14:00 CET kickoff (13:00 UTC) and postponement to 23 Nov at 20:45 CET. The provider's original kickoff and postponed status agree. Sources: [FC Nantes](https://www.fcnantes.com/articles/article2809.php?num=49929), [Grenoble Foot 38](https://gf38.fr/fc-nantes-gf38-la-rencontre-reprogrammee-au-lundi-23-novembre-a-20h45/).
8. **Tai Po vs Kitchee (Hong Kong Premier League):** HKFA lists 21 Nov at 15:00 UTC+8, matching 07:00 UTC. Source: [HKFA fixtures](https://www.hkfa.com/en/competitions/fixtures?competition=2041&page=1&year=2026-2027).
9. **Arbroath vs Stenhousemuir (Scottish Championship):** SPFL lists 21 Nov at 15:00 GMT, matching 15:00 UTC. Source: [SPFL official fixtures](https://spfl.co.uk/).

### Pairing/date match but kickoff is uncertain — 1 case

10. **Al-Ain U17 vs Al-Wasl U17 (UAE U17 League A):** UAE FA and Al Wasl support the pairing/date, but show 16:35 and 16:00 UAE time respectively, a 35-minute discrepancy. Keep kickoff uncertain. Sources: [UAE FA](https://www.uaefa.ae/en/club/2), [Al Wasl official matches](https://www.alwaslsc.ae/matches).

### Pairing/date corroborated but kickoff mismatches — 1 case

11. **FC Sion vs Servette FC (Swiss Super League):** the official SFL calendar lists 21 Nov at 19:30 Swiss local time (CET), which converts to 18:30 UTC. The provider snapshot stores 19:30 UTC, a one-hour mismatch. Status remains scheduled. Source: [Swiss Football League calendar](https://sfl.ch/calendar/calendrier-superleague).

### Postponement corroborated; some original/replacement time fields incomplete — 4 cases

12. **Newcastle Jets vs Adelaide United (Ninja A-League Women):** Adelaide United confirms the 21 Nov away fixture was postponed due to stadium availability, but gives no original kickoff or replacement date/time. Source: [Adelaide United update](https://adelaideunited.com.au/news/ninja-a-league-women-fixture-updates/).
13. **Steaua București vs Chindia Târgoviște (Romania Liga 2):** FRF and CSA Steaua confirm the replacement on 23 Nov at 17:00 local; the original kickoff time is not established. Sources: [FRF preview](https://www.frf.ro/recomandate/avancronica-etapa-14-liga-2-casa-pariurilor-liderul-chindia-merge-in-ghencea-poli-timisoara-deplasare-la-suceava/), [CSA Steaua notice](https://www.csasteaua.ro/bilete-pentru-partida-steaua-chindia-targoviste/).
14. **Sporting Lagos vs Rivers United (Nigeria NPFL):** postponement and a 2 Dec reschedule are reported, but the provider's 21 Nov 18:00 UTC timestamp matches neither the reported original 18 Nov date nor the replacement. Mark kickoff mismatch; direct capture of the club's original social announcement remains unavailable. Sources: [PUNCH](https://punchng.com/sporting-rivers-united-clash-postponed-indefinitely/), [SportNewsAfrica](https://sportnewsafrica.com/en/alerts/npfl-sporting-lagos-v-rivers-united-moved-to-2-december/).
15. **FC Koper vs NK Aluminij Kidričevo (Slovenia Prva Liga):** NZS lists the replacement on 23 Nov at 17:30 local; the original kickoff time is not established. Source: [NZS match preview](https://www.nzs.si/podrocja/novinarji/novice/pred-tekmo-koper-aluminij-431042).

### Postponement, original kickoff and replacement schedule corroborated — 1 case

16. **SpVgg Greuther Fürth II vs SpVgg Unterhaching (Regionalliga Bayern):** Unterhaching confirms the original 21 Nov 14:00 CET kickoff (13:00 UTC), pitch-closure postponement and replacement on 16 March 2027 at 18:30 CET. Sources: [Unterhaching notice](https://www.spvggunterhaching.de/profis/auswaertsspiel-in-fuerth-muss-verlegt-werden/), [BFV matchday](https://www.bfv.de/mspw/regionalliga-bayern/2026-27/regionalliga-bayern-der-19.-spieltag).

## Thirteen future-kickoff / finished-status anomalies

The original qualification snapshot contained 13 records marked `finished` even though their kickoff timestamps were later than the snapshot capture time. Seven of these 13 anomalies are present in the 548-event sample; the other six are outside it. The seven sampled anomaly rows received separate targeted investigations, in addition to the 16 broad sample checks above. Raw provider values remain unchanged. The newer public-source checks sharpen the adjudication as follows:

- **Future schedule corroborated; provider `finished` status contradicted:**
  - **AEZ Zakakiou–Kedros Ayia Marina Skylloura** (sample): the frozen provider row has kickoff `2026-11-21T12:30:00Z` and status `finished`, while the capture occurred on 20 Nov. The Cyprus FA lists the exact pairing for 21 Nov at 14:30 Cyprus local time (= 12:30 UTC). Pairing, date and kickoff are corroborated; the status was impossible at capture. [Cyprus FA official fixture](https://www.cfa.com.cy/En/fixtures/68156121)
  - **Chadlington–Stonesfield** (sample): the official Hartwell & Witney District League lists the exact pairing on 21 Nov at 14:00 UK time (= 14:00 UTC). The provider's kickoff agrees, but its prior-day `finished` status does not. [Official match page](https://www.witneyfootball.co.uk/matchlge/1019/20261121-chadlington-stonesfield)
  - **Stanton Harcourt–East Hendred Reserves** and **Faringdon Town B–Chadlington Reserves** (outside sample): the official league site lists both pairings for 21 Nov at 14:00; the latter appears without a played score in the league results/fixtures listing. These corroborate scheduled fixtures, not completed matches. [Stanton Harcourt match page](https://www.witneyfootball.co.uk/fixtureslge/1025/20261121-stanton-harcourt-east-hendred-reserves?frt=all&fsea=all&offset=2&order=asc&sort=sref) · [Faringdon Town B listing](https://www.witneyfootball.co.uk/resultslge/1027?frt=all&fsea=35&order=desc&sort=sdate)
- **Administrative award/walkover evidence; not ordinary played results:**
  - **AO Pyrgos Pyrgiou–Leon Afrodision** (sample): the official EPS Chios detailed match record lists 21 Nov 2026 at 12:00 local time and `0–3 α.α.`. The provider's 10:00:47Z timestamp aligns with 12:00 local, but the result is an administrative award/walkover, not a played match. [EPS Chios official match detail](https://www.epsxiou.gr/results/display_game.php?game_id=10427) · [official schedule](https://www.epsxiou.gr/results/display_schedule.php?league_id=385)
  - **Apollon Volados–PAS Asklipiou** (outside sample): the official EPS Dodecanese 2026/27 results matrix records `3–0 α.α.`. This supports an administrative outcome; the matrix alone does not establish the precise kickoff instant. [EPS Dodecanese official results matrix](https://epsdod.gr/diorganoseis/g-katigoria/?enosi_league_id=499&enosi_main_league_id=3&enosi_period=14&enosi_tab=results)
  - **AO Arkadi Aggelianon–Talos Melidoniou** (sample): RethNea's 18 Nov report places the fixture in the 6th round on Sunday 22 Nov and records `0–3 α.α.`. This is secondary evidence of an administrative award and a date mismatch; no actual kickoff is established. [RethNea report](https://rethnea.gr/i-routina-apokta-endiaferon-sto-topiko/) [RethNea report](https://rethnea.gr/i-routina-apokta-endiaferon-sto-topiko/)
- **Pairing/date corroborated, result state conflicting:**
  - **AMS Nikopoli B–Makedonikos Litis B** (sample): the official EPS Macedonia team schedule lists the pairing on 21 Nov but currently shows no score. INSPORT separately lists `3–0 α.α.` for the pairing. Because the official schedule and secondary result display do not resolve the administrative decision, retain status outcome `uncertain`; exact kickoff remains unestablished. [EPS Macedonia team schedule](https://www.epsm.gr/table_team.asp?diorganosi=%CE%93+%CE%95%CE%A1%CE%91%CE%A3%CE%99%CE%A4%CE%95%CE%A7%CE%9D%CE%99%CE%9A%CE%97+-+2%CE%BF%CF%82+%CE%9F%CE%9C%CE%99%CE%9B%CE%9F%CE%A3&team=%CE%9C%CE%91%CE%9A%CE%95%CE%94%CE%9F%CE%9D%CE%99%CE%9A%CE%9F%CE%A3+%CE%9B%CE%97%CE%A4%CE%97%CE%A3+%CE%92) · [INSPORT listing](https://www.insport.gr/article.asp?code=20853)
- **Other unresolved or conflicting evidence:**
  - **GPS Proitos Neas Tirynthas–A.E.S. Methana:** the official Argolida schedule lists the pairing as date to be determined; the provider's precise date/time and any result remain unsupported.
  - **Mineros de Zacatecas Femenil–Agaveros F.C. Femenil** (sample): an NTR Zacatecas preview confirms the 21 Nov home fixture; the provider's prior-day `finished` status is contradicted. The preview gives no kickoff time; Sofascore and CheckLive both show 22:00 UTC, but their technical independence is unknown. No final result is inferred. [NTR preview](https://embed-rech-01.dialog.cm/ntrmedios/docs/09112026)
  - **AO Niki Sitias–AOS Koutsoura:** the 3–0 administrative result located belongs to the EPS Lasithi Cup, not proof of the alleged league fixture. Competition identity remains unresolved.
  - **Klub Futbolli Dymbëdhjeta–Antigonean FT** (sample): FSHF confirms competition membership, but no exact official pairing/date confirmation was found.
  - **Iteas Itias–Dafni Levaias:** the exact pairing is absent from the official EPS Florina 2026/27 round schedule, which lists other pairings. This is strong fixture-identity mismatch evidence; the cause of the provider's premature 3–0 final remains unknown.

**Interpretation:** do not label all 13 as provider errors or legitimate finals. They include confirmed upcoming fixtures with impossible statuses, administrative awards/walkovers, date/kickoff uncertainty, competition/pairing conflicts, and unresolved cases. Administrative awards and walkovers must be classified separately from played matches. Keep all flagged rows outside prediction eligibility until the six-field evidence records are complete.

## Verification tooling and CI

[PR #263](https://github.com/CyGhJa002/OpenFooty-Data-Engine/pull/263) added field-level evidence validation and design-weighted summaries. [PR #264](https://github.com/CyGhJa002/OpenFooty-Data-Engine/pull/264) added explicit status adjudication categories: `played`, `awarded`, `walkover`, `postponed`, `cancelled`, `scheduled`, `live`, and `abandoned`. Administrative awards/walkovers are separate from played-match outcomes.

PR #264's final Actions run [#44817699431](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44817699431) completed successfully: **293 tests passed** and Ruff reported all checks passed.

## Freshness checkpoint

The source freshness workflow is scheduled for 06:00 and 18:00 UTC (09:00 and 21:00 Kenya time). At the time of the historical checkpoint (01:10 EAT on 21 Nov), the 06:00 UTC run was not yet due; see the current freshness checkpoint at the top of this report. Do not dispatch an extra provider run to simulate scheduled evidence. Inspect the natural scheduled runs after they occur, including artifact upload and snapshot comparison.

## Safety and next work

- No SportsAPI Pro or other provider API requests were made for this verification pass.
- Private sample manifest, raw provider event IDs and raw evidence remain private; this report contains only public fixture names and public publisher URLs.
- Original provider records have not been rewritten.
- No canonical ingestion, production collection, model training or prediction use has been authorized.
- Continue verification beyond these 38 targeted cases, resolve source-family lineage before assigning independent status, expand the six-field evidence across the remaining 510 fixtures, then inspect the 21 Nov scheduled freshness snapshots.
- Do not compute a weighted quality rate until evidence records are fully structured and the denominators/uncertainty are explicit. Do not report conventional confidence intervals under the current one-observation-per-stratum design.


## Continuation update — independent reproduction and exact evidence coverage (21 November 2026)

The retained full-pagination artifact was downloaded again from workflow run [#44799888244](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44799888244), artifact ID `14660807543`. An offline rebuild of all 27 captured schedule pages reproduced the 6,149-event UTC-day frame and its SHA-256 exactly:

`d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec`

The deterministic sample was rebuilt using seed `20261120`. The rebuilt sample contains the same 548 event IDs in the same order as the retained manifest. The manifest/frame have not been silently changed.

### Exact field-level coverage

| Measure | Count |
|---|---:|
| Sampled fixtures | 548 |
| Fixtures with at least one checked field | 46 |
| Fixtures with all six fields checked | 43 |
| Fixtures with partial field coverage | 3 |
| Fixtures with no checked fields | 502 |
| Total possible field outcomes | 3,288 |
| Checked field outcomes | 273 |
| `not_checked` field outcomes | 3,015 |

The old `pending_fixture_count=0` value counts missing record objects only. It must not be interpreted as completed verification. PR #344 merged to main as `a9969bad5788f9a3b6fe5a9a20987d3ff94952b1` and adds a separate `field_verification_coverage` object to the offline JSON summary, with regression tests distinguishing missing records from incomplete fields.

### Remaining acceptance gaps

- 502 sampled fixtures still have no checked fields; 3 more have incomplete six-field records.
- No source family is yet technically verified independent of SportsAPI Pro (0/55).
- Every one of the 548 sampled strata has one selected event, so within-stratum variance and conventional design-based confidence intervals remain not estimable.
- The evidence reconstruction and reporting change made zero provider requests. The source remains enabled for qualification only; no operation allowlist, canonical ingestion, or prediction use was changed.


## Continuation update — 54-case evidence packet and private rebuild (21 November 2026)

The public evidence packet has expanded to 54 sampled fixtures and 62 source-family IDs. The lineage register maps all 62/62 IDs. All 62 families remain classified as upstream-independence **unknown**; no independent-source credit is inferred from official publisher status or separate domains.

The private six-field report was rebuilt offline in [workflow run #44874081316](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44874081316), artifact ID `14695481136`, SHA-256 digest:

`2365ab808cc3100ed6480cf50b7d1d97c29d630e246fd0f1fca0a627873b148d`

### Updated field-level coverage

| Measure | Count |
|---|---:|
| Sampled fixtures | 548 |
| Fixtures with at least one checked field | 54 |
| Fixtures with all six fields checked | 51 |
| Fixtures with partial field coverage | 3 |
| Fixtures with no checked fields | 494 |
| Total possible field outcomes | 3,288 |
| Checked field outcomes | 321 |
| `not_checked` field outcomes | 2,967 |

The official Belgian Pro League schedule records KAS Eupen–Sporting Hasselt at 15:00 CET (14:00 UTC), while the provider sample records 15:00 UTC. This is recorded as a one-hour kickoff mismatch; the away-team name is treated as an alias.

The official NFSBiH U17 schedule does not list the provider's FK Sloga Doboj U17–FK Sarajevo U17 pairing in Round 14. It lists different opponents for both clubs. The kickoff and status outcomes are recorded as `not_found`, not as a proven cancellation or false fixture.

The Marconi Stallions–Sydney Olympic status remains uncertain because the captured official pages establish the planned fixture but not its post-kickoff state. The remaining new cases retain documented official-name aliases.

The original frame and sample remain unchanged:

- Frame: 6,149 events; SHA-256 `d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec`.
- Sample: 548 fixtures; seed `20261120`; manifest SHA-256 `466868e1c84c2a2ec4a7c3fb9ae12775980450be3b5c90a4b0391fdbbc0f0400`.

All 548 strata still have one selected event, so design-based confidence intervals remain not estimable. The report makes no global accuracy claim. The offline rebuild made zero provider requests; SportsAPI Pro remains qualification-only, with no canonical ingestion or prediction use. Layer 9 remains **IN PROGRESS**.


## Continuation update — 65-case evidence packet and private rebuild (21 November 2026)

The public evidence packet now contains 65 sampled fixtures and 71 source-family IDs. The lineage register maps all 71/71 IDs. All 71 families remain classified as upstream-independence **unknown**; no independent-source credit is inferred from official publisher status or separate domains.

The private six-field report was rebuilt offline in [workflow run #44874851702](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44874851702), artifact ID `14694914965`, SHA-256 digest:

`65ce2d0f0f4d881597a9e3f6a32c998dce783d3ecf93ddfdb3b81a76cdc1419d`

### Updated field-level coverage

| Measure | Count |
|---|---:|
| Sampled fixtures | 548 |
| Fixtures with at least one checked field | 65 |
| Fixtures with all six fields checked | 62 |
| Fixtures with partial field coverage | 3 |
| Fixtures with no checked fields | 483 |
| Total possible field outcomes | 3,288 |
| Checked field outcomes | 387 |
| `not_checked` field outcomes | 2,901 |

Important evidence qualifications:

- KAS Eupen–Sporting Hasselt: the official Belgian Pro League's 15:00 CET kickoff converts to 14:00 UTC; the provider sample records 15:00 UTC.
- FK Sloga Doboj U17–FK Sarajevo U17: the official NFSBiH Round 14 schedule lists different opponents for both clubs. Kickoff and status are `not_found`; this is not described as a proven cancellation or false fixture.
- FK Veleçiku–KF Gramshi: the official FSHF PDF lists 15:00, while local reporting says the fixture moved to 13:00. The provider matches the reported revision, but kickoff remains uncertain pending an updated federation notice.
- Devonshire Cougars–St. George's: 21:00 AST on 20 November converts to 01:00 UTC on 21 November. Post-kickoff status remains uncertain.
- Central Argentino–Villa Cubas: 22:15 Argentina local time on 20 November converts to 01:15 UTC on 21 November; the post-match report confirms a 2–1 result, while the provider's pre-kickoff status was appropriate.
- FSHF's Partizani U17 and KFF Vllaznia schedules contain 00:00 or ambiguous status fields; those outcomes remain uncertain.

The original frame and sample remain unchanged:

- Frame: 6,149 events; SHA-256 `d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec`.
- Sample: 548 fixtures; seed `20261120`; manifest SHA-256 `466868e1c84c2a2ec4a7c3fb9ae12775980450be3b5c90a4b0391fdbbc0f0400`.

All 548 strata still have one selected event, so design-based confidence intervals remain not estimable. The report makes no global accuracy claim. The offline rebuild made zero provider requests; SportsAPI Pro remains qualification-only, with no canonical ingestion or prediction use. Layer 9 remains **IN PROGRESS**.


## Continuation update — 68-case evidence and identity-resolution output (21 November 2026)

The latest offline rebuild succeeded in [workflow run #44876550515](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44876550515). Private artifact ID `14695649741`; SHA-256:

`5dbee1a2b69d84f6f4b34bf6f28c6735ea891e2c63185c6b7a596266d6e9ee11`

### Six-field evidence coverage

| Measure | Count |
|---|---:|
| Sampled fixtures | 548 |
| Fixtures with any checked field | 68 |
| Fixtures with all six fields checked | 65 |
| Fixtures with partial coverage | 3 |
| Fixtures with no checked fields | 480 |
| Possible field outcomes | 3,288 |
| Checked field outcomes | 405 |
| `not_checked` field outcomes | 2,883 |

The 74 source-family IDs are all mapped in the lineage register; all remain upstream-independence `unknown`, with zero technically verified independent families. Confidence intervals remain not estimable because the frozen design selects one event per stratum.

### Identity register and unresolved queue

The offline builder produced:

- **209 evidence-backed identity mappings**: 123 teams, 57 competitions, 17 countries and 12 fixtures.
- 113 exact evidence-supported mappings and 96 documented alias mappings.
- **3,137 unresolved queue items**: 972 teams, 477 competitions, 123 countries, 536 fixtures, 491 status-verification items and 538 competition-season records awaiting explicit season metadata.
- Queue statuses: 2,496 unverified; 538 missing season metadata; 34 ambiguous; 26 alias review; 25 held uncertain; 17 held conflict; 1 missing source identifier.

Every promoted mapping has a canonical ID, evidence references and an original-observation hash. Every unresolved item retains its original observation and hash and has no canonical ID. The provider sample exposes `tournament_id` but no explicit `season_id` or season label; these are queued rather than inferred. The builder made zero provider requests.

The original frame (6,149 events), sample (548 fixtures), seed `20261120`, frame hash `d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec` and manifest hash `466868e1c84c2a2ec4a7c3fb9ae12775980450be3b5c90a4b0391fdbbc0f0400` remain unchanged.

SportsAPI Pro remains qualification-only; full scheduled pagination is capped at 30 requests/run, with at most 60 of the 100 daily requests across two captures. No canonical ingestion, training or prediction use is enabled. Layer 9 remains **IN PROGRESS**.
