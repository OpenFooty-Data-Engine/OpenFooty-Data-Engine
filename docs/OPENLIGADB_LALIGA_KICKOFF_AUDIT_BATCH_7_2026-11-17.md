# OpenLigaDB La Liga 2026/27 kickoff audit — batch 7

Audit date: 2026-11-17  
Scope: six clean ordered-pairing observations corresponding to official LALIGA matchday 7  
Provider artifact: GitHub Actions run 44079406971, artifact 14327160033  
Source CSV SHA-256: `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`

## Result

- Six clean provider observations were compared with the official Spanish LALIGA matchday 7 results page.
- All 6/6 kickoff instants exactly match the retained OpenLigaDB UTC timestamps after applying mainland Spain's UTC+02:00 summer-time offset.
- The four provider rows not matching official matchday 7 ordered pairings remain excluded from this clean comparison; they involve out-of-roster clubs. Their presence is consistent with the already documented cross-competition contamination and is not treated as evidence of official fixture membership.
- Four official matchday 7 fixtures are absent from the clean provider subset: CA Osasuna–Rayo Vallecano, Athletic Club–Deportivo Alavés, Sevilla FC–FC Barcelona, and Atlético de Madrid–Real Madrid. None is treated as verified by this batch.
- No provider record, canonical fixture, score, standings, training input, or prediction input was changed or promoted.
- All 380 OpenLigaDB observations remain quarantined and `result_verification_status=unverified`.

## Method

The official Spanish LALIGA matchday 7 results page supplies each pairing, local date and displayed kickoff time. The six audited fixtures took place in mainland Spain on 18–20 September 2026. ENAIRE AIP Spain GEN 2.1 states that during the summer period local time is UTC+02:00; the dates fall within that published period.

`official kickoff UTC = official Spanish local kickoff − 02:00`

All six derived UTC instants equal the retained provider timestamps. The evidence CSV records provider match IDs, per-record hashes, artifact ID, source CSV hash, official source URL, timezone evidence and conversion results.

## Sources

1. Official LALIGA Spanish matchday 7 results: https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-7
2. ENAIRE AIP Spain, GEN 2.1 temporal reference system: https://aip.enaire.es/aip/contenido_AIP/GEN/LE_GEN_2_1_en.pdf

## Limitations

- This batch checks six clean provider observations, not all ten official matchday 7 fixtures.
- Four provider observations with out-of-roster participants are excluded; this audit does not establish their upstream cause.
- Four official fixtures are absent from the clean provider subset and remain unverified here.
- The official retrieval interface did not expose an exact retrieval clock-time; the audit records retrieval date only.
- This is partial kickoff evidence and does not satisfy broader source qualification gates.
