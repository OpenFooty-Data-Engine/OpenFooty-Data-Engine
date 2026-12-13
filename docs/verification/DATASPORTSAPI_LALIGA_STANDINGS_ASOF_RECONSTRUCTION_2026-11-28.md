# LALIGA Hypermotion standings — historical as-of reconstruction from official match results

**Decision: the three previously reported LaLiga Hypermotion row discrepancies are resolved for the 27 November 2026 DataSportsAPI snapshot. Layer 6 remains partial for broader coverage and metadata gates.**

## Question

The retained DataSportsAPI Segunda División standings response was retrieved at 2026-11-27T07:01:40.547612Z. Earlier comparisons used official table snapshots with different matchday scopes and appeared to show:
- Albacete: provider 15 played, 4-1-10, 13 points; an older official table showed 14 played, 4-2-9, 14 points.
- AD Ceuta: provider 15 played, 1-2-12, 5 points; an older official table showed 14 played, 5 points.
- Real Sociedad B and Albacete were both on 13 points in the provider table; the provider ranked Real Sociedad B above Albacete.

The official LALIGA club-results pages expose dated league results. Filtering those records to matches completed before the provider retrieval timestamp reconstructs the 15-match state without relying on an undated live-table snapshot.

## Provider snapshot provenance

- Provider: DataSportsAPI, Segunda División 2026/27
- Workflow run: 45955383797
- Artifact: 15179070900
- Archive SHA-256: b549c4b19057f14c448191afc6ebe2601925cc24ad463862e037b1efc335e80b
- Raw file: raw/standings_Segunda División_172816.raw
- Raw response retrieved: 2026-11-27T07:01:40.547612Z
- Raw response SHA-256: f7be0d8a23caf7db4b0babb61b417476a3333f03193d784f066f3726b0680d47

Provider rows:
- Real Sociedad B: 15 played, 3 wins, 4 draws, 8 losses, 13 points; position 19.
- Albacete: 15 played, 4 wins, 1 draw, 10 losses, 13 points; position 20.
- AD Ceuta: 15 played, 1 win, 2 draws, 12 losses, 5 points; position 22.

## Official results reconstruction

Official LALIGA results pages were retrieved at 2026-11-28T17:57:09Z:
- Albacete: https://www.laliga.com/en-US/clubs/albacete-bp/results
- AD Ceuta: https://www.laliga.com/en-US/clubs/ad-ceuta-fc/results

### Albacete — 15 league matches before the provider snapshot

The official page lists 15 league matches from 16 August through 22 November before the provider snapshot. The 12 November Copa del Rey match is excluded. The 28 November 4–0 win over CD Tenerife is also excluded because it occurred after the provider snapshot.

League results:
- 16 Aug: Las Palmas 2–1 Albacete — loss
- 22 Aug: Albacete 1–2 Real Sociedad B — loss
- 29 Aug: Albacete 0–1 Real Oviedo — loss
- 6 Sep: Castellón 2–0 Albacete — loss
- 12 Sep: Granada 1–1 Albacete — draw
- 18 Sep: Albacete 1–2 Córdoba — loss
- 25 Sep: Girona 2–0 Albacete — loss
- 3 Oct: Albacete 1–3 Eibar — loss
- 12 Oct: Valladolid 5–0 Albacete — loss
- 17 Oct: Sporting 2–1 Albacete — loss
- 25 Oct: Albacete 2–0 Eldense — win
- 31 Oct: Albacete 2–1 Sabadell — win
- 7 Nov: Leganés 1–3 Albacete — win
- 16 Nov: Albacete 1–0 Celta Fortuna — win
- 22 Nov: Burgos 1–0 Albacete — loss

Reconstructed total: **15 played, 4 wins, 1 draw, 10 losses, 13 points** (3 × 4 + 1). This exactly matches the retained provider row. The older official 14-played / 4-2-9 / 14-point snapshot predates the 22 November Burgos–Albacete loss.

### AD Ceuta — 15 league matches before the provider snapshot

The official page lists 15 league matches from 15 August through 23 November. The 29 October Copa del Rey match is excluded. Its next league match was scheduled for 29 November, after the provider snapshot.

League results:
- 15 Aug: Andorra 5–1 AD Ceuta — loss
- 22 Aug: AD Ceuta 0–2 Las Palmas — loss
- 30 Aug: Mallorca 3–0 AD Ceuta — loss
- 5 Sep: AD Ceuta 0–2 Celta Fortuna — loss
- 11 Sep: Burgos 3–1 AD Ceuta — loss
- 20 Sep: AD Ceuta 1–1 Valladolid — draw
- 26 Sep: AD Ceuta 3–1 Real Sociedad B — win
- 4 Oct: Castellón 1–1 AD Ceuta — draw
- 10 Oct: AD Ceuta 1–2 Sabadell — loss
- 18 Oct: AD Ceuta 1–2 Real Oviedo — loss
- 25 Oct: Cádiz 3–1 AD Ceuta — loss
- 1 Nov: AD Ceuta 0–2 Sporting — loss
- 7 Nov: Córdoba 3–0 AD Ceuta — loss
- 15 Nov: Tenerife 2–0 AD Ceuta — loss
- 23 Nov: AD Ceuta 2–3 Almería — loss

Reconstructed total: **15 played, 1 win, 2 draws, 12 losses, 5 points** (3 × 1 + 2). This exactly matches the retained provider row. The older official 14-played / 5-point comparison predates the 23 November loss.

## Tie-break cross-check: Real Sociedad B above Albacete

The official LALIGA head-to-head page confirms Albacete 1–2 Real Sociedad B on 22 August 2026:
https://www.laliga.com/en-US/match/temporada-2026-2027-laliga-hypermotion-albacete-bp-r-sociedad-b-2

Both clubs had 13 points in the reconstructed 15-match state. RFEF Circular 84 (2026/27), Article 17, applies head-to-head goal difference first when two clubs are level on points. The provider ranks Real Sociedad B above Albacete, consistent with the official head-to-head result. This confirms consistency of this pair's ordering; it is not a full independent reconstruction of the entire table.

## Decision and remaining Layer 6 work

- Albacete: previous discrepancy resolved as an older official snapshot taken before the 22 November league loss.
- AD Ceuta: previous played-count discrepancy resolved as an older official snapshot taken before the 23 November league loss.
- Real Sociedad B / Albacete ordering: consistent with the current-season head-to-head rule and official 22 August result.
- The provider's three rows match the reconstructed official 15-match state exactly.

Layer 6 remains **PARTIAL** because broader competition coverage, provider per-record lineage, tie-break metadata, deductions and postponed-match semantics still need their own evidence. Do not infer full provider qualification from these three rows.

No provider request was made; the retained artifact was downloaded and inspected offline. No provider data, canonical standings, correction overlays, model features or weights were changed. No training or prediction was activated.
