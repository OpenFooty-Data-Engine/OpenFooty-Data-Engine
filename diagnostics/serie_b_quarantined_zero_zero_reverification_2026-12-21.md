# Serie B 2025/26 — quarantined 0-0 result re-verification

**Executed:** 2026-12-21

> **Superseding update:** The 71 fixtures described as still blocked at the time of this repair were subsequently recovered through evidence-bound ingestion. The full season now has 380/380 accepted results, exact kickoffs, and completed lifecycle. See the [final Serie B completion report](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_2025_26_completion_2026-12-21.md).  
**Database:** Neon `openfooty` / `rebuild-schema-dev`  
**Method:** evidence-backed result resolution using `openfooty.resolve_fixture_result_conflict`.

## Finding

The 26 Serie B 2025/26 results previously quarantined as provisional 0-0 placeholders were genuine regulation-time 0-0 draws. The independent TuttoMercatoWeb matchday archive lists each fixture and score. The archive covers the full 2025/26 Serie B season: [TuttoMercatoWeb — Serie BKT 2025–2026 calendar and results](https://www.tuttomercatoweb.com/calendario_classifica/serie_b/2025-2026).

Official Lega B match reports independently corroborate several of these draws, including:
- Reggiana–Virtus Entella 0–0 ([Lega B match report](https://www.legab.it/seriebkt/ultime-news/il-modena-recupera-imbattuto-allo-stirpe)).
- Bari–Spezia 0–0 and Südtirol–Monza 0–0 ([Lega B match report](https://www.legab.it/news/controsorpasso-frosinone)).
- Modena–Palermo 0–0 and Catanzaro–Sampdoria 0–0 ([Lega B match report](https://www.legab.it/seriebkt/ultime-news/il-record-del-venezia-e-il-fortino-del-menti)).

## Controlled repair

- Added the source registry entry `web:tuttomercatoweb.com`.
- Added 26 fixture-specific evidence records, each containing the fixture ID, original result ID, matchday, teams, 0–0 regulation score, source URL, and SHA-256 content fingerprint.
- Evidence classification: `verified`; confidence: `0.97`.
- Reused the existing provisional result rows; no duplicate result rows were inserted.
- Promoted each correct provisional row through `resolve_fixture_result_conflict`.
- No fixture lifecycle or kickoff values were changed.
- Updated the open historical-results DQ issue to reflect the new counts.

## Repaired fixtures

| Matchday | Fixture | Result |
|---:|---|---:|
| 2 | Carrarese – Padova | 0–0 |
| 2 | Juve Stabia – Venezia | 0–0 |
| 2 | Palermo – Frosinone | 0–0 |
| 2 | Spezia – Catanzaro | 0–0 |
| 3 | Juve Stabia – Reggiana | 0–0 |
| 6 | Carrarese – Modena | 0–0 |
| 6 | Palermo – Venezia | 0–0 |
| 6 | Sampdoria – Catanzaro | 0–0 |
| 7 | Avellino – Mantova | 0–0 |
| 10 | Juve Stabia – Bari | 0–0 |
| 12 | Reggiana – Virtus Entella | 0–0 |
| 13 | Carrarese – Reggiana | 0–0 |
| 13 | Modena – Südtirol | 0–0 |
| 16 | Südtirol – Bari | 0–0 |
| 18 | Carrarese – Mantova | 0–0 |
| 21 | Modena – Palermo | 0–0 |
| 21 | Catanzaro – Sampdoria | 0–0 |
| 22 | Empoli – Modena | 0–0 |
| 23 | Carrarese – Südtirol | 0–0 |
| 24 | Südtirol – Monza | 0–0 |
| 24 | Bari – Spezia | 0–0 |
| 27 | Avellino – Juve Stabia | 0–0 |
| 29 | Modena – Cesena | 0–0 |
| 30 | Südtirol – Pescara | 0–0 |
| 30 | Sampdoria – Venezia | 0–0 |
| 31 | Reggiana – Monza | 0–0 |

## Post-repair verification

| Measure | Before | After |
|---|---:|---:|
| Accepted results | 283 | 309 |
| Provisional results | 26 | 0 |
| Fixtures with no result row | 71 | 71 |
| Fixtures total | 380 | 380 |

Live database checks confirmed:
- Exactly 26 accepted 0–0 results now reference evidence from `phase1-serie-b-zero-zero-verification-v1`.
- No provisional Serie B results remain for this season.
- The historical-results DQ issue remains open with `missing_results=71`, `accepted_results=309`, and `expected_fixtures=380`.

## Subsequent recovery

The remaining 71 fixtures were later registered with auditable legacy fixture keys through migration 020 and promoted through the standard evidence-bound ingestion batch. Their results, exact schedules, and completed lifecycle are now verified. No direct canonical result or schedule writes were made.
