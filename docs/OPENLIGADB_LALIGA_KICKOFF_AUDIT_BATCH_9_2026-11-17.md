# OpenLigaDB La Liga 2026/27 kickoff audit — batch 9

Audit date: 2026-11-17  
Scope: six clean ordered-pairing observations corresponding to official LALIGA matchday 9  
Provider artifact: GitHub Actions run 44079406971, artifact 14327160033  
Source CSV SHA-256: `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`

## Result

- Six clean provider observations were compared with the official Spanish LALIGA matchday 9 results page.
- All 6/6 kickoff instants exactly match the retained OpenLigaDB UTC timestamps after applying mainland Spain's UTC+02:00 summer-time offset.
- Provider match IDs: 85417, 85424, 85416, 85420, 85422 and 85419.
- Four provider observations in the matchday 9 date window have out-of-roster pairings and are excluded: RCD Espanyol de Barcelona–AZ Alkmaar, Real Betis–Excelsior Rotterdam, Valencia CF–AFC Ajax, and SC Cambuur–R. Racing Club.
- Four official matchday 9 pairings are absent from the clean provider subset: RCD Espanyol de Barcelona–Atlético de Madrid, Real Betis–FC Barcelona, Valencia CF–Athletic Club, and CA Osasuna–R. Racing Club. None is treated as verified by this batch.
- No provider record, canonical fixture, score, standings, training input, or prediction input was changed or promoted.
- All 380 OpenLigaDB observations remain quarantined and `result_verification_status=unverified`.

## Method

The official Spanish LALIGA matchday 9 results page supplies the ten official pairings, local dates and displayed kickoff times. The six audited fixtures took place in mainland Spain on 16–19 October 2026. ENAIRE AIP Spain GEN 2.1 defines the summer period as running from the last Sunday of March until the Saturday before the last Sunday of October, with local time UTC+02:00. These dates fall within that published summer period.

`official kickoff UTC = official Spanish local kickoff − 02:00`

| Provider match ID | Official fixture | Local kickoff | Derived UTC | Provider UTC | Difference |
|---:|---|---|---|---|---:|
| 85417 | RC Deportivo–Levante UD | 16 Oct, 21:00 | 19:00Z | 19:00Z | 0s |
| 85424 | Villarreal CF–Elche CF | 17 Oct, 16:15 | 14:15Z | 14:15Z | 0s |
| 85416 | Celta–Deportivo Alavés | 18 Oct, 16:15 | 14:15Z | 14:15Z | 0s |
| 85420 | Málaga CF–Real Sociedad | 18 Oct, 18:30 | 16:30Z | 16:30Z | 0s |
| 85422 | Real Madrid–Sevilla FC | 18 Oct, 21:00 | 19:00Z | 19:00Z | 0s |
| 85419 | Getafe CF–Rayo Vallecano | 19 Oct, 21:00 | 19:00Z | 19:00Z | 0s |

The evidence CSV records provider match IDs, per-record hashes, artifact ID, source CSV hash, official source URL, timezone evidence and conversion results.

## Sources

1. Official LALIGA Spanish matchday 9 results: https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-9
2. Official LALIGA English matchday 9 results (locale cross-check): https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-9
3. ENAIRE AIP Spain, GEN 2.1 temporal reference system: https://aip.enaire.es/aip/contenido_AIP/GEN/LE_GEN_2_1_en.pdf

## Limitations

- This batch checks six clean provider observations, not all ten official matchday 9 fixtures.
- Four provider observations with out-of-roster participants are excluded; this audit does not establish their upstream cause.
- Four official pairings are absent from the clean provider subset and remain unverified here.
- The official retrieval interface did not expose an exact retrieval clock-time; the audit records retrieval date only.
- This is partial kickoff evidence and does not satisfy broader source qualification gates.
