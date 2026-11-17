# OpenLigaDB La Liga 2026/27 kickoff audit — batch 11

Audit date: 2026-11-17  
Scope: six clean ordered-pairing observations corresponding to official LALIGA matchday 11  
Provider artifact: Actions run 44079406971, artifact ID 14327160033  
Provider observations CSV SHA-256: `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`  
Retrieval timestamp: 2026-11-17T20:53:11Z

## Result

- Six clean provider observations were compared with the official Spanish LALIGA matchday 11 results page.
- All 6/6 kickoff instants exactly match the retained OpenLigaDB UTC timestamps.
- Provider match IDs: 85444, 85443, 85436, 85440, 85442 and 85438.
- Four provider observations in the matchday 11 date window have out-of-roster pairings and are excluded: Levante UD–AZ Alkmaar, Excelsior Rotterdam–Deportivo Alavés, AFC Ajax–Real Sociedad, and RC Deportivo–SC Cambuur.
- Four official matchday 11 pairings are absent from the clean provider subset: Levante UD–Atlético de Madrid, FC Barcelona–Deportivo Alavés, Athletic Club–Real Sociedad, and RC Deportivo–CA Osasuna. None is treated as verified by this batch.
- No provider record, canonical fixture, score, standings, training input, or prediction input was changed or promoted.
- All 380 OpenLigaDB observations remain quarantined and `result_verification_status=unverified`.

## Method

The official Spanish LALIGA matchday 11 results page supplies the ten official pairings, local dates and displayed kickoff times. All six clean matches took place after the 2026 mainland-Spain daylight-saving transition. ENAIRE AIP GEN 2.1 specifies mainland Spain winter local time as UTC+01:00, from the last Sunday of October until the Saturday before the last Sunday of March.

`official kickoff UTC = official Spanish local kickoff − 01:00`

| Provider match ID | Official fixture | Local kickoff | Derived UTC | Provider UTC | Difference |
|---:|---|---|---|---|---:|
| 85444 | Villarreal CF–RCD Espanyol de Barcelona | 30 Oct, 21:00 | 20:00Z | 20:00Z | 0s |
| 85443 | Rayo Vallecano–Celta | 31 Oct, 16:15 | 15:15Z | 15:15Z | 0s |
| 85436 | Real Betis–Málaga CF | 31 Oct, 18:30 | 17:30Z | 17:30Z | 0s |
| 85440 | Getafe CF–Sevilla FC | 1 Nov, 14:00 | 13:00Z | 13:00Z | 0s |
| 85442 | R. Racing Club–Real Madrid | 1 Nov, 16:15 | 15:15Z | 15:15Z | 0s |
| 85438 | Elche CF–Valencia CF | 1 Nov, 18:30 | 17:30Z | 17:30Z | 0s |

The evidence CSV records provider match IDs, per-record hashes, retained artifact ID, source CSV SHA-256, official source URL, timezone evidence, retrieval timestamp and conversion results.

## Sources

1. Official LALIGA Spanish matchday 11 results: https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-11
2. Official LALIGA English matchday 11 results (locale cross-check): https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-11
3. ENAIRE AIP Spain, GEN 2.1 temporal reference system: https://aip.enaire.es/aip/contenido_AIP/GEN/LE_GEN_2_1_en.html

## Limitations

- This batch checks six clean provider observations, not all ten official matchday 11 fixtures.
- Four provider observations with out-of-roster participants are excluded; this audit does not establish their upstream cause.
- Four official pairings are absent from the clean provider subset and remain unverified here.
- Official page retrieval clock-time is recorded at batch retrieval; the page does not expose a source-native publication timestamp for each displayed result.
- This is partial kickoff evidence and does not satisfy broader source qualification gates.
