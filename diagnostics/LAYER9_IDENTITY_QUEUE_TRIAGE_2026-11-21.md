# Layer 9 identity-queue triage — 21 November 2026

## Scope and method

This triage uses the private integrated audit artifact from run `44911286440` (artifact `14709693240`) and its `unresolved_identity_queue.json`. It does not modify or promote any identity. Queue priority is based on existing status plus the sum of retained sample `design_weight` values for each entity. Design weight is a population-impact indicator, not evidence of correctness or an automatic resolution rule.

## Queue baseline

| Status | Items |
|---|---:|
| Unverified | 4,571 |
| Missing season metadata | 694 |
| Source metadata observed but unmapped | 36 |
| Held uncertain | 45 |
| Held conflict | 12 |
| Missing source identifier | 1 |
| **Total** | **5,359** |

Entity-type counts: 1,922 teams; 978 fixtures; 973 fixture-status records; 730 competition-season records; 637 competitions; 119 countries. The 5,359 count is queue items across entity types, not unique fixtures.

## Highest-weight missing-season records

The first 25 competition-season queue items by summed design weight are listed below. These are the best candidates for a bounded evidence-gathering batch because resolving a higher-weight item could affect more of the represented population. All remain unresolved until an authoritative source provides explicit season/competition context and the crosswalk is validated.

| Rank | Country | Provider tournament ID | Competition / group | Weight | Sample event example |
|---:|---|---:|---|---:|---|
| 1 | TR | `148361` | İstanbul 1. Amatör Ligi, 5. Grup | 132.5 | `17230207` — Kocasinanspor vs Beyoğlu Gelişimspor |
| 2 | TR | `179025` | U17 Gelişim Ligi, 2. Grup | 132.5 | `17067004` — Tekirdağspor U17 vs Büyükçekmecegücü FK U17 |
| 3 | EN | `105646` | Isthmian League, South East Division | 99 | `16549063` — Ashford United vs Sheppey United |
| 4 | EN | `2348` | National League North | 66 | `16508361` — Bedford Town vs South Shields |
| 5 | DE | `21602` | Bayernliga North | 59 | `16481973` — SpVgg Bayern Hof vs DJK Ammerthal |
| 6 | RO | `134290` | Liga 4 Călărași | 58 | `16851984` — ACS Spicul Vâlcelele vs AFC Victoria Lehliu-Gară |
| 7 | RO | `96597` | Liga 4 Giurgiu - Seria Nord | 58 | `17056190` — ACS Petrolul Roata vs CS Progresul Palanca |
| 8 | EN | `144930` | Velocity Wessex League Division One | 56 | `16645083` — AFC Aldermaston vs Hamworthy United FC |
| 9 | EN | `123655` | Northern Premier League, Division One East | 51.5 | `16546052` — Stocksbridge Park Steels vs Consett AFC |
| 10 | EN | `136629` | U18 Premier League, Group South | 51.5 | `16859939` — Brighton U18 vs Fulham U18 |
| 11 | PL | `191576` | Klasa A - Zachodniopomorska Group 3 | 45 | `16619667` — KS Mieszko Mieszkowice vs UKS Klon Krzymów |
| 12 | FR | `207979` | R3 Occitanie - Poule E | 44.5 | `17518925` — FC Mas 31 vs Foot Vallon |
| 13 | FR | `207984` | R3 Occitanie - Poule F | 44.5 | `17519704` — Quand Même Orleix vs US Seysses Frouzins 2 |
| 14 | IT | `205301` | Stagione regolare | 40 | `17347819` — Chiaverano vs Busano F.C. |
| 15 | IT | `209914` | Girone H | 40 | `17600318` — Real Torre Maura vs Sporting Aniene |
| 16 | RO | `207495` | Campionatul Național U15 - Seria 1 | 38.5 | `17580883` — ACSM Cetatea 1932 Suceava U15 vs CS USV-CSM Iași U15 |
| 17 | RO | `207499` | Campionatul Național U15 - Seria 2 | 38.5 | `17580900` — LPS Vaslui U15 vs CSM Vaslui U15 |
| 18 | FR | `205750` | R2 Nouvelle-Aquitaine - Poule C | 37 | `17382206` — Libourne Foot 2024 vs Etoile Maritime FC |
| 19 | GR | `124826` | B EPS Athens - Group 1 | 35.5 | `17579429` — PAO Atromitos-Astir Chalandriou vs AO Attalos Neas Filadelfias |
| 20 | PT | `167502` | U22 A.F. Setúbal 1ª Divisão | 35.5 | `17504499` — GD Alcochetense U22 vs CO Montijo U22 |
| 21 | PT | `201936` | 1ª Fase | 35.5 | `17504356` — AFC Santa Marta Penaguião U18 vs ADC Escola Diogo Cão U18 |
| 22 | DE | `208398` | Landesliga 1 Württemberg | 35.5 | `17543529` — VfR Heilbronn vs TSV Ilshofen |
| 23 | DE | `210093` | U13 Groß-Gerau Kreisklasse, Group 5 | 35.5 | `17591716` — SKG Walldorf U13 vs SV Rot-Weiss Walldorf IV U13 |
| 24 | GR | `96002` | A EPS Karditsas | 35.5 | `17318209` — AE Mouzakiou vs Neo Ikonio |
| 25 | GR | `111265` | A EPS Athens - Group 2 | 33.5 | `17579371` — AO Lykovrysis vs Olympiakos Neon Liosion |

## Implementation gap found

The current `src/openfooty/identity_resolution.py` creates `competition_season` queue entries from `tournament_id` because the frozen qualification sample does not contain `season_id` or a season label. The only supported enrichment path is `_validated_probe_season_metadata()`, which deliberately accepts the same-provider SportsAPI Pro detail-probe metadata and marks it `source_metadata_observed_unmapped`; it does not accept external official season evidence or establish a canonical cross-source season ID.

Therefore, official schedule pages that display a season name can help qualify a competition and season label, but they cannot be inserted into the current builder as a season mapping without a separately validated evidence schema and tests. Do not repurpose the competition field or infer season IDs from dates, names, or country. A follow-on implementation should:

1. Add a separate, explicit external `competition_season_evidence` input, distinct from fixture-field evidence and provider probe metadata.
2. Require exact provider tournament ID, country scope, canonical competition reference, season label/year, source URL, retrieval timestamp, and evidence that the official source covers that exact competition-season.
3. Preserve source family and independence as `unknown` unless separately established; official season evidence does not prove feed independence.
4. Reject ambiguous season boundaries, mixed competitions, missing year/season labels, and event evidence that only matches a team name.
5. Derive a canonical season ID only from a validated canonical competition ID plus explicit season identity; retain provider-native season IDs separately when they become available.
6. Add adversarial tests for wrong country, same-name competitions, split phases/groups, overlapping calendar years, and conflicting season labels.

## First external season-evidence leads (not yet ingested)

A bounded first-party research pass found official season evidence for three of the highest-weight candidates:

1. **Isthmian League, South East Division** — the Isthmian League's own 16 July 2026 notice states that the 2026/27 season covers all four divisions, explicitly including South East, and links to the official 2026/27 fixtures. The notice supports the season label and division scope. It does not, by itself, prove every provider event or establish an upstream relationship. Sources: [official 2026/27 fixture release](https://www.isthmian.co.uk/articles/202627-isthmian-league-fixtures-released) and [official fixture index](https://www.isthmian.co.uk/fixtures?endDate=2026-08-31&startDate=2026-08-01).
2. **U17 Gelişim Ligi, Group 2** — the Turkish Football Federation's 15 September 2026 notice states the Gelişim Ligleri 2026/27 season includes U17 and that group structures were set. It supports the 2026/27 competition-season label for the U17 development league, but the inspected notice does not independently establish the specific Group 2 membership or the provider's event pairing. Source: [TFF 2026–2027 Gelişim Ligleri notice](https://www.tff.org/default.aspx?4957pg=51&ftxtID=51343&pageID=831).
3. **Bayernliga North** — the Bavarian Football Association's official 2026/27 league-allocation notice identifies Bayernliga Nord, its 18-team 2026/27 composition and both SpVgg Bayern Hof and DJK Ammerthal. The BFV club schedule separately displays the 21 November 2026 fixture between those teams under Bayernliga Nord. This is strong official competition-season evidence, although the match page also marks the fixture as cancelled/abgesetzt; do not treat it as confirmation of the provider's status. Sources: [BFV 2026/27 league allocation](https://www.bfv.de/news/bayernliga/2026/einteilung-bayernliga-nord-und-sud-2026-27), [SpVgg Bayern Hof official BFV schedule](https://www.bfv.de/mannschaften/016PA8MJSG000000VV0AG811VTE5EA5R), and [DJK Ammerthal official BFV schedule](https://www.bfv.de/mannschaften/016PAERNVS000000VV0AG80NVV8OQVTB).

**Handling:** these are external season-evidence candidates only. The current builder has no validated external competition-season input, so none was inserted into the queue or promoted. They do not supply SportsAPI Pro's missing native `season_id`, and they do not establish source independence. The next code change must represent the source, exact competition, explicit season label, group/phase scope, and any same-event anchor separately from provider probe metadata.


## Other queue priorities

- **Held conflicts (12):** investigate before broad low-priority unverified entities; never clear a conflict merely because a later schedule differs. Preserve different-event evidence as different-event.
- **Held uncertain (45):** prioritize authoritative country and competition sources, but do not promote uncertain alias claims without same-event/rescheduled-event context.
- **Unverified (4,571):** batch by competition and country; prioritize by summed design weight, source availability, and whether an authoritative first-party publisher can be located.
- **Publisher independence (0/50):** remains a separate gate. Canonical competition/season identity does not establish source independence.

## Authorization boundary

This triage is offline and derived from the private audit artifact. It makes no provider requests, changes no canonical records, and authorizes no ingestion, prediction use, or model training.
