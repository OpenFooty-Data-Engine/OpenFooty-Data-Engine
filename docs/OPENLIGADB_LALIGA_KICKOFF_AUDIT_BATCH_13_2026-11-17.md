# OpenLigaDB La Liga 2026/27 scheduled kickoff audit — batch 13

Audit date: 2026-11-17  
Scope: six clean ordered-pairing observations corresponding to the official LALIGA matchday 13 schedule  
Provider artifact: Actions run 44079406971, artifact ID 14327160033  
Provider observations CSV SHA-256: `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`  
Retrieval timestamp: 2026-11-17T21:01:42Z

## Result

- Six clean provider observations were compared with the official Spanish LALIGA matchday 13 schedule.
- All 6/6 announced kickoff times exactly match the retained OpenLigaDB UTC timestamps after applying the independently documented mainland-Spain winter offset of UTC+01:00.
- Provider match IDs: 85455, 85462, 85464, 85463, 85461 and 85459.
- Four provider observations in the matchday 13 date window involve out-of-roster clubs and are excluded: AFC Ajax–RCD Espanyol, Excelsior Rotterdam–Villarreal CF, SC Cambuur–Málaga CF, and Getafe CF–AZ Alkmaar.
- Four official matchday 13 pairings are absent from the clean provider subset: Athletic Club–RCD Espanyol, FC Barcelona–Villarreal CF, CA Osasuna–Málaga CF, and Getafe CF–Atlético de Madrid.
- No provider record, canonical fixture, score, standings, training input, or prediction input was changed or promoted.
- All 380 OpenLigaDB observations remain quarantined and `result_verification_status=unverified`.

## Important status distinction

The matchday 13 fixtures are scheduled for 20–23 November 2026 and had not yet been played at the audit retrieval time. This batch verifies agreement between the provider's stored UTC kickoff values and LALIGA's currently published schedule. It does **not** verify the actual kickoff instants, that the fixtures start on time, or that the schedule will remain unchanged. LALIGA explicitly advises checking its channels for schedule modifications. Recheck after the fixtures have been played and retain this report as scheduled-time evidence only.

## Method

The official Spanish LALIGA matchday 13 schedule supplies the ten official pairings, local dates and displayed kickoff times. All six clean fixtures are in mainland Spain and occur during the winter-time period. ENAIRE AIP GEN 2.1 specifies mainland-Spain local time as UTC+01:00 from the last Sunday of October until the Saturday before the last Sunday of March.

`scheduled kickoff UTC = official Spanish local kickoff − 01:00`

| Provider match ID | Official fixture | Local scheduled kickoff | Derived UTC | Provider UTC | Difference |
|---:|---|---|---|---|---:|
| 85455 | Deportivo Alavés–RC Deportivo | 21 Nov, 14:00 | 13:00Z | 13:00Z | 0s |
| 85462 | Rayo Vallecano–Valencia CF | 21 Nov, 16:15 | 15:15Z | 15:15Z | 0s |
| 85464 | Sevilla FC–Real Betis | 21 Nov, 18:30 | 17:30Z | 17:30Z | 0s |
| 85463 | Real Madrid–Celta | 21 Nov, 21:00 | 20:00Z | 20:00Z | 0s |
| 85461 | R. Racing Club–Real Sociedad | 22 Nov, 16:15 | 15:15Z | 15:15Z | 0s |
| 85459 | Levante UD–Elche CF | 23 Nov, 21:00 | 20:00Z | 20:00Z | 0s |

The evidence CSV records provider match IDs, per-record hashes, retained artifact ID, source CSV SHA-256, official source URL, timezone evidence, retrieval timestamp and conversion results.

## Sources

1. Official LALIGA Spanish matchday 13 schedule: https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-13
2. ENAIRE AIP Spain, GEN 2.1 temporal reference system: https://aip.enaire.es/aip/contenido_AIP/GEN/LE_GEN_2_1_en.html

## Limitations

- This batch checks six scheduled clean provider observations, not all ten official matchday 13 fixtures.
- Four provider observations with out-of-roster participants are excluded; this audit does not establish their upstream cause.
- Four official pairings are absent from the clean provider subset and remain unverified here.
- The official schedule may be modified; recheck after matchday 13 before classifying any of these as actual kickoff-time verification.
- This is scheduled-time evidence only and does not satisfy the actual-kickoff acceptance gate.
