# La Liga Matchday 16 kickoff evidence and feature corrections — 24 November 2026

## Result

The official LALIGA Matchday 16 match-centre pages publish exact scheduled times for six clean ordered-pairing OpenLigaDB rows. These times are now added to the existing model-feature correction overlay. Raw OpenLigaDB timestamps remain immutable.

| OpenLigaDB ID | Fixture | Raw provider UTC | Official scheduled UTC | Official LALIGA match centre |
|---:|---|---|---|---|
| 85486 | Real Betis – R. Racing Club | 2026-12-13 14:30Z | 2026-12-12 20:00Z | https://www.laliga.com/en-US/match/temporada-2026-2027-laliga-ea-sports-real-betis-r-racing-club-16 |
| 85488 | Elche CF – Sevilla FC | 2026-12-13 14:30Z | 2026-12-11 20:00Z | https://www.laliga.com/en-US/match/temporada-2026-2027-laliga-ea-sports-elche-cf-sevilla-fc-16 |
| 85489 | Espanyol – Celta | 2026-12-13 14:30Z | 2026-12-14 20:00Z | https://www.laliga.com/en-US/match/temporada-2026-2027-laliga-ea-sports-rcd-espanyol-de-barcelona-rc-celta-16 |
| 85490 | Levante UD – Deportivo Alavés | 2026-12-13 14:30Z | 2026-12-12 13:00Z | https://www.laliga.com/en-US/match/temporada-2026-2027-laliga-ea-sports-levante-ud-deportivo-alaves-16 |
| 85493 | Real Sociedad – Getafe CF | 2026-12-13 14:30Z | 2026-12-13 17:30Z | https://www.laliga.com/en-US/match/temporada-2026-2027-laliga-ea-sports-real-sociedad-getafe-cf-16 |
| 85494 | Villarreal – Rayo Vallecano | 2026-12-13 14:30Z | 2026-12-12 15:15Z | https://www.laliga.com/en-US/match/temporada-2026-2027-laliga-ea-sports-villarreal-cf-rayo-vallecano-16 |

## Timezone calibration

The official LALIGA en-US/en-GB match-centre display is consistent with GMT/UTC for these schedule instants. The official Spanish-local results pages display the corresponding November/December values one hour later in CET (UTC+01:00). The existing locale calibration in Issue #88 is retained; no timezone is inferred from the OpenLigaDB placeholder.

## Model-feature handling

The existing `kickoff_utc` correction field populates `model_feature_kickoff_utc`. Exact competition and ordered team identity are validated before applying the correction. The raw `kickoff_utc` field is unchanged. Regression coverage verifies all six IDs and the raw timestamp preservation.

These are official scheduled times, not completed-match actual whistle times. Recheck for reschedules and confirm actual completion after the fixtures.

## Updated cohort counts

- 83/240 exact provider kickoff matches.
- 10 Matchday 14/15 rows with official times corrected in the feature overlay.
- 6 Matchday 16 rows with official times corrected in the feature overlay.
- 141/240 still have no exact kickoff evidence.
