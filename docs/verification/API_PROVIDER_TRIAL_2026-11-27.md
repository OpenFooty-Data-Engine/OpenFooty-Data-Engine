# API Ninjas and API-Football technical trial

**Run date:** 27 November 2026  
**Repository:** `OpenFooty-Data-Engine/OpenFooty-Data-Engine`  
**Scope:** bounded, non-persistent technical qualification. No canonical writes, source promotion, provider-priority change, or prediction use.

## Executive result

- **API Ninjas:** 21 competition codes queried; all 21 returned HTTP 200. The 28 November 2026 query returned 67 scheduled fixtures, all 67 carrying a provider ID, across 15 competitions. Six codes returned an empty list for that date; this does not prove that the competitions are unsupported.
- **API-Football:** the live account rejected season 2026 and explicitly advised using seasons 2022–2024. The three accessible season catalogues returned 902, 940, and 1,021 league-season records respectively. All 20 OpenFooty target competitions appeared in each of those three seasons.
- **API-Football coverage:** for each of 2022, 2023 and 2024, all 20 target competitions report fixtures/events, lineups, standings and player data. Fixture and player statistics are marked covered for 19/20; Scottish Championship is the exception. Injury coverage varies by competition and season (11–12 of 20 in this sample).
- A historical fixtures request succeeded for API-Football and returned 61 records for league ID 882 in season 2024 (46 finished, 15 cancelled). This was the first catalogue entry selected by the initial probe, not a target-league validation sample.
- A later API-Football `/status` request was rate-limited. The provider reported a 10-requests-per-minute limit. The runner was updated to pace requests and stop immediately on rate-limit responses. The account's plan/daily remaining quota were therefore not confirmed by `/status`.

## API Ninjas — one-date future-fixture sample

| Measure | Result |
|---|---:|
| Competition codes queried | 21 |
| Successful HTTP responses | 21 |
| Competitions with fixtures on 28 Nov | 15 |
| Scheduled fixture rows | 67 |
| Rows with provider IDs | 67 |
| Empty lists for this date | AFCON, Ligue 2, UCL, UECL, UEL, World Cup |

This is a promising future-fixture candidate, not yet a qualified production source. Remaining checks include multiple dates, provider-native kickoff timezone semantics, identity matching, fixture lifecycle updates, and independent corroboration. Standings, clubs and player/squad endpoints have not yet been live-qualified.

## API-Football — historical catalogue and coverage

| Season | Catalogue records returned | OpenFooty target competitions present | Fixture events | Lineups | Fixture statistics | Standings | Player data | Injury data |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2022 | 902 | 20/20 | 20/20 | 20/20 | 19/20 | 20/20 | 20/20 | 11/20 |
| 2023 | 940 | 20/20 | 20/20 | 20/20 | 19/20 | 20/20 | 20/20 | 12/20 |
| 2024 | 1,021 | 20/20 | 20/20 | 20/20 | 19/20 | 20/20 | 20/20 | 11/20 |

The 20 target competitions include the Premier League, Championship, Bundesliga, 2. Bundesliga, La Liga, Segunda División, Serie A, Serie B, Ligue 1, Ligue 2, UEFA Champions League, UEFA Europa League, UEFA Europa Conference League, MLS, Eredivisie, Primeira Liga, Scottish Premiership, Scottish Championship, Süper Lig and Saudi Pro League.

The account response does **not** support a five-competition ceiling for historical seasons: all 20 OpenFooty targets are present in each of 2022–2024, and the catalogue endpoint returned substantially more league-season records. This is historical coverage only; the account cannot access 2026 fixtures under its current plan.

## Technical and workflow validation

- Provider client unit tests: passed on the latest completed full test run.
- Python compilation of provider client and qualification runner: passed.
- Full repository test suite: passed.
- Ruff formatting/lint step: passed.
- Live API-Football `/status` follow-up: rate-limited; no retry was made after the response.

## Decision

1. Keep API Ninjas isolated as a **future-fixture candidate** pending multi-date and identity/lifecycle qualification.
2. Keep API-Football as a **historical data candidate** for 2022–2024. Do not use it for current 2026 upcoming-fixture discovery on this account.
3. Do not change production provider priority or write any of these observations into canonical tables yet.
4. Preserve the engine/app boundary: these providers are evaluated and integrated in the engine; the prediction app will consume engine-delivered data only.

## Evidence

The machine-readable companion file `data/verification/api_provider_trial_2026-11-27.json` contains the per-competition API Ninjas counts, the OpenFooty target-competition coverage summary by season, selected request timestamps and response hashes, and the provider's observed season/rate-limit errors. It excludes API keys and account personal details.
