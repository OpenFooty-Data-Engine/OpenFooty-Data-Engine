# FPL availability snapshot — technical audit, 29 November 2026

## Evidence identity

- Workflow run: [#46220171589](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46220171589)
- Artifact: #15293327946 (fpl-availability-collection-46220171589-attempt-1)
- Artifact ZIP SHA-256: 3cf105a77b40c6a76facb044d5efa8bced69697d37f6f91f03553d8ffa016558 (verified after download)
- Snapshot retrieved: 2026-11-29T03:24:03.808005Z
- Payload SHA-256: dbcd5e4ff0a233fde65c5eae5254e61907848b5d9ac51c8c2c46f40e4f317ef2
- Snapshot SHA-256: 3777087769d91a5dbdb145de2663a727627c91f931271bc0f2c5a23c83d4840f
- Parser/schema: fpl-minimal-availability-v1 / fpl-availability-collection-v1
- Four archived snapshots were present in the collector's archive index.

## Collection integrity

| Measure | Result |
|---|---:|
| Teams | 20/20 |
| Player records | 674 |
| Unique player IDs | 674 |
| Collection errors | 0 |
| Future news timestamps | 0 |
| Missing minutes | 0 |
| Missing starts | 0 |
| Overall collection pass | true |

Raw status-code counts: a=478, d=19, i=63, n=1, s=7, u=106. These are provider status codes, not independently verified injury or availability labels.

## Missingness and freshness

| Field / check | Missing or stale |
|---|---:|
| News timestamp | 277/674 |
| Current-round chance | 280/674 |
| Next-round chance | 277/674 |
| Teams whose latest available news timestamp was older than 7 days | 9/20 |

The nine teams with latest available news older than seven days at retrieval were Nottingham Forest (~228 h), Manchester City (~204 h), Aston Villa (~181 h), Chelsea (~179 h), Coventry City (~179 h), Ipswich Town (~178 h), Crystal Palace (~178 h), Arsenal (~176 h), and Newcastle (~176 h). This is the age of each team's latest available news timestamp, not a claim that every player record for that team is stale.

## Adjacent-snapshot changes

The retained adjacent-snapshot audit compares 27 November 23:40:56 UTC with 29 November 03:24:03 UTC:

- 674/674 player IDs matched; zero additions and zero removals.
- 97 records had at least one tracked-field change.
- Field changes: status 8; next-round chance 8; news timestamp 5; minutes 93; starts 66; current-round chance 0; team ID 0; element type 0.
- Status transitions: a -> d 3, a -> s 2, d -> a 2, i -> a 1.
- The majority of field changes concern cumulative minutes and starts. Status changes are feed transitions only; they do not establish injury truth, selection, match fitness or a validated player-impact signal.

## Official comparison boundary

The separately retained Premier League injury-page comparison had 76 published rows versus 63 FPL i statuses. Exact team-count agreement was observed for 8/20 clubs only. This is aggregate comparison; it is not player-level concordance, semantic equivalence or evidence that an FPL i status is a definitive injury label.

## Technical conclusion

**Layer 8 remains partial and is not prediction-ready.** Missing news/chance fields and old team news timestamps remain unknown/stale, not fit or available. No player-impact-to-team-impact aggregation has been validated. The 5% player-availability model component remains inactive.

No canonical ingestion, training, prediction, ledger write, or model-weight change was performed by this audit.
