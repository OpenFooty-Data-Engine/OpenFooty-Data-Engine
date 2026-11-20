# Stratified Fixture Verification — Interim Progress

**As of:** 2026-11-21  
**Repository:** [OpenFooty-Data-Engine](https://github.com/CyGhJa002/OpenFooty-Data-Engine)  
**Tracking issue:** [#253 — Build a reproducible stratified fixture-accuracy audit](https://github.com/CyGhJa002/OpenFooty-Data-Engine/issues/253)

## Scope and interpretation


## Current status — 20 structured fixture records (21 Nov 2026, 01:38 EAT)

The seven sampled temporal anomalies and the 13 broad schedule/publisher checks are now represented in the private six-field verification ledger.

- Latest offline workflow run: [#44831030337](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44831030337), private artifact `sportsapipro-stratified-fixture-sample-44831030337` (ID `14677195066`).
- Artifact inspection confirms 548 manifest rows, 548 verification records and 20 records with structured evidence.
- **117 of 3,288 field outcomes are populated; 3,171 remain `not_checked`.** The 528 fixtures without any structured evidence remain pending.
- **29 source families** appear in the evidence; all 29 remain `unknown`. Verified-independent family count is zero.
- Status adjudications: **9 scheduled, 6 postponed, 3 awarded and 1 walkover** (19 classified fixtures). Dymbëdhëta–Antigonean remains `not_found` within the three official FSHF reports reviewed; it is included in the 20 records but is not treated as a confirmed fixture.
- AMS Nikopoli B–Makedonikos Litis B is now **awarded** based on the current official EPS Macedonia programme (`3–0 α.α.`); its actual kickoff remains uncertain.
- Mineros de Zacatecas Femenil–Agaveros is supported as a scheduled 21 Nov fixture by the NTR Zacatecas preview; its kickoff remains uncertain because the preview gives no time and aggregator upstream independence is unknown.
- The generated summary explicitly reports `NOT_ESTIMABLE_FROM_CURRENT_DESIGN` for the confidence interval.

These 20 fixtures are a targeted evidence-development subset, not a random sample and not an accuracy estimate. Do not calculate a weighted accuracy rate from them. No provider/API requests were made.

### Next freshness checkpoint

The natural freshness captures are scheduled for 06:00 and 18:00 UTC (09:00 and 21:00 EAT). At 01:38 EAT, the first capture is still ahead. Inspect the natural 09:00 EAT run and its artifact; then inspect the 21:00 EAT capture. Do not manually dispatch the provider freshness workflow.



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

This was the anomaly-only checkpoint before the 13 broad cases were added. The current 20-record status and counts are given at the top of this report.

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


The private deterministic sample contains **548 fixtures across 548 non-empty strata**. The audit has completed **13 broad schedule/publisher checks** and, separately, **7 anomaly-specific investigations** for sampled rows. These are distinct records, so **20 of the 548 sampled fixtures have received some targeted public-source review**.

The 13 broad checks are an evidence-development subset selected because relevant public schedule/decision records could be located; the 7 anomaly-specific reviews focus on temporal-status conflicts. They are now represented as structured six-field records, with `uncertain`, `mismatch` and `not_found` retained where appropriate. They are **not a new random sample**. Do not use them to estimate accuracy for the 548-event sample or the full provider frame.

No source family has yet been upgraded to `verified_independent`. Official publisher status, competition authority, and technical upstream independence are separate questions. Where a publisher or aggregator's upstream data lineage is unknown, retain `unknown`.

The current one-event-per-stratum design still does not support conventional design-based variance estimation. Do not publish a confidence interval or a weighted accuracy rate from this interim subset.

## Thirteen sampled fixtures reviewed

### Pairing, date and kickoff instant corroborated — 7 cases

1. **United vs Al Wahda (UAE Pro League):** league and club schedule publications show 21 Nov at 19:25 UAE time, matching the sample's 15:25 UTC instant. Sources: [UAE Pro League fixtures](https://www.uaeproleague.ae/en/fixtures), [United FC fixtures](https://utdfc.ae/en/matches/upcoming).
2. **Teuta vs KF Laçi (Albania Abissnet Superiore):** FSHF's 18 and 19 Nov notices specify 21 Nov at 16:00 Albania time, matching 15:00 UTC. FSHF regulations state that the federation determines match dates/times and may amend them. Sources: [FSHF calendar](https://fshf.org/sq/abissnet-superiore-percaktohet-kalendari-nga-java-e-12-te-deri-ne-javen-e-18-te/), [FSHF matchweek preview](https://fshf.org/sq/rikthehet-abissnet-superiore-java-e-12-te-nis-te-premten-dhe-mbyllet-te-diele/), [FSHF competition regulations](https://fshf.org/wp-content/uploads/2024/08/Rregullore-e-Aktivitetit-Abissnet-Superiore-2025-2026.pdf).
3. **Interclube vs Atlético Petróleos de Luanda (Angola Girabola):** the official ANCAF/Girabola calendar displays the pairing on 21 Nov at 16:00 Angola time, matching 15:00 UTC. ANCAF's Competition Directorate says scheduling/programming is the league organizer's responsibility. Sources: [official Girabola calendar](https://www.ligaunitelgirabola.com/competicao/2026-27?tab=calendario), [ANCAF scheduling notice](https://www.ligaunitelgirabola.com/news/comunicado-oficial-004-dce-ancaf-2026).
4. **Şamaxı vs Turan Tovuz (Azerbaijan Misli Premier League):** AFFA's referee appointment notice and PFL's calendar both list 21 Nov at 14:30 Baku time, matching 10:30 UTC. Treat AFFA/PFL as one competition-authority family unless separate technical lineage is established. Sources: [AFFA appointments](https://www.affa.az/index.php/news/misli-premyer-liqas-xii-turun-tyinatlar/81878), [PFL calendar](https://pfl.az/t%C9%99qvim).
5. **Central Coast Mariners vs Perth Glory (A-League Men):** the two clubs' official previews list 17:00 AEDT and 14:00 AWST respectively; both convert to 06:00 UTC. Sources: [Central Coast Mariners](https://ccmariners.com.au/news/mariners-own-diesel-herrington-makes-socceroos-debut/), [Perth Glory](https://perthglory.com.au/news/alm-match-preview-refreshed-glory-ready-to-replicate-home-success-on-the-road/).
6. **1. FC Nürnberg vs Eintracht Braunschweig (Germany 2. Bundesliga):** DFB Datencenter lists 21 Nov at 13:00 CET, matching 12:00 UTC. Sources: [DFB matchweek](https://datencenter.dfb.de/competitions/3/seasons/current/current_matchweek?datacenter_name=datencenter), [Nürnberg team schedule](https://datencenter.dfb.de/teams/1-fc-nuernberg), [DFB referee appointments](https://datencenter.dfb.de/global_referee_schedule).
7. **FC Nantes vs Grenoble Foot 38 (France Ligue 2):** LFP confirms the original 21 Nov 14:00 CET kickoff (13:00 UTC) and its postponement to 23 Nov at 20:45. The provider's original kickoff and `postponed` status agree. Sources: [LFP notice](https://www.lfp.fr/article/fc-nantes-grenoble-foot-38-decale-au-lundi-23-novembre-a-20-h-45), [FC Nantes notice](https://www.fcnantes.com/articles/article2809.php?num=49929), [Grenoble Foot 38 notice](https://gf38.fr/fc-nantes-gf38-la-rencontre-reprogrammee-au-lundi-23-novembre-a-20h45/).

### Pairing/date match but kickoff is uncertain — 1 case

8. **Al-Ain U17 vs Al-Wasl U17 (UAE U17 League A):** the pairing/date are supported by UAE FA and Al Wasl club schedule pages, but the pages show 16:35 and 16:00 UAE local time respectively, a 35-minute discrepancy. The provider's 12:35 UTC instant matches the 16:35 display, not the club's 16:00 display. Keep kickoff outcome `uncertain`; do not count as exact. Sources: [UAE FA Al Wasl page](https://www.uaefa.ae/en/club/2), [Al Wasl official matches](https://www.alwaslsc.ae/matches).

### Postponement corroborated; some original/replacement time fields incomplete — 4 cases

9. **Newcastle Jets vs Adelaide United (Ninja A-League Women):** the provider status is `postponed`. Adelaide United's 11 Nov notice confirms the 21 Nov away fixture was postponed due to stadium availability, but does not state the original kickoff time or replacement date/time. Source: [Adelaide United fixture update](https://adelaideunited.com.au/news/ninja-a-league-women-fixture-updates/). A previous issue comment incorrectly described the provider status as `notstarted`; that statement was withdrawn and corrected in Issue #253.
10. **Steaua București vs Chindia Târgoviște (Romania Liga 2):** provider status is `postponed`. FRF's 19 Nov round preview and CSA Steaua's ticket notice confirm the match on 23 Nov at 17:00 local time. The original kickoff time needs a separate authoritative record. Sources: [FRF round preview](https://www.frf.ro/recomandate/avancronica-etapa-14-liga-2-casa-pariurilor-liderul-chindia-merge-in-ghencea-poli-timisoara-deplasare-la-suceava/), [CSA Steaua ticket notice](https://www.csasteaua.ro/bilete-pentru-partida-steaua-chindia-targoviste/), [Steaua official schedule](https://steaua-bucuresti.ro/).
11. **Sporting Lagos vs Rivers United (Nigeria NPFL):** provider status is `postponed`, but its stored kickoff is 21 Nov 18:00 UTC. Reporting on the NPFL's postponement notice and Sporting Lagos's subsequent official club announcement says the fixture was moved to 2 Dec. The provider's 21 Nov timestamp is therefore stale or wrong unless a further official schedule revision is found. Sources: [Punch report of NPFL postponement](https://punchng.com/sporting-rivers-united-clash-postponed-indefinitely/), [SportNewsAfrica report of club reschedule](https://sportnewsafrica.com/en/alerts/npfl-sporting-lagos-v-rivers-united-moved-to-2-december/). The club's original announcement was reported from its official social account; retain the direct-capture limitation.
12. **FC Koper vs NK Aluminij Kidričevo (Slovenia Prva Liga):** provider status is `postponed`. NZS and FC Koper list the replacement fixture on 23 Nov at 17:30 local time. The original kickoff needs separate authoritative confirmation. Sources: [NZS match preview](https://www.nzs.si/podrocja/novinarji/novice/pred-tekmo-koper-aluminij-431042), [NZS fixtures](https://www.nzs.si/klubi/moski/prva-liga-telemach/tekme?page=0%2C2&tab=all), [FC Koper schedule](https://fckoper.si/sezona/?section=spored).

### Postponement, original kickoff and replacement schedule corroborated — 1 case

13. **SpVgg Greuther Fürth II vs SpVgg Unterhaching (Regionalliga Bayern):** provider status is `postponed` and the sample kickoff is 21 Nov at 13:00 UTC. Unterhaching's official 18 Nov notice confirms the original 14:00 CET kickoff, the pitch-closure postponement and the replacement date of 16 March 2027 at 18:30. BFV lists the rescheduled match outside the original matchday. Sources: [Unterhaching official notice](https://www.spvggunterhaching.de/profis/auswaertsspiel-in-fuerth-muss-verlegt-werden/), [BFV matchday page](https://www.bfv.de/mspw/regionalliga-bayern/2026-27/regionalliga-bayern-der-19.-spieltag).

## Thirteen future-kickoff / finished-status anomalies

The original qualification snapshot contained 13 records marked `finished` even though their kickoff timestamps were later than the snapshot capture time. Seven of these 13 anomalies are present in the 548-event sample; the other six are outside it. The seven sampled anomaly rows received separate targeted investigations, in addition to the 13 broad sample checks above. Raw provider values remain unchanged. The newer public-source checks sharpen the adjudication as follows:

- **Future schedule corroborated; provider `finished` status contradicted:**
  - **AEZ Zakakiou–Kedros Ayia Marina Skylloura** (sample): the frozen provider row has kickoff `2026-11-21T12:30:00Z` and status `finished`, while the capture occurred on 20 Nov. The Cyprus FA lists the exact pairing for 21 Nov at 14:30 Cyprus local time (= 12:30 UTC). Pairing, date and kickoff are corroborated; the status was impossible at capture. [Cyprus FA official fixture](https://www.cfa.com.cy/En/fixtures/68156121)
  - **Chadlington–Stonesfield** (sample): the official Hartwell & Witney District League lists the exact pairing on 21 Nov at 14:00 UK time (= 14:00 UTC). The provider's kickoff agrees, but its prior-day `finished` status does not. [Official match page](https://www.witneyfootball.co.uk/matchlge/1019/20261121-chadlington-stonesfield)
  - **Stanton Harcourt–East Hendred Reserves** and **Faringdon Town B–Chadlington Reserves** (outside sample): the official league site lists both pairings for 21 Nov at 14:00; the latter appears without a played score in the league results/fixtures listing. These corroborate scheduled fixtures, not completed matches. [Stanton Harcourt match page](https://www.witneyfootball.co.uk/fixtureslge/1025/20261121-stanton-harcourt-east-hendred-reserves?frt=all&fsea=all&offset=2&order=asc&sort=sref) · [Faringdon Town B listing](https://www.witneyfootball.co.uk/resultslge/1027?frt=all&fsea=35&order=desc&sort=sdate)
- **Administrative award/walkover evidence; not ordinary played results:**
  - **AO Pyrgos Pyrgiou–Leon Afrodision** (sample): the official EPS Chios detailed match record lists 21 Nov 2026 at 12:00 local time and `0–3 α.α.`. The provider's 10:00:47Z timestamp aligns with 12:00 local, but the result is an administrative award/walkover, not a played match. [EPS Chios official match detail](https://www.epsxiou.gr/results/display_game.php?game_id=10427) · [official schedule](https://www.epsxiou.gr/results/display_schedule.php?league_id=385)
  - **Apollon Volados–PAS Asklipiou** (outside sample): the official EPS Dodecanese 2026/27 results matrix records `3–0 α.α.`. This supports an administrative outcome; the matrix alone does not establish the precise kickoff instant. [EPS Dodecanese official results matrix](https://epsdod.gr/diorganoseis/g-katigoria/?enosi_league_id=499&enosi_main_league_id=3&enosi_period=14&enosi_tab=results)
  - **AO Arkadi Aggelianon–Talos Melidoniou** (sample): RethNea reports a `0–3 α.α.` administrative outcome in its 6th-round preview, but a direct EPS Rethymnou match record for this exact event was not located. Keep this evidence provisional; do not label it officially confirmed. [RethNea report](https://rethnea.gr/i-routina-apokta-endiaferon-sto-topiko/)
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
- Continue verification beyond these 20 targeted cases, resolve source-family lineage before assigning independent status, expand the six-field evidence across the remaining 528 fixtures, then inspect the 21 Nov scheduled freshness snapshots.
- Do not compute a weighted quality rate until evidence records are fully structured and the denominators/uncertainty are explicit. Do not report conventional confidence intervals under the current one-observation-per-stratum design.
