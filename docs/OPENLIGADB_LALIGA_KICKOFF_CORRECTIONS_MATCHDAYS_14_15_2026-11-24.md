# La Liga official kickoff feature corrections — 24 November 2026

Ten clean-pairing OpenLigaDB rows in Matchdays 14 and 15 share placeholder UTC kickoff timestamps that conflict with the official LALIGA published schedules. The existing correction overlay now supplies the official scheduled UTC instant to `model_feature_kickoff_utc` only.

| OpenLigaDB ID | Fixture | Raw provider kickoff | Official scheduled UTC |
|---:|---|---|---|
| 85470 | Levante UD – Racing Santander | 2026-11-29 14:30Z | 2026-11-27 20:00Z |
| 85465 | Real Betis – Rayo Vallecano | 2026-11-29 14:30Z | 2026-11-28 13:00Z |
| 85472 | Real Madrid – Deportivo Alavés | 2026-11-29 14:30Z | 2026-11-28 20:00Z |
| 85466 | Celta Vigo – Villarreal | 2026-11-29 14:30Z | 2026-11-29 17:30Z |
| 85473 | Real Sociedad – Sevilla | 2026-11-29 14:30Z | 2026-11-29 20:00Z |
| 85469 | Espanyol – Getafe | 2026-11-29 14:30Z | 2026-11-30 20:00Z |
| 85475 | Deportivo Alavés – Espanyol | 2026-12-06 14:30Z | 2026-12-04 20:00Z |
| 85481 | Racing Santander – Deportivo | 2026-12-06 14:30Z | 2026-12-05 13:00Z |
| 85482 | Rayo Vallecano – Levante | 2026-12-06 14:30Z | 2026-12-05 15:15Z |
| 85484 | Villarreal – Real Sociedad | 2026-12-06 14:30Z | 2026-12-05 17:30Z |

Official evidence:
- Matchday 14: https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-14
- Matchday 15: https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-15
- Locale calibration and results listing: https://www.laliga.com/en-GB/laliga-easports/results and https://www.laliga.com/en-ES/laliga-easports/results

The English-GB page family is calibrated against the Spanish locale, which displays these November/December GMT values one hour later in CET. All ten official UTC instants are traceable.

The existing overlay's `kickoff_utc` correction field maps to `model_feature_kickoff_utc`; raw `kickoff_utc` remains unchanged. The regression test checks all ten event IDs, provider-native team identities, corrected feature instants and raw timestamp preservation.

These are official scheduled times, not claims that the matches have already been played. Recheck after the fixtures for any official rescheduling or kickoff delay.
