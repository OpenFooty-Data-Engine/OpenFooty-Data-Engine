# OpenLigaDB La Liga 2026/27 kickoff audit — batch 1

Audit date: 2026-11-17  
Scope: first official matchday, clean ordered-pairing subset only  
Provider artifact: GitHub Actions run 44079406971, artifact 14327160033  
Source CSV: `provider_match_observations.csv`  
Source CSV SHA-256: `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`

## Result

- 7 clean fixtures checked.
- 7/7 official kickoff instants exactly match the provider's UTC timestamps after conversion.
- 0 timezone-only offsets, date mismatches, time mismatches, reschedule exceptions, or ambiguous cases in this batch.
- This is a partial batch only: 7 of 240 clean rows. It does not complete Issue #88.
- The 140 contaminated rows remain excluded.
- All 380 OpenLigaDB La Liga observations remain quarantined and `result_verification_status=unverified`. No canonical, standings, training, or prediction data was changed or promoted.

## Evidence and conversion

The official Spanish LALIGA matchday 1 results page lists each match's date and displayed kickoff time in Spanish locale. The official LALIGA scheduling announcement independently identifies the matchday 1 schedule. For these mainland-Spain venues, the Spanish Aeronautical Information Publication (ENAIRE), GEN 2.1, specifies summer local time as UTC+2 from the last Sunday in March through the Saturday before the last Sunday in October. Every match in this batch occurred in August 2026, so the reproducible conversion is:

`official kickoff UTC = official Spanish local kickoff − 02:00`

No provider timestamp was changed. The machine-readable row-level evidence is in `OPENLIGADB_LALIGA_KICKOFF_AUDIT_BATCH_1_2026-11-17.csv`.

## Sources

1. Official LALIGA Spanish results, matchday 1: https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-1
2. Official LALIGA matchday 1 scheduling announcement (14 July 2026): https://www.laliga.com/noticias/horarios-de-la-primera-jornada-de-laliga-ea-sports-2026-27
3. ENAIRE AIP Spain, GEN 2.1 temporal reference system: https://aip.enaire.es/aip/contenido_AIP/GEN/LE_GEN_2_1_en.pdf

## Limitations / next work

- The batch covers only the seven uncontaminated OpenLigaDB observations that correspond to official matchday 1 fixtures.
- Exact retrieval clock-times for the official web pages were not exposed by the retrieval interface; the CSV therefore records the retrieval date only. This is an explicit traceability limitation, and the batch is preliminary rather than fully acceptance-complete.
- The other three matchday 1 observations involve out-of-roster clubs and are not included in the clean comparison.
- Continue matchday-by-matchday. Record the official locale, exact source URL, displayed local date/time, timezone evidence, UTC conversion, and outcome for every clean row.
- Investigate any mismatch against official rescheduling history; never auto-correct provider records.
- Do not generalize this one-batch result to the remaining 233 clean rows.
