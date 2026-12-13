# Layer 8 availability timeline — 30 November 2026

**Decision: observational timeline only. The 5% player-availability model component remains inactive.**

## Scope and source

This report is an offline analysis of five retained FPL public-bootstrap snapshots from 25–30 November 2026, read from the `fpl-availability-archive` branch. No provider requests were made.

The output is intentionally name-free. It contains no player names, free-text news, injury descriptions, birth dates, prices, fantasy scores, ownership or transfers. The source fields retained are player ID, team ID, position type, raw status code, chance fields, news timestamp, minutes and starts.

## Snapshot summary

| Measure | Result |
|---|---:|
| Snapshots | 5 |
| Unique player IDs | 675 |
| Player-snapshot records | 3,371 |
| Latest teams | 20 |
| Latest player records | 675 |
| Latest missing news timestamps | 275 |
| Latest future news timestamps | 0 |
| Latest missing minutes | 0 |
| Latest missing starts | 0 |

## Adjacent snapshot changes

| Interval | Matched | Status changes | Next-round chance changes | News timestamp changes | Minutes changes | Starts changes |
|---|---:|---:|---:|---:|---:|---:|
| 25–26 Nov | 674 | 6 | 6 | 3 | 0 | 0 |
| 26–27 Nov | 674 | 13 | 14 | 6 | 30 | 22 |
| 27–29 Nov | 674 | 8 | 8 | 5 | 93 | 66 |
| 29–30 Nov | 674 | 25 | 25 | 12 | 187 | 132 |

The latest interval includes one new player record and zero removals. No team-ID or position-type changes occurred in any interval. Counts describe changes in source fields, not confirmed injuries or availability outcomes.

## Data-quality interpretation

- Missing news timestamp remains unknown; it is not interpreted as fit or available.
- Null chance-of-playing values remain unknown.
- A status code is retained as a raw code; the timeline does not translate it into medical truth.
- Future or malformed news timestamps are validation errors.
- Minutes and starts are historical participation context, not expected minutes or player-quality scores.
- A team-ID change is recorded as a change, not automatically adjudicated as an identity failure.

## Model boundary

The timeline does not calculate player impact, replacement quality, expected lineup or team-strength adjustment. It does not activate or feed the 5% availability component, does not impute missing values and does not redistribute the agreed model weights.

The next milestone is a separately validated player-to-team impact method with dated official lineup/news comparisons and explicit uncertainty. Until that work is complete, this is diagnostic evidence only.

## Machine-readable output

`data/verification/layer8_availability_timeline_2026-11-30.json`

## Offline implementation

`src/openfooty/layer8_availability_timeline.py`

The builder computes a deterministic, name-free player timeline from an extracted snapshot directory and makes zero network requests.
