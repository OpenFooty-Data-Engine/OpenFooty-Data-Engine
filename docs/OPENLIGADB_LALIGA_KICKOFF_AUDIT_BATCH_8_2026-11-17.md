# OpenLigaDB La Liga 2026/27 kickoff audit — batch 8

Audit date: 2026-11-17  
Scope: six clean ordered-pairing observations corresponding to official LALIGA matchday 8  
Provider artifact: GitHub Actions run 44079406971, artifact 14327160033  
Source CSV SHA-256: `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`

## Result

- Six clean provider observations were compared with the official Spanish LALIGA matchday 8 results page.
- All 6/6 kickoff instants exactly match the retained OpenLigaDB UTC timestamps after applying mainland Spain's UTC+02:00 summer-time offset.
- The six provider match IDs are 85410, 85413, 85407, 85414, 85411 and 85409.
- Three provider observations in the matchday 8 date window have out-of-roster pairings and are excluded: Deportivo Alavés–AZ Alkmaar, Excelsior Rotterdam–Getafe CF, and Real Betis–SC Cambuur.
- Four official matchday 8 pairings are absent from the clean provider subset: Rayo Vallecano–Athletic Club, Deportivo Alavés–Atlético de Madrid, FC Barcelona–Getafe CF, and Real Betis–CA Osasuna. None is treated as verified by this batch.
- LALIGA's Spanish matchday page lists Rayo Vallecano–Athletic Club in the original 10 October slot; the current English LALIGA matchday page shows that fixture rescheduled to 9 December. The OpenLigaDB observation on 9 December is Rayo Vallecano–AFC Ajax, not the official pairing, and remains excluded as contaminated.
- No provider record, canonical fixture, score, standings, training input, or prediction input was changed or promoted.
- All 380 OpenLigaDB observations remain quarantined and `result_verification_status=unverified`.

## Method

The official Spanish LALIGA matchday 8 page supplies the six pairings, local dates and displayed kickoff times. The audited fixtures took place in mainland Spain on 9–12 October 2026. ENAIRE AIP Spain GEN 2.1 documents the summer period's UTC+02:00 offset; these dates fall within that period.

`official kickoff UTC = official Spanish local kickoff − 02:00`

| Provider match ID | Official fixture | Local kickoff | Derived UTC | Provider UTC | Difference |
|---:|---|---|---|---|---:|
| 85410 | Málaga CF–RCD Espanyol | 9 Oct, 21:00 | 19:00Z | 19:00Z | 0s |
| 85413 | Real Madrid–Villarreal CF | 10 Oct, 21:00 | 19:00Z | 19:00Z | 0s |
| 85407 | Elche CF–Celta | 11 Oct, 14:00 | 12:00Z | 12:00Z | 0s |
| 85414 | Real Sociedad–RC Deportivo | 11 Oct, 16:15 | 14:15Z | 14:15Z | 0s |
| 85411 | R. Racing Club–Valencia CF | 11 Oct, 21:00 | 19:00Z | 19:00Z | 0s |
| 85409 | Levante UD–Sevilla FC | 12 Oct, 21:00 | 19:00Z | 19:00Z | 0s |

The evidence CSV records provider match IDs, per-record hashes, artifact ID, source CSV hash, official source URL, timezone evidence and conversion results.

## Sources

1. Official LALIGA Spanish matchday 8 results: https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-8
2. Current English LALIGA matchday 8 page, including the rescheduled Rayo Vallecano–Athletic Club fixture: https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-8
3. ENAIRE AIP Spain, GEN 2.1 temporal reference system: https://aip.enaire.es/aip/contenido_AIP/GEN/LE_GEN_2_1_en.pdf

## Limitations

- This batch checks six clean provider observations, not all ten official matchday 8 fixtures.
- Three provider observations with out-of-roster participants are excluded; this audit does not establish their upstream cause.
- Four official pairings are absent from the clean provider subset and remain unverified here.
- The official retrieval interface did not expose an exact retrieval clock-time; the audit records retrieval date only.
- The Spanish and English LALIGA pages differ in how they present the postponed Rayo–Athletic fixture; the rescheduling exception is documented rather than inferred from provider data.
- This is partial kickoff evidence and does not satisfy broader source qualification gates.
