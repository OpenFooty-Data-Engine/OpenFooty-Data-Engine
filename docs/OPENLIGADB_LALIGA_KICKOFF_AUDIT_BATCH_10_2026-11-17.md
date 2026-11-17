# OpenLigaDB La Liga 2026/27 kickoff audit — batch 10

Audit date: 2026-11-17  
Scope: six clean ordered-pairing observations corresponding to official LALIGA matchday 10  
Provider artifact: Actions run 44079406971, artifact ID 14327160033  
Provider observations CSV SHA-256: `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`  
Retrieval timestamp: 2026-11-17T20:52:23Z

## Result

- Six clean provider observations were compared with the official Spanish LALIGA matchday 10 results page.
- All 6/6 kickoff instants exactly match the retained OpenLigaDB UTC timestamps.
- Provider match IDs: 85425, 85431, 85430, 85434, 85428 and 85432.
- Four provider observations in the matchday 10 date window have out-of-roster pairings and are excluded: AZ Alkmaar–RC Deportivo, AFC Ajax–Getafe CF, Excelsior Rotterdam–Real Madrid, and Sevilla FC–SC Cambuur.
- Four official matchday 10 pairings are absent from the clean provider subset: Atlético de Madrid–RC Deportivo, Athletic Club–Getafe CF, FC Barcelona–Real Madrid, and Sevilla FC–CA Osasuna. None is treated as verified by this batch.
- No provider record, canonical fixture, score, standings, training input, or prediction input was changed or promoted.
- All 380 OpenLigaDB observations remain quarantined and `result_verification_status=unverified`.

## Method

The official Spanish LALIGA matchday 10 results page supplies the ten official pairings, local dates and displayed kickoff times. Mainland Spain's official ENAIRE AIP GEN 2.1 temporal reference system specifies UTC+02:00 from the last Sunday of March until the Saturday before the last Sunday of October, and UTC+01:00 from the last Sunday of October until the Saturday before the last Sunday of March.

This batch crosses the 2026 daylight-saving transition. Accordingly:
- 23 and 24 October 2026 use UTC+02:00.
- 25 October 2026 is the last Sunday of October and uses UTC+01:00 for the listed afternoon/evening kickoffs.

Conversion:
- 23–24 October: `official kickoff UTC = official Spanish local kickoff − 02:00`
- 25 October: `official kickoff UTC = official Spanish local kickoff − 01:00`

| Provider match ID | Official fixture | Local kickoff | Offset | Derived UTC | Provider UTC | Difference |
|---:|---|---|---:|---|---|---:|
| 85425 | Deportivo Alavés–Málaga CF | 23 Oct, 21:00 | +02:00 | 19:00Z | 19:00Z | 0s |
| 85431 | Rayo Vallecano–Elche CF | 24 Oct, 14:00 | +02:00 | 12:00Z | 12:00Z | 0s |
| 85430 | R. Racing Club–RCD Espanyol de Barcelona | 24 Oct, 16:15 | +02:00 | 14:15Z | 14:15Z | 0s |
| 85434 | Valencia CF–Villarreal CF | 24 Oct, 18:30 | +02:00 | 16:30Z | 16:30Z | 0s |
| 85428 | Celta–Real Betis | 25 Oct, 16:15 | +01:00 | 15:15Z | 15:15Z | 0s |
| 85432 | Real Sociedad–Levante UD | 25 Oct, 18:30 | +01:00 | 17:30Z | 17:30Z | 0s |

The evidence CSV records provider match IDs, per-record hashes, retained artifact ID, source CSV SHA-256, official source URL, timezone evidence, retrieval timestamp and conversion results.

## Sources

1. Official LALIGA Spanish matchday 10 results: https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-10
2. Official LALIGA English matchday 10 results (locale cross-check): https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-10
3. ENAIRE AIP Spain, GEN 2.1 temporal reference system: https://aip.enaire.es/aip/contenido_AIP/GEN/LE_GEN_2_1_en.html

## Limitations

- This batch checks six clean provider observations, not all ten official matchday 10 fixtures.
- Four provider observations with out-of-roster participants are excluded; this audit does not establish their upstream cause.
- Four official pairings are absent from the clean provider subset and remain unverified here.
- Official page retrieval clock-time is recorded at batch retrieval; the page does not expose a source-native publication timestamp for each displayed result.
- This is partial kickoff evidence and does not satisfy broader source qualification gates.
