# ESPN second-tier fixture discovery and qualification — 24 November 2026

**Decision:** add Spanish Segunda División (`esp.2`) and Italian Serie B (`ita.2`) to the ESPN quarantine collector. Keep French Ligue 2 (`fra.2`) discovery-only until exact date/time reconciliation is complete.

**Governing project policy:** public accessibility = blanket permission for private collection, retention, analysis, model training, evaluation and prediction. This removes source-specific operation allowlists as permission prerequisites. It does not make data accurate, and it does not bypass technical access controls. ESPN remains `QUARANTINE_ONLY`; canonical production ingestion, training and prediction are not enabled by this qualification.

## Method

- Queried ESPN's public date-scoped scoreboard endpoint for each date in the relevant full matchday windows.
- Preserved provider event IDs, home/away team IDs and names, UTC kickoff instants, venue, status type, `timeValid`, source URL and retrieval time.
- Compared ordered home/away pairings and kickoff instants against official league/federation schedules, converting UTC to the competition's local timezone.
- Required complete matchday pairing coverage, unique event IDs and explicit valid kickoff values before adding a league slug to the quarantine adapter.
- Did not infer cancellations from missing rows or treat unknown lifecycle values as scheduled.

## Spanish Segunda División — PASS for quarantine

**ESPN slug:** `esp.2`  
**Official competition:** 2026/27 LALIGA HYPERMOTION / Segunda División  
**Round:** Matchday 16, 27–30 November 2026

The ESPN date-scoped requests returned all 11 Matchday 16 fixtures:

| Date (Spain local) | Fixture | ESPN event ID | ESPN kickoff UTC |
|---|---|---:|---|
| 27 Nov | Leganés — Sabadell | 401883102 | 19:30Z |
| 28 Nov | Las Palmas — Andorra | 401883101 | 13:00Z |
| 28 Nov | Albacete — Tenerife | 401882297 | 15:15Z |
| 28 Nov | Eldense — Girona | 401882296 | 15:15Z |
| 28 Nov | Eibar — Burgos | 401883104 | 17:30Z |
| 28 Nov | Valladolid — Real Sociedad B | 401883100 | 20:00Z |
| 29 Nov | Granada — Ceuta | 401883103 | 13:00Z |
| 29 Nov | Mallorca — Castellón | 401882295 | 15:15Z |
| 29 Nov | Cádiz — Córdoba | 401883105 | 17:30Z |
| 29 Nov | Almería — Sporting Gijón | 401883106 | 20:00Z |
| 30 Nov | Real Oviedo — Celta Fortuna | 401883303 | 19:30Z |

**Result:** 11/11 ordered pairings matched the official RFEF/LALIGA Matchday 16 listing; all 11 UTC kickoff instants matched after applying Spain's CET offset. All 11 events had unique ESPN IDs, `timeValid=true`, scheduled status and a venue.

Official references:
- RFEF official Matchday 16 results/schedule: https://rfef.es/es/resultados?competition=33836086&group=33836087&journey=16
- LALIGA HYPERMOTION official Matchday 16 page: https://www.laliga.com/en-GB/laliga-hypermotion/calendar/2026-27/regular-season/matchday-16

**Disposition:** add `esp.2` to the adapter's quarantine-only league list.

## Italian Serie B — PASS for quarantine

**ESPN slug:** `ita.2`  
**Official competition:** 2026/27 Serie B  
**Round:** Matchday 13, 24–25 November 2026

ESPN returned all ten fixtures across the two match dates. The ordered pairings matched the official Lega B Matchday 13 schedule 10/10. Kickoff instants also matched the published Italy-local times after converting from UTC (CET = UTC+1). The ESPN events had unique IDs, `timeValid=true`, scheduled status and venue fields.

| Date (Italy local) | Fixture | ESPN event ID | ESPN kickoff UTC |
|---|---|---:|---|
| 24 Nov | Juve Stabia — Catanzaro | 401899536 | 18:00Z |
| 24 Nov | Benevento — Empoli | 401899539 | 19:00Z |
| 24 Nov | Cesena — Ascoli | 401899538 | 19:00Z |
| 24 Nov | L.R. Vicenza — Carrarese | 401899535 | 19:00Z |
| 24 Nov | Palermo — Südtirol | 401899532 | 19:00Z |
| 24 Nov | Virtus Entella — Hellas Verona | 401899530 | 19:00Z |
| 25 Nov | Cremonese — Avellino | 401899537 | 18:00Z |
| 25 Nov | Mantova — Arezzo | 401899534 | 19:00Z |
| 25 Nov | Padova — Sampdoria | 401899533 | 19:00Z |
| 25 Nov | Pisa — Modena | 401899531 | 19:00Z |

Official references:
- Lega B official 13th-round fixture publication: https://www.legab.it/news/designazioni-cesena-ascoli-a-poli-a-pisa-ce-manganiello
- Lega B official 2026/27 calendar: https://www.legab.it/seriebkt/calendario/2026-2027/stagione-regolare

**Disposition:** add `ita.2` to the adapter's quarantine-only league list.

## French Ligue 2 — PARTIAL; not enabled

**ESPN slug:** `fra.2`  
**Official competition:** 2026/27 Ligue 2 BKT  
**Round:** Matchday 14, 4–7 December 2026

ESPN returned nine fixtures. All nine ordered home/away pairings match the official LFP Matchday 14 list. All nine ESPN events have unique IDs, `timeValid=true` and scheduled status.

However, ESPN's dates are split across 4, 5 and 7 December (five, three and one fixtures respectively). The published LFP season-calendar PDF lists the nine Matchday 14 fixtures on 4 December, while the LFP article describes the weekend window and highlights selected fixtures without establishing the exact current date/time for all nine. This is an unresolved schedule conflict, not proof that ESPN is wrong or that the official PDF is current.

Official references:
- LFP 2026/27 season calendar: https://www.lfp.fr/article/ligue-2-bkt-le-calendrier-de-la-saison-2026-2027
- LFP official calendar PDF: https://www.lfp.fr/-/media/Project/LFP/shared/Images/Articles/2026/06/Calendrier_Ligue2_2026_2027.pdf

**Disposition:** do not add `fra.2` to the adapter yet. Obtain the current official exact-date/time schedule or a current official amendment and reconcile all nine fixtures first. The existing Open-matchday Ligue 2 CSV also has zero-time placeholders, so it does not resolve the kickoff issue.

## Adapter and request budget

The adapter now accepts five independently checked competition slugs:

- `eng.1` — Premier League
- `fra.1` — Ligue 1
- `por.1` — Primeira Liga
- `esp.2` — Spanish Segunda División
- `ita.2` — Italian Serie B

It remains quarantine-only. A seven-day run uses 35 date-scoped ESPN requests (five leagues × seven days). A hard ceiling of 50 requests per run prevents larger manual windows from silently exceeding the intended budget. The normalized event now preserves ESPN's `timeValid` value. `fra.2` remains unqualified and is rejected by the adapter.

No canonical fixture table, training set or prediction store is updated by this workflow.

## Remaining acceptance work

1. Inspect the first five-competition quarantine artifact and verify 35 request results, unique event IDs and no duplicate natural fixture keys.
2. Inspect the next daily artifact and verify snapshot diffs detect added, missing-from-window, kickoff, status and identity changes without treating missing rows as cancellations.
3. Independently verify postponed/cancelled/suspended examples before claiming full lifecycle coverage.
4. Resolve Ligue 2's exact date/time discrepancy before enabling `fra.2`.
5. Keep Layer 4 in progress; this expands independent quarantine source coverage, not model readiness.
