# Layer 8 retained pre-match availability aggregate — 29 November 2026

**Status: PARTIAL.** Offline aggregate replay of four retained DataSportsAPI team/fixture audits. No new provider calls were made.

## Aggregate coverage

- Four teams, four fixtures, four competitions.
- 118 squad records: 17 with an injury object and 101 without one.
- Zero suspension entries in these four responses; suspension completeness is not established.
- No player names or free-text injury descriptions are included.

| Team | Competition | Squad records | Injury object | No injury object |
|---|---|---:|---:|---:|
| Aberdeen | Scottish Premiership | 28 | 7 | 21 |
| Liverpool FC | Premier League | 31 | 4 | 27 |
| Napoli | Serie A | 31 | 5 | 26 |
| Wolverhampton Wanderers | EFL Championship | 28 | 1 | 27 |
| **Total** | **4 competitions** | **118** | **17** | **101** |

## Official-evidence distinctions

- **Aberdeen:** 3 of 7 positive records correlated with the official update; four were not assessed by that update.
- **Liverpool:** all four positive records were reviewed against official team news. Provider statuses were two out and two dayToDay; official wording ranged from ruled out to doubt or under assessment, so exact category equivalence is not assumed.
- **Napoli:** five provider injury-object players were absent from the official 19-player call-up. This is directional selection evidence, not proof that all five were injured. Nineteen call-up players had no provider injury object; seven no-injury-object players were outside the call-up.
- **Wolves:** one positive injury record correlated with the official update. One player with a null injury object was nevertheless named in official pre-match absence reporting; the other 26 null records were not assessed.

## Technical decision

- Null injury objects remain unknown, not fit.
- Absence from a matchday call-up is not proof of injury.
- A call-up is not a confirmed starting XI.
- Provider expected-return dates are not confirmed return-to-play dates.
- Zero suspension entries does not establish suspension completeness.
- Provider upstream independence remains unestablished.
- No player-impact score or 5% model component is enabled.
- No canonical ingestion, feature activation, training, prediction or model-weight change occurred.

## Evidence lineage

All four raw squad responses are from workflow run #46109721054, artifact #15248712565, archive SHA-256:

38e4c9434c7335416e74e986b0fad2eeb35435de8c8627f23fe9cd704e5b4790

The raw payload paths and SHA-256 values are retained in the machine-readable report at data/verification/layer8_prematch_availability_aggregate_2026-11-29.json.

Source audits:
- data/verification/datasportsapi_aberdeen_prematch_availability_2026-11-28.json
- data/verification/datasportsapi_liverpool_prematch_availability_2026-11-28.json
- data/verification/datasportsapi_napoli_prematch_availability_2026-11-28.json
- data/verification/datasportsapi_wolves_null_injury_coverage_2026-11-28.json
