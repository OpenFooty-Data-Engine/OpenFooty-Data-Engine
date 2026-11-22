# OpenLigaDB La Liga 2026/27 kickoff audit — batch 6

Audit date: 2026-11-17  
Scope: seven clean ordered-pairing observations corresponding to official LALIGA matchday 6  
Provider artifact: GitHub Actions run 44079406971, artifact 14327160033  
Source CSV SHA-256: `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`

## Result

- Seven clean provider observations were compared with the official Spanish LALIGA matchday 6 results page.
- All 7/7 kickoff instants exactly match the retained OpenLigaDB UTC timestamps after applying mainland Spain's UTC+02:00 summer-time offset.
- Three contaminated provider pairings are excluded: AZ Alkmaar–SC Cambuur, Excelsior Rotterdam–Racing Santander, and Levante UD–AFC Ajax.
- The official Levante UD–Athletic Club fixture is absent from the provider's clean matchday 6 subset; it is not represented as a successful comparison.
- No provider record, canonical fixture, score, standings, training input, or prediction input was changed or promoted.
- All 380 OpenLigaDB observations remain quarantined and `result_verification_status=unverified`.

## Method

The official Spanish LALIGA matchday 6 results page supplies each pairing, local date and displayed kickoff time. The audited fixtures took place in mainland Spain on 3 and 15–17 September 2026. ENAIRE AIP Spain GEN 2.1 provides the applicable summer-time UTC+02:00 offset.

`official kickoff UTC = official Spanish local kickoff − 02:00`

All seven derived UTC instants equal the retained provider timestamps. The evidence CSV records provider match IDs, per-record hashes, artifact ID, source CSV hash, official source URL, timezone evidence and conversion results.

## Sources

1. Official LALIGA Spanish matchday 6 results: https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-6
2. ENAIRE AIP Spain, GEN 2.1 temporal reference system: https://aip.enaire.es/aip/contenido_AIP/GEN/LE_GEN_2_1_en.pdf

## Limitations

- This batch checks seven clean provider observations, not all ten official matchday 6 fixtures.
- Three contaminated provider observations remain excluded; this audit does not establish their upstream cause.
- The official Levante–Athletic fixture is missing from the clean provider subset and remains unverified here.
- The official retrieval interface did not expose an exact retrieval clock-time; the audit records retrieval date only.
- This is partial kickoff evidence and does not satisfy broader source qualification gates.
