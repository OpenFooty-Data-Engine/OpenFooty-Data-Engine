# OpenLigaDB La Liga 2026/27 kickoff audit — batch 2

Audit date: 2026-11-17  
Scope: clean ordered-pairing subset of official LALIGA matchday 2  
Provider artifact: GitHub Actions run 44079406971, artifact 14327160033  
Source CSV SHA-256: `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`

## Result

- 6 clean ordered pairings checked from the 10 provider observations associated with this matchday.
- 6/6 official kickoff instants exactly match the provider UTC timestamps after conversion.
- 4 observations with foreign/non-roster opponents remain excluded from this clean comparison.
- No provider record, canonical fixture, score, standings, training input, or prediction input was changed or promoted.
- All 380 OpenLigaDB La Liga observations remain quarantined and `result_verification_status=unverified`.

## Method

The official LALIGA Spanish matchday 2 results page supplies the match identity, local date, and displayed kickoff time. All six audited matches occurred in mainland Spain in August 2026. ENAIRE AIP Spain GEN 2.1 specifies the applicable summer-time UTC+02:00 offset for this period. Therefore:

`official kickoff UTC = official Spanish local kickoff − 02:00`

Each resulting UTC instant exactly equals the retained OpenLigaDB timestamp. Row-level evidence, source URLs, provider IDs, artifact ID, source hash, locale, timezone and conversion are recorded in `diagnostics/OPENLIGADB_LALIGA_KICKOFF_AUDIT_BATCH_2_2026-11-17.csv`.

## Sources

1. Official LALIGA Spanish matchday 2 results: https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-2
2. ENAIRE AIP Spain, GEN 2.1 temporal reference system: https://aip.enaire.es/aip/contenido_AIP/GEN/LE_GEN_2_1_en.pdf

## Limitations

- This batch covers six clean observations only; it is not a complete audit of the 240 clean fixtures.
- The retrieval interface exposed the retrieval date but not a precise retrieval clock-time; exact retrieval timestamps are therefore not claimed.
- Continue to preserve contaminated observations separately and investigate any mismatch against official rescheduling history.
- No source qualification gate is satisfied by this batch alone.
