# Layer 4 — 20-competition free-tier fixture coverage

**Capture:** 28 November 2026 04:14 UTC  
**Future window:** 28 November 2026 04:14 UTC to 6 December 2026 00:00 UTC (end exclusive)  
**Decision:** retain as quarantine evidence; no canonical ingestion or prediction activation.

## Summary

- Registered competitions assessed: **20**.
- Competitions with future observations in the primary three-provider capture: **14/20**. A separate API Ninjas trial adds seven TFF-matched Süper Lig fixtures, taking the combined retained evidence base to **15/20**.
- Future observations selected for identity/time-valid reconciliation: **480** (DataSportsAPI 188, football-data.org 89, Highlightly 203). A lifecycle audit classifies **470 as active scheduled** and **10 as postponed**.
- Exact fixture identity groups: **403**.
- Exact cross-provider match groups: **72**.
- Raw kickoff conflict groups: **2**; both are now adjudicated against the official Lega B calendar, which confirms DataSportsAPI's UTC times and identifies Highlightly's values as conflicting.
- Source-only groups: **329**.
- Ambiguous duplicate groups: **0**.
- Initial provider qualification retained **10,394** observations across 10,394 unique provider IDs; all passed initial identity and time validity checks. These raw totals are not a deduplicated fixture count.
- No minimum daily or per-competition fixture volume is an acceptance requirement.

## Competition activity matrix

| Competition | Activity in window | Providers | Observations | Exact shared groups |
|---|---|---:|---:|---:|
| Premier League | OBSERVED_IN_WINDOW | 3 | 71 | 12 |
| Championship | OBSERVED_IN_WINDOW | 3 | 56 | 3 |
| La Liga | OBSERVED_IN_WINDOW | 3 | 44 | 7 |
| Segunda División | OBSERVED_IN_WINDOW | 2 | 28 | 3 |
| Bundesliga | OBSERVED_IN_WINDOW | 3 | 39 | 8 |
| 2. Bundesliga | OBSERVED_IN_WINDOW | 2 | 26 | 5 |
| Serie A | OBSERVED_IN_WINDOW | 3 | 36 | 11 |
| Serie B | OBSERVED_IN_WINDOW | 2 | 36 | 10 |
| Ligue 1 | OBSERVED_IN_WINDOW | 3 | 37 | 4 |
| Ligue 2 | OBSERVED_IN_WINDOW | 1 | 8 | 0 |
| UEFA Champions League | NO_TARGET_OBSERVATIONS_IN_WINDOW | 0 | 0 | 0 |
| UEFA Europa League | NO_TARGET_OBSERVATIONS_IN_WINDOW | 0 | 0 | 0 |
| UEFA Conference League | NO_TARGET_OBSERVATIONS_IN_WINDOW | 0 | 0 | 0 |
| Eredivisie | OBSERVED_IN_WINDOW | 2 | 22 | 0 |
| Primeira Liga | OBSERVED_IN_WINDOW | 2 | 21 | 0 |
| Premiership | OBSERVED_IN_WINDOW | 2 | 35 | 9 |
| Süper Lig | NO_TARGET_OBSERVATIONS_IN_WINDOW | 0 | 0 | 0 |
| Saudi Pro League | OBSERVED_IN_WINDOW | 1 | 21 | 0 |
| FIFA World Cup | COMPLETED_NO_UPCOMING_FIXTURES | 0 | 0 | 0 |
| Africa Cup of Nations | WAITING_FOR_FINALS_DRAW_AND_MATCH_SCHEDULE | 0 | 0 | 0 |

## Official adjudication — two Serie B kickoff conflicts

The raw disagreements remain preserved. The official Lega B calendar independently confirms the DataSportsAPI instant for both fixtures; Highlightly's timestamps conflict with the published schedule.

| Fixture | Official Italy local kickoff | Official UTC | DataSportsAPI UTC | Highlightly UTC | Adjudication |
|---|---|---|---|---|---|
| Juve Stabia – Benevento | 5 Dec, 19:30 CET | 2026-12-05T18:30:00Z | 2026-12-05T18:30:00Z | 2026-12-05T14:00:00Z | DataSportsAPI exact; Highlightly 4h 30m early |
| Pisa – Sampdoria | 4 Dec, 20:30 CET | 2026-12-04T19:30:00Z | 2026-12-04T19:30:00Z | 2026-12-05T14:00:00Z | DataSportsAPI exact; Highlightly 18h 30m late |

Official references: [Lega B Matchday 15 calendar](https://www.legab.it/seriebkt/calendario/2026-2027/stagione-regolare/15) and [Juve Stabia fixture calendar](https://www.legab.it/seriebkt/calendario/2026-2027/stagione-regolare/juve-stabia).

## Interpretation and controls

- An exact cross-provider group is a corroboration candidate, not official schedule verification or proof that providers have independent upstream origins.
- A source-only group is not automatically an error; absence from another provider is not evidence of a cancelled or missing fixture.
- UEFA Champions League, Europa League and Conference League had no observations in this capture window. The 2026 FIFA World Cup is complete; AFCON 2027 finals fixtures await publication.
- Süper Lig had no provider observations in this window. This is an unresolved source-coverage question until checked against the official schedule; it is not treated as proof of zero scheduled fixtures.
- Ligue 2 had eight Highlightly observations but no independent provider match in this sample; it remains a single-source group for this window.
- Team-name alias candidates remain manual-review suggestions only; no fuzzy matching or canonical IDs are created.
- Provider IDs, UTC kickoff values, raw lifecycle labels, source URLs, retrieval timestamps, response hashes and record hashes are retained in the machine-readable report where supplied.
- No canonical ingestion, source ranking change, model activation, training or prediction change was made.

## Provider request allocation

- DataSportsAPI: 30 upcoming-date requests and 15 recent-date requests; 6,283 total records, 13 target competitions.
- Highlightly: 30 upcoming-date requests and 14 recent-date requests; 3,926 total records, 13 target competitions.
- football-data.org: 1 competition catalogue, 1 upcoming matches and 1 recent matches request; 185 total records, 9 target competitions.

## Reproducibility

- GitHub Actions run: [46106135919](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46106135919).
- Artifact: `free-tier-provider-qualification-46106135919` (ID `15247049886`, retained 90 days).
- Artifact ZIP SHA-256: `23b378e179963ee50ff8dc9b5a1057dfcdc7c75c965caf416a395e0b6e98d5d5`.
- Machine-readable reconciliation JSON SHA-256: `2c6d56e324a9365438acce1a51ee276f52d628abf02b1ebf13a2b4a77b89b1e5`.
- Original raw responses and qualification bundle remain in the GitHub Actions artifact; this report and JSON preserve the reconciled results.

## Official calendar cross-check — Süper Lig

The official Turkish Football Federation (TFF) 2026/27 Matchweek 13 schedule lists **seven fixtures inside this capture window**. The primary three-provider run returned zero Süper Lig observations, but a separate API Ninjas trial returned all seven. After matching the ordered pairings through explicit team-name variants and converting Türkiye local times (UTC+3) to UTC, the API Ninjas sample matches the official schedule **7/7**.

| Date (Türkiye local time) | Kickoff | Fixture |
|---|---:|---|
| 28 November 2026 | 16:00 | Samsunspor – Gençlerbirliği |
| 28 November 2026 | 19:00 | Gaziantep FK – Amed Sportif Faaliyetler |
| 29 November 2026 | 13:30 | Arca Çorum FK – Kocaelispor |
| 29 November 2026 | 16:00 | Eyüpspor – İstanbul Başakşehir |
| 29 November 2026 | 19:00 | Fenerbahçe – Erzurumspor |
| 30 November 2026 | 19:00 | Göztepe – Trabzonspor |
| 30 November 2026 | 21:00 | Beşiktaş – Galatasaray |

Official reference: [TFF — 2026/27 Trendyol Süper Lig fixture list](https://www.tff.org/Default.aspx?hafta=1&hafta=15&hafta=17&hafta=18&hafta=19&hafta=29&hafta=34&hafta=5&hafta=6&hafta=7&hafta=8&hafta=9&kulupID=3604&pageId=198).


### API Ninjas retained-trial evidence

- Trial window: 28–30 November 2026; seven Süper Lig observations, all marked scheduled.
- All seven have provider fixture IDs, team IDs and UTC kickoff timestamps; no missing team IDs or invalid UTC kickoff values were reported.
- Official TFF ordered pairings and kickoff times matched 7/7 after the explicit team-name variants shown above. This is a manual cross-check, not automatic canonical identity resolution.
- API Ninjas trial run [#46052427098](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46052427098), artifact ID `15224309620`, ZIP SHA-256 `0f9d4e71291df3b7b82f0ff37e187ea55d6f66b4dc30a2ce945c0cf0d4ffe3f6`.
- The primary three-provider matrix remains unchanged; the combined retained evidence base now has observations in 15/20 targets. This does not establish API Ninjas coverage for the rest of the eight-day window, independent upstream lineage, canonical team IDs, or source promotion.

## Lifecycle audit and Saudi Pro League official cross-check

The 480 identity/time-valid future observations include provider-native lifecycle states. They are not all active upcoming fixtures.

- Active scheduled states observed: `notstarted`, `not started`, `timed`, `scheduled` — **470 observations**.
- Non-active postponed state: **10 observations** — nine Saudi Pro League and one Scottish Premiership.
- Excluding postponed rows from active-fixture matching gives **393 active identity groups**: 72 exact cross-provider groups, two kickoff conflicts, 319 source-only groups and zero ambiguous duplicate groups.
- The original 480-observation and 403-group totals remain preserved as the full future-dated observation audit. Postponed rows remain in provenance and lifecycle history, but must not be shown as upcoming fixtures.

### Saudi Pro League — official schedule verification

DataSportsAPI returned 21 future-dated Saudi Pro League rows: **12 `notstarted` and nine `postponed`**. The official Saudi Pro League 2026/27 schedule lists 12 active fixtures in this window. All 12 `notstarted` rows match the official ordered pairings and UTC kickoffs exactly.

| UTC kickoff | Fixture |
|---|---|
| 2026-11-28 12:15Z | Al-Hazem – Al-Nassr |
| 2026-11-28 14:20Z | Al-Ettifaq – Al-Hilal |
| 2026-11-28 17:30Z | Al-Ahli – Al-Taawoun |
| 2026-12-03 14:40Z | Al-Shabab – Al-Ettifaq |
| 2026-12-03 14:45Z | Al-Taawoun – Abha |
| 2026-12-03 17:30Z | Al-Hilal – Diriyah |
| 2026-12-04 12:40Z | NEOM – Al-Kholood |
| 2026-12-04 12:55Z | Al-Khaleej – Al-Ittihad |
| 2026-12-04 15:15Z | Al-Ahli – Al-Faisaly |
| 2026-12-04 17:30Z | Al-Nassr – Al-Qadsiah |
| 2026-12-05 12:15Z | Al-Fayha – Al-Fateh |
| 2026-12-05 14:40Z | Al-Riyadh – Al-Hazem |

Official references: [Saudi Pro League Matchweek 13 fixture list](https://www.spl.com.sa/en/fixtures-results) and [official 2026/27 Matchweek 14 schedule PDF](https://images.spl.com.sa/image/private/fl_attachment/prd/m54jmnwpd2embhoz8bvb.pdf).

### Engineering implication

The reconciliation layer now classifies lifecycle state before calculating active upcoming-fixture coverage (PR #857). It preserves every provider-native status and raw row, excludes postponed/cancelled/abandoned records from the active catalogue, and fails closed for unknown states. The 28 November capture predates the merge; live verification against the next scheduled post-merge capture remains pending.

## Ligue 2 — official Matchday 14 coverage cross-check

The official LFP 2026/27 calendar lists nine Ligue 2 Matchday 14 fixtures for the weekend of 4 December 2026. The eight Highlightly fixture observations in this capture match eight of those nine ordered pairings. **Rodez Aveyron Football – Stade de Reims** is present in the official calendar but absent from the Highlightly capture.

| Official Matchday 14 pairing | Highlightly observation |
|---|---|
| FC Annecy – Stade Lavallois | Matched |
| US Boulogne CO – Pau FC | Matched |
| Clermont Foot 63 – FC Metz | Matched |
| Dijon FCO – FC Sochaux-Montbéliard | Matched |
| USL Dunkerque – Red Star FC | Matched |
| Grenoble Foot 38 – En Avant Guingamp | Matched |
| Montpellier Hérault SC – FC Nantes | Matched |
| AS Saint-Étienne – AS Nancy Lorraine | Matched |
| Rodez Aveyron Football – Stade de Reims | **Not observed** |

The LFP calendar source confirms the matchweek and pairings but does not provide exact kickoff times in this listing. This cross-check validates fixture identity and identifies a missing provider observation; it does not adjudicate kickoff timestamps. Ligue 2 remains a single-provider observation set in the primary capture.

Official references: [LFP 2026/27 Ligue 2 calendar](https://www.lfp.fr/article/ligue-2-bkt-le-calendrier-de-la-saison-2026-2027) and [official calendar PDF](https://www.lfp.fr/assets/L2_BKT_2627_CALENDRIER_1_b72bdd1ad8.pdf).

