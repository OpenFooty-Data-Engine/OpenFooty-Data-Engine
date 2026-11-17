# OpenLigaDB La Liga 2026/27 kickoff audit — batch 12

Audit date: 2026-11-17  
Scope: eight clean ordered-pairing observations corresponding to official LALIGA matchday 12  
Provider artifact: Actions run 44079406971, artifact ID 14327160033  
Provider observations CSV SHA-256: `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`  
Retrieval timestamp: 2026-11-17T20:58:00Z

## Result

- Eight clean provider observations were compared with the official Spanish LALIGA matchday 12 results page.
- All 8/8 kickoff instants exactly match the retained OpenLigaDB UTC timestamps.
- Provider match IDs: 85452, 85449, 85448, 85453, 85447, 85451, 85446 and 85454.
- Two provider observations in the matchday 12 date window have out-of-roster pairings and are excluded: SC Cambuur–AFC Ajax and AZ Alkmaar–Excelsior Rotterdam.
- Two official matchday 12 pairings are absent from the clean provider subset: CA Osasuna–Athletic Club and Atlético de Madrid–FC Barcelona. Neither is treated as verified by this batch.
- The official schedule lists ten matchday 12 fixtures; eight have a clean corresponding provider observation in the retained snapshot.
- No provider record, canonical fixture, score, standings, training input, or prediction input was changed or promoted.
- All 380 OpenLigaDB observations remain quarantined and `result_verification_status=unverified`.

## Method

The official Spanish LALIGA matchday 12 results page supplies the ten official pairings, local dates and displayed kickoff times. All eight clean matches took place after the 2026 mainland-Spain daylight-saving transition. ENAIRE AIP GEN 2.1 specifies mainland Spain winter local time as UTC+01:00, from the last Sunday of October until the Saturday before the last Sunday of March.

`official kickoff UTC = official Spanish local kickoff − 01:00`

| Provider match ID | Official fixture | Local kickoff | Derived UTC | Provider UTC | Difference |
|---:|---|---|---|---|---:|
| 85452 | Sevilla FC–Deportivo Alavés | 6 Nov, 21:00 | 20:00Z | 20:00Z | 0s |
| 85449 | Málaga CF–R. Racing Club | 7 Nov, 14:00 | 13:00Z | 13:00Z | 0s |
| 85448 | RCD Espanyol–RC Deportivo | 7 Nov, 16:15 | 15:15Z | 15:15Z | 0s |
| 85453 | Valencia CF–Real Madrid | 7 Nov, 21:00 | 20:00Z | 20:00Z | 0s |
| 85447 | Elche CF–Real Betis | 8 Nov, 14:00 | 13:00Z | 13:00Z | 0s |
| 85451 | Real Sociedad–Rayo Vallecano | 8 Nov, 16:15 | 15:15Z | 15:15Z | 0s |
| 85446 | Celta–Levante UD | 8 Nov, 18:30 | 17:30Z | 17:30Z | 0s |
| 85454 | Villarreal CF–Getafe CF | 8 Nov, 18:30 | 17:30Z | 17:30Z | 0s |

The evidence CSV records provider match IDs, per-record hashes, retained artifact ID, source CSV SHA-256, official source URL, timezone evidence, retrieval timestamp and conversion results.

## Sources

1. Official LALIGA Spanish matchday 12 results: https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-12
2. Official LALIGA English matchday 12 results (locale cross-check): https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-12
3. ENAIRE AIP Spain, GEN 2.1 temporal reference system: https://aip.enaire.es/aip/contenido_AIP/GEN/LE_GEN_2_1_en.html

## Limitations

- This batch checks eight clean provider observations, not all ten official matchday 12 fixtures.
- Two provider observations with out-of-roster participants are excluded; this audit does not establish their upstream cause.
- Two official pairings are absent from the clean provider subset and remain unverified here.
- Official page retrieval clock-time is recorded at batch retrieval; the page does not expose a source-native publication timestamp for each displayed result.
- This is partial kickoff evidence and does not satisfy broader source qualification gates.
