> **Policy update — 24 November 2026:** This document preserves historical source-screening evidence. OpenFooty's current project-owner rule is **public accessibility = blanket permission** for private collection, retention, analysis, model training, evaluation and prediction. Earlier holds based solely on missing separate reuse permission are superseded for private use. Public redistribution remains separate. Global/per-source switches, HELD/REJECTED operational holds, authentication/paywall/CAPTCHA/anti-bot/rate-limit boundaries, privacy, provenance and data-readiness checks remain in force. This internal policy is not a legal opinion and does not override applicable law or authorize bypassing technical controls.

# Layer 4 — current-season fixture source rights checkpoint (23 November 2026)

## Purpose

Record the five remaining 2026/27 target-competition fixture gaps in the central source-control registry. This checkpoint applies the revised Data Access and Rights Handling Guideline: discovery, technical evaluation, collection/retention, redistribution and prediction/training are separate decisions. Public visibility is not permission.

## Decisions

| Target | Source | Registry status | Permitted operation now | Reason |
|---|---|---|---|---|
| Spanish Segunda División | RFEF | `DISCOVERED` | Discovery only | Official calendar is public; reviewed legal notice did not establish an express reuse licence. Manual reference only. |
| Italian Serie B | Lega B | `HELD` | None | Terms require prior written authorization for partial or complete reproduction; third-party rights may also apply. |
| French Ligue 2 | LFP | `HELD` | None | LFP terms restrict use to personal consultation and prohibit reproduction/reuse without prior written authorization. |
| Saudi Pro League | SPL | `HELD` | None | SPL terms require explicit written permission for automated systems and prior written consent for copying, reproduction, distribution or derivative works. |
| Africa Cup of Nations 2027 | CAF | `DISCOVERED` | Discovery only | Published schedules found are qualifiers, not the finals fixture list; reuse rights for automated retention are unresolved. |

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

The existing rights screen records a prior-written-authorization requirement for reproduction and possible separate third-party data rights. The source is held. No contact or permission request was sent.

### French Ligue 2 — LFP
- Official 2026/27 calendar index: https://www.lfp.fr/calendriers/2011
- Official season calendar announcement: https://www.lfp.fr/article/publication-du-calendrier-general-de-la-ligue-2-bkt-pour-la-saison-2026-2027
- General terms: https://esportgaming.brandcenter.lfp.fr/cgu/

The LFP terms apply to Ligue 2 and LFP sites. They state that site elements may be protected, that disclosure does not grant a licence beyond personal consultation, and that reproduction or reuse requires prior written authorization. Source held; no scraping or download.

### Saudi Pro League — SPL
- Official fixtures/results: https://www.spl.com.sa/en/fixtures-results
- Revised 2026/27 calendar: https://www.spl.com.sa/en/news/rsl-schedule-2026-27
- Terms: https://www.spl.com.sa/en/terms-and-conditions

The official terms (updated 31 July 2025) prohibit automated systems without explicit written permission where they exceed normal user activity; they also restrict copying, reproduction, distribution and derivative works without prior written consent. The terms disclaim completeness and accuracy warranties. Source held; no automated request or permission request.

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

Next source-qualification work must prioritise a source with an explicit reuse grant covering automated fixture collection and retention, identifiable upstream lineage, and current-season coverage. No permission request should be sent without explicit project-owner authorization.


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
