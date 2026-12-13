# Layer 8 — DataSportsAPI adjacent squad snapshot audit (28 November 2026)

## Snapshot provenance

- Older collection: [workflow run 45955383797](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45955383797), artifact `15179070900`, SHA-256 `b549c4b19057f14c448191afc6ebe2601925cc24ad463862e037b1efc335e80b`, retrieved 2026-11-27 06:59:31 UTC.
- Newer collection: [workflow run 46109721054](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46109721054), artifact `15248712565`, SHA-256 `38e4c9434c7335416e74e986b0fad2eeb35435de8c8627f23fe9cd704e5b4790`, retrieved 2026-11-28 04:55:23 UTC.
- Both snapshots sampled the same 14 teams; all 14 team records matched.

## Adjacent-snapshot results

| Measure | 27 Nov | 28 Nov |
|---|---:|---:|
| Sampled teams | 14 | 14 |
| Player records | 403 | 404 |
| Players with injury listed | 34 | 33 |
| Suspension entries | 1 | 0 |

- 403 player records matched across snapshots; one player record was added and none removed.
- 18 matched players had an injury-record change: 13 remained listed with some field change, three changed from listed to no injury object, and two changed from no injury object to listed.
- Injury status transitions included one `out → dayToDay` change.
- One matched player's suspension record changed; total suspension entries went from one to zero.
- The latest snapshot's 33 injury records all had `updatedAt` and `expectedReturn` values. No future-dated `updatedAt` values or expected-return dates before the snapshot were observed.
- Injury `updatedAt` age: 17 up to 7 days, five 8–14 days, eight 15–30 days, and three over 30 days.

## Team-level movements

- Aberdeen: listed injury count 5 → 7.
- 1. FC Heidenheim: squad size 26 → 27.
- Borussia Mönchengladbach: listed injury count 6 → 5.
- Corendon Alanyaspor: listed injury count 2 → 0; suspension entries 1 → 0.

## Interpretation and safeguards

These are changes in DataSportsAPI observations, not verified injury/suspension truth or guarantees of availability. A missing injury object does not establish fitness, and an empty suspension list does not establish that no suspension exists outside provider coverage. Timestamp age and expected-return dates are source metadata, not medical clearance or match availability.

The audit emits aggregate counts only; player IDs, names and free-text injury descriptions are not emitted. The sample covers selected teams from the evidence-only alias register, not full competition squads. No canonical ingestion, player-impact scoring, training or prediction use is enabled.
