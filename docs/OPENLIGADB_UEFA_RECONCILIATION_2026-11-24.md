# OpenLigaDB UEFA reconciliation and result semantics — 24 November 2026

## Scope and current endpoint coverage

The retained scheduled collection artifact is [14871689885](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45288984305). It records 1,276 rows across six competitions. Its Champions League `ucl2026` endpoint contained 32 rows, all dated 8 September 2026, with no future-kickoff candidates.

A live read-only check of the catalogued `ucl` endpoint on 24 November returned **72 unique match IDs**, with `leagueShortcut=ucl` and kickoff dates from 8 September through 4 November 2026. The collector was using the wrong `ucl2026` shortcut; this PR changes it to `ucl`. The 72-row live response still contains no future fixtures. The 2026/27 Champions League league phase has 36 teams and eight matchdays (144 total matches), so the current OpenLigaDB endpoint response is only a partial result history, not a complete fixture catalogue. Do not infer missing fixtures or cancellation from absence.

## Match-specific result adjudications

| Event ID | Competition | Fixture | Raw OpenLigaDB anomaly | Model-feature handling |
|---:|---|---|---|---|
| 87412 | UCL | Viking vs FC Bayern München | Duplicate halftime rows conflict: 2–0 and 0–0; full time 3–3 | Independent DFB match centre confirms 3–3 (2–0 HT). Keep raw rows; attach 2–0 halftime feature. |
| 87778 | UEL | AZ Alkmaar vs Hapoel Beer-Sheva | Four duplicate 0–0 halftime rows; conflicting full-time rows 2–1 and 0–0 | UEFA fixtures/results publication and Matchday 2 round-up confirm 2–1. Keep raw rows; attach 2–1 full-time and 0–0 halftime model features. |
| 88290 | UECL | Brighton & Hove Albion vs Kauno Žalgiris | Duplicate halftime rows conflict: 2–0 and 0–0; full time 4–0 | UEFA confirms 4–0; Sky Sports match report confirms Brighton doubled the lead on the stroke of halftime. Keep raw rows; attach 2–0 halftime feature. |

Evidence:
- Viking 3–3 Bayern: [UEFA matchday results](https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--2026-27-uefa-champions-league-all-the-league-phase-fixtures-a/) and [DFB match data centre](https://datencenter.dfb.de/en/data-center/champions-league/2026-2027/2/2429676)
- AZ Alkmaar 2–1 Hapoel Beer-Sheva: [UEFA fixtures/results](https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-uefa-europa-league-all-the-league-phase-fixtures-and-results/) and [UEFA Matchday 2 round-up](https://www.uefa.com/uefaeuropaleague/news/02aa-21d5fae639b5-76054eaabd62-1000--europa-league-matchday-2-highlights-and-round-up-benfica-/)
- Brighton 4–0 Kauno Žalgiris: [UEFA Conference League results](https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--2026-27-conference-league-league-phase-fixtures/) and [Sky Sports match report](https://www.skysports.com/football/brighton-and-hove-albion-vs-kauno-zalgiris/7574650310034865232)

The corrections are stored in `data/corrections/openligadb_corrections_2026-11-24.json`. The collector now exposes duplicate/conflicting result-kind flags and separates `model_feature_score` from `model_feature_half_time_score`. A conflicting regulation-time result no longer silently selects one duplicate. A model-feature correction can adjudicate the affected score field while preserving the raw source values and the original `result_quality_flags`.

## Existing Premier League corrections retained

The same overlay retains ten stale-status completed-match results and the official Bournemouth–Brentford 2–2 correction. The provider's raw status, `matchIsFinished`, `match_results`, `full_time_score` and goal arrays are not rewritten.

## Other OpenLigaDB integrity gates still open

- **La Liga kickoff audit:** 77/240 actual kickoff instants have been verified; six more have schedule-only evidence. Six further rows have schedule-only evidence; 157 have no kickoff evidence. Therefore 163/240 still lack an actual-kickoff verification. All 380 `la1` rows remain quarantined.
- **La Liga identity:** the 140-row classification is recorded separately in `OPENLIGADB_LALIGA_140_IDENTITY_RECONCILIATION_2026-11-24.md`: 128 ordered pairings absent from the KNVB programme, 11 pairings dated outside their official windows, and one provisional date-window candidate. None is confirmed Eredivisie by that comparison.
- **2. Bundesliga kickoff audit:** 162/306 exact kickoff instants verified; the remaining 144 Matchdays 19–34 await DFL's published exact schedule, expected no later than the week beginning 21 December 2026.
- **UCL future fixtures:** current `ucl` endpoint returned 72 historical results and no future fixtures. The missing half of the league-phase schedule remains a coverage gap; do not infer or fabricate fixtures.

No raw provider payload is rewritten. No source-wide promotion, model-weight change, or prediction run is made by this reconciliation.
