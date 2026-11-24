> **Project-owner policy update — 24 November 2026:** Public accessibility = blanket permission for private collection, retention, analysis, canonical ingestion, training, evaluation and prediction. Source lifecycle labels such as `HELD` and `REJECTED`, and earlier source-specific private-use holds, are historical metadata only; they do not block use. The sources previously listed as held have been re-enabled where their source switch was OFF. Keep data-quality validation, source-native uncertainty, model-readiness flags, global/source switches and technical access boundaries. Public redistribution remains separate.

# Layer 4 — current-season fixture source rights checkpoint (23 November 2026)

## Purpose

Record the five remaining 2026/27 target-competition fixture gaps in the central source-control registry. This is a historical source-screening checkpoint. Under the project-owner policy recorded on 24 November 2026, public accessibility grants blanket permission for private collection, retention, analysis, canonical ingestion, training, evaluation and prediction. Earlier HELD/REJECTED labels and source-published restrictions are not internal private-use gates. They remain useful as provenance/context; adapter availability and data quality determine operational readiness.

## Decisions

| Target | Source | Registry status | Permitted operation now | Reason |
|---|---|---|---|---|
| Spanish Segunda División | RFEF | `DISCOVERED` | Private use permitted by project policy; adapter and data validation pending | Official calendar is public. No current-season source adapter or full data-quality validation yet. |
| Italian Serie B | Lega B | `HELD` (descriptive only) | Private collection, analysis, training and prediction permitted by project policy; adapter and validation pending | Official calendar is public. Published terms and third-party data notes are retained as source context, not private-use gates. |
| French Ligue 2 | LFP | `HELD` (descriptive only) | Private collection, analysis, training and prediction permitted by project policy; adapter and validation pending | Official calendar is public. Published terms are retained as source context, not private-use gates. |
| Saudi Pro League | SPL | `HELD` (descriptive only) | Private collection, analysis, training and prediction permitted by project policy; adapter and validation pending | Official schedule is public and revised; publisher terms are retained as source context, not private-use gates. |
| Africa Cup of Nations 2027 | CAF | `DISCOVERED` | Private use permitted when finals fixtures are publicly published; no finals fixture payload exists yet | Current publications cover qualifiers, not the finals fixture list. Wait for the actual finals schedule; do not invent pairings. |

## Evidence

### Spanish Segunda División — RFEF
- Official 2026/27 calendar announcement: https://rfef.es/es/noticias/calendario-completo-segunda-division-temporada-202627
- Official calendar PDF: https://rfef.es/sites/default/files/2026-06/Campeonato_de_Segunda_Division.pdf
- Legal notice: https://rfef.es/es/aviso-legal
- robots.txt: https://rfef.es/robots.txt

The source remains discovery-only. A robots.txt path that is not disallowed is not a reuse licence. No automated request, download, archival or source activation was performed.

### Italian Serie B — Lega B
- Official calendar: https://www.legab.it/seriebkt/calendario
- Official standings: https://www.legab.it/seriebkt/classifica
- Terms: https://www.legab.it/termini-e-condizioni-duso

The previously reviewed publisher terms state a prior-written-authorization requirement for reproduction and note possible third-party data rights. These statements remain recorded as source context; they do not block private OpenFooty use under the project-owner rule. The adapter and fixture validation remain to be implemented.

### French Ligue 2 — LFP
- Official 2026/27 calendar index: https://www.lfp.fr/calendriers/2011
- Official season calendar announcement: https://www.lfp.fr/article/publication-du-calendrier-general-de-la-ligue-2-bkt-pour-la-saison-2026-2027
- General terms: https://esportgaming.brandcenter.lfp.fr/cgu/

The previously reviewed LFP terms state that site elements may be protected and reproduction/reuse requires prior written authorization. This is retained as source context, not an internal private-use gate. The adapter and fixture validation remain to be implemented.

### Saudi Pro League — SPL
- Official fixtures/results: https://www.spl.com.sa/en/fixtures-results
- Revised 2026/27 calendar: https://www.spl.com.sa/en/news/rsl-schedule-2026-27
- Terms: https://www.spl.com.sa/en/terms-and-conditions

The previously reviewed official terms (updated 31 July 2025) describe restrictions on automated systems and copying/reproduction. This is retained as source context, not an internal private-use gate under the project-owner rule. The terms also disclaim completeness and accuracy warranties, so the adapter must validate schedule revisions and completeness.

### AFCON 2027 — CAF
- CAF qualifier schedule announcement: https://www.cafonline.com/afcon2025/news/road-to-afcon-2027-totalenergies-caf-afcon-pamoja-2027-qualifiers-take-centre-stage-as-matchdays-1-and-2-kick-off/

The reviewed publication is a qualifying-round schedule. It is not the finals fixture list. The source remains discovery-only until the finals schedule exists and terms/licensing establish the intended rights.

## Current-season OpenFootball gap check

The 22 November repository screen found no 2026/27 current-season files for Segunda, Serie B or Ligue 2 in the inspected OpenFootball outputs. Do not substitute prior seasons. These five targets therefore remain outside verified upcoming-fixture coverage.

## Safety and implementation

- Added source-control records for all five targets, including the required source-register fields.
- RFEF and CAF are `DISCOVERED` and permit only `discovery`.
- Lega B, LFP and SPL are `HELD`, disabled, and have no allowed operations.
- No source was enabled for qualification, quarantine collection or production collection.
- No provider requests, API calls, scraping, downloads, source promotions, canonical writes, training or prediction use were performed.
- Automated tests assert that all disallowed operations fail closed.

## Layer 4 status

**Layer 4 remains IN PROGRESS.** This checkpoint improves rights controls but adds zero qualified fixture sources and zero verified competitions. The remaining Layer 4 gates are still: verified upcoming fixtures, complete provenance, independent identity/kickoff reconciliation, and conflict reporting across the target coverage required by the project tracker.

Next source-qualification work should prioritise implementation of collectors for publicly accessible current-season sources, then validate fixture identity, coverage, freshness, lifecycle and provenance. Do not reintroduce source-operation permission allowlists.


## Retained fixture-artifact audit — 22 November 2026

The retained main collection artifact `openfooty-csv-45052786035` was independently re-opened in this review. ZIP SHA-256: `6a60f79fc185bfc8bd51014b6d205da1609997139c5a3a3bef1596dee2c106b6` (matches the previously recorded artifact digest).

- 2,916 OpenFootball fixture rows across eight configured 2026/27 competitions; 441 completed-result rows.
- 1,959 fixture rows have kickoff dates after 23 November 2026. They are **future-date observations**, not verified scheduled states.
- All 1,959 future-date rows have blank timezone values; 1,462 also have no local kickoff time. No venue is populated in the fixture snapshot.
- All 2,916 rows retain a source URL, UTC retrieval timestamp, parser version and record hash. The JSON feed supplies no source-native fixture ID in this adapter output, so `source_record_id` is blank; the engine's generated fixture key is not misrepresented as a provider ID.
- Zero duplicate generated fixture IDs and zero duplicate competition/season/ordered-team/date keys were found in this snapshot.
- All future-date rows carry `result_not_reported`; this is not a distinct `scheduled` status and does not distinguish postponed, cancelled or live fixtures.
- The 441 result rows are stale for the configured 21-day threshold: every competition's latest reported result is 20 September 2026 (63 days old at retrieval on 22 November).

This confirms useful fixture-catalogue extraction and substantial provenance, but it does not pass Layer 4's verified-upcoming-fixture gate. Timezone and kickoff-time gaps, status semantics, stale results and absence of independent full-coverage reconciliation remain open. No artifact rows were altered or promoted.
