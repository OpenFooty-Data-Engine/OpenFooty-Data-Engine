# Layer 8 — adjacent DataSportsAPI squad snapshot comparison

**Status: PARTIAL.** This audit compares two already-retained snapshots. It does not establish official availability or a player-impact score.

## Source integrity and timing

| Snapshot | Workflow run | Artifact | Retrieval time (UTC) | ZIP SHA-256 |
|---|---:|---:|---|---|
| Older | 45955383797 | 15179070900 | 27 Nov 2026 06:59:31 | `b549c4b19057f14c448191afc6ebe2601925cc24ad463862e037b1efc335e80b` |
| Newer | 46109721054 | 15248712565 | 28 Nov 2026 04:55:23 | `38e4c9434c7335416e74e986b0fad2eeb35435de8c8627f23fe9cd704e5b4790` |

The snapshots are 21.931 hours apart. All 14/14 raw squad response hashes in each artifact verify against their manifests (28/28 total). The same 14 provider team IDs appear in both snapshots.

## Adjacent snapshot changes

| Measure | 27 Nov | 28 Nov |
|---|---:|---:|
| Player records | 403 | 404 |
| Injury objects | 34 | 33 |
| Players with no injury object | 369 | 371 |
| Injury status `out` | 29 | 29 |
| Injury status `dayToDay` | 5 | 4 |
| Suspension entries | 1 | 0 |
| Squad rows captured before linked kickoff | 12/14 | 6/14 |
| Squad rows captured at/after linked kickoff | 2/14 | 8/14 |

Across 403 matched player records:
- 18 injury objects changed: two added, three cleared and 13 updated.
- One suspension record changed.
- One player record was added and none removed.

The latest injury `updatedAt` timestamps are not missing, invalid or future-dated in either sample. However, freshness remains a material limitation: 17 older-snapshot updates were over seven days old (six over 14 days; three over 30 days); the newer snapshot had 16 over seven days (11 over 14 days; three over 30 days).

## Timing and evidence interpretation

The newer snapshot was retrieved after kickoff for eight of its 14 linked fixtures. Those eight squad rows cannot be treated as pre-kickoff evidence for those fixtures. Only six were captured before their linked kickoff. The older snapshot had 12 pre-kickoff rows and two at/after kickoff.

A provider injury or suspension object changing between snapshots is evidence of a feed-state transition, not independent confirmation that a player was available, unavailable, selected or likely to play. No injury object remains UNKNOWN/NOT_REPORTED, not AVAILABLE. Expected-return dates are not clearance confirmations.

The sample is one club per competition, not complete coverage of the 14 competitions or their squads. No player names, player IDs or free-text injury descriptions are included in the committed audit.

## Reproduction

```bash
python scripts/compare_datasportsapi_squad_snapshots.py \
  datasportsapi-standings-squads-2026-11-27.zip \
  datasportsapi-squad-snapshot-46109721054.zip \
  --output diagnostics/datasportsapi_squad_adjacent_snapshot_comparison.json
```

The script verifies each raw squad hash, checks chronological snapshot order, compares player identity sets and injury/suspension objects, evaluates injury timestamp quality, and separates pre-kickoff from at/after-kickoff squad captures. Output is aggregate-only.

## Decision

- Layer 8 remains **PARTIAL**.
- No availability or team-impact score is calculated.
- No canonical ingestion, feature activation, training, prediction or model-weight change occurred.
- Raw provider observations were not modified.

Machine-readable comparison: `data/verification/datasportsapi_squad_adjacent_snapshot_comparison_2026-11-28.json`.
