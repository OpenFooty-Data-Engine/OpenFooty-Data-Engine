# OpenLigaDB La Liga 2026/27 kickoff audit — batch 5

Audit date: 2026-11-17  
Scope: six clean ordered-pairing observations corresponding to official LALIGA matchday 5  
Provider artifact: GitHub Actions run 44079406971, artifact 14327160033  
Source CSV SHA-256: `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`

## Result

- Six clean provider observations were compared with the official Spanish LALIGA matchday 5 results page.
- All 6/6 official kickoff instants exactly match the retained OpenLigaDB UTC timestamps after applying mainland Spain's UTC+02:00 summer-time offset.
- Four other official matchday 5 fixtures are absent from this provider's clean subset: Osasuna–Espanyol, Athletic Club–Elche, Levante–Barcelona, and Real Sociedad–Atlético. These are not represented as successful comparisons.
- Four contaminated provider pairings in this matchday are excluded from the clean comparison: Cambuur–Espanyol, Ajax–Elche, Levante–Excelsior Rotterdam, and Real Sociedad–AZ Alkmaar.
- No provider record, canonical fixture, score, standings, training input, or prediction input was changed or promoted.
- All 380 OpenLigaDB observations remain quarantined and `result_verification_status=unverified`.

## Row-level results

| Provider match ID | Official pairing | Official local kickoff | Provider UTC | Result |
|---:|---|---|---|---|
| 85383 | Sevilla FC–Valencia CF | 11 Sep, 21:00 | 19:00Z | Exact |
| 85380 | R. Racing Club–Deportivo Alavés | 12 Sep, 14:00 | 12:00Z | Exact |
| 85381 | Real Madrid–Rayo Vallecano | 12 Sep, 21:00 | 19:00Z | Exact |
| 85376 | Celta–Málaga CF | 13 Sep, 14:00 | 12:00Z | Exact |
| 85377 | Getafe CF–RC Deportivo | 13 Sep, 18:30 | 16:30Z | Exact |
| 85384 | Villarreal CF–Real Betis | 14 Sep, 21:00 | 19:00Z | Exact |

## Method

The official Spanish LALIGA matchday 5 results page provides each specific pairing, local date and displayed kickoff time. All six audited fixtures took place in mainland Spain from 11–14 September 2026. ENAIRE AIP Spain GEN 2.1 provides the applicable summer-time UTC+02:00 offset.

`official kickoff UTC = official Spanish local kickoff − 02:00`

The six derived UTC instants equal the retained OpenLigaDB timestamps. The evidence CSV records provider match IDs, per-record hashes, artifact ID, source CSV hash, official source URL, timezone evidence and conversion results.

## Sources

1. Official LALIGA Spanish matchday 5 results: https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-5
2. ENAIRE AIP Spain, GEN 2.1 temporal reference system: https://aip.enaire.es/aip/contenido_AIP/GEN/LE_GEN_2_1_en.pdf

## Limitations

- This batch checks six clean provider observations, not all ten official matchday 5 fixtures.
- The four official fixtures absent from the clean provider subset are not assigned a kickoff verification outcome by this batch.
- Four contaminated provider observations remain excluded; this audit does not explain their upstream cause.
- The official retrieval interface did not expose an exact retrieval clock-time; the audit records retrieval date only.
- This is partial kickoff evidence and does not satisfy the broader source qualification gates.
