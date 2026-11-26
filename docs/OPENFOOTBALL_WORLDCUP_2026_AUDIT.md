# OpenFootball FIFA World Cup 2026 results audit

## Source

- Repository: https://github.com/openfootball/worldcup
- Pinned revision: `25260b1d629c74ade80b5724b0b7e21cd1104458`
- Group-stage path: `2026--canada-usa-mexico/cup.txt` (72 expected matches)
- Knockout path: `2026--canada-usa-mexico/cup_finals.txt` (32 expected matches, match numbers 73–104)
- Licence: repository `LICENSE.md`, CC0 1.0 Universal.
- Source family: OpenFootball. This is not independent corroboration of OpenFootball football.json or other OpenFootball repositories.

## Audit scope

The workflow pins and downloads the two match files and CC0 notice, records SHA-256, parses team pairings, dates, local kickoff offsets, full-time score, half-time score when directly present, extra-time flag, penalty shootout score and venue, then checks duplicate identities and expected match numbering.

A selected six-match sample is compared with FIFA official match reports/schedule publications across the round of 32, round of 16, semi-final, bronze final and final. This is a bounded check only, not full tournament-wide validation.

## Qualification boundary

The output is `CANDIDATE_ONLY`. The audit does not create canonical fixtures/results or activate training/prediction. It is one source family; do not count it as an independent confirmation of any other OpenFootball feed. Preserve the distinction between the 90/120-minute score and penalty shootout score.

The 2026 tournament is completed and is a historical results resource, not a future-fixture feed. It does not fill AFCON or any UEFA club competition coverage.
