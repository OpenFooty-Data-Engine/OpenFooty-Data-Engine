# OpenLigaDB La Liga 2026/27 kickoff audit — batch 4

Audit date: 2026-11-17  
Scope: clean ordered-pairing subset of official LALIGA matchday 4  
Provider artifact: GitHub Actions run 44079406971, artifact 14327160033  
Source CSV SHA-256: `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`

## Result

- 7 clean ordered pairings checked from the 10 provider observations associated with this matchday.
- 7/7 official kickoff instants exactly match the retained OpenLigaDB UTC timestamps after conversion.
- Three provider observations with foreign/non-roster opponents are excluded from this clean comparison: AFC Ajax–AZ Alkmaar, Valencia–Excelsior Rotterdam, and Deportivo Alavés–SC Cambuur.
- No provider record, canonical fixture, score, standings, training input, or prediction input was changed or promoted.
- All 380 OpenLigaDB La Liga observations remain quarantined and `result_verification_status=unverified`.

## Method

The official LALIGA Spanish matchday 4 results page supplies each match identity, local date and displayed kickoff time. All seven audited matches took place in mainland Spain from 4–7 September 2026. ENAIRE AIP Spain GEN 2.1 specifies the applicable summer-time UTC+02:00 offset for these dates.

`official kickoff UTC = official Spanish local kickoff − 02:00`

All seven derived UTC instants equal the retained OpenLigaDB timestamps. Row-level evidence, source URLs, provider IDs, artifact ID, source hash, locale, timezone and conversion are recorded in `diagnostics/OPENLIGADB_LALIGA_KICKOFF_AUDIT_BATCH_4_2026-11-17.csv`.

## Sources

1. Official LALIGA Spanish matchday 4 results: https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-4
2. ENAIRE AIP Spain, GEN 2.1 temporal reference system: https://aip.enaire.es/aip/contenido_AIP/GEN/LE_GEN_2_1_en.pdf

## Limitations

- This batch covers seven clean observations only; it is not a complete audit of the 240 clean fixtures.
- The official web retrieval interface did not expose an exact retrieval clock-time; the audit records retrieval date only.
- The three contaminated observations remain excluded, and their provider-side cause remains unresolved.
- This batch is read-only evidence and does not satisfy the broader source qualification gates.
