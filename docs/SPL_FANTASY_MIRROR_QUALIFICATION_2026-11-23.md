# Saudi Pro League public fixture mirror — qualification and quarantine decision

**Review date:** 23 November 2026  
**Decision:** enable fixtures-only private quarantine collection under the project-owner public-accessibility rule. This is not an official league API and is not model-ready.

## Source and scope

- Repository: https://github.com/TopMarx/spl
- Fixture file: https://raw.githubusercontent.com/TopMarx/spl/main/data/2026/csv/fixtures.csv
- Manifest: https://raw.githubusercontent.com/TopMarx/spl/main/latest/fetch-manifest.json
- The README says fixtures are fetched from the official Fantasy SPL API. MIT covers code only; the repository's data notice says the underlying data belongs to the league and data providers.
- Only the public fixtures CSV and fetch manifest are collected. Player histories, player profiles, managers, picks and mini-leagues are explicitly out of scope.

## Measured 23 November snapshot

| Measure | Result |
|---|---:|
| Fixture rows | 306 |
| Future-dated candidates after 23 Nov | 201 |
| Rows marked finished | 104 |
| Rows marked not finished | 202 |
| Missing kickoff timestamps | 0 |
| Missing team IDs | 0 |
| Duplicate fixture IDs | 0 |
| Duplicate ordered team/kickoff keys | 0 |

The manifest reports season 2026, current gameweek 13, 76/76 player records fetched, no failed player IDs, and last run at 2026-11-21 02:34:22 UTC. The 76 count is a player-fetch count, not the fixture row count.

## Official schedule check

The nine upcoming fixtures dated 26–28 November were checked against the official revised SPL calendar PDF. Ordered pairings and kickoff instants matched **9/9**. Fantasy `fixture_id` values are not official SPL match numbers; preserve them only as source-native IDs. The CSV has no venue field.

Official schedule: https://images.spl.com.sa/image/private/fl_attachment/prd/m54jmnwpd2embhoz8bvb.pdf

## Implementation boundary

- A source-gated adapter retrieves only the two allowlisted public files.
- Raw CSV and manifest bytes are retained with SHA-256 hashes in a private 30-day GitHub Actions artifact.
- Daily capture is scheduled at 05:50 UTC.
- No direct Fantasy SPL API calls or player-data collection.
- `finished=false` remains status `unknown`; it is not interpreted as scheduled, live, postponed or cancelled.
- Future-dated rows are candidates, not confirmed scheduled fixtures until reconciled.
- No canonical ingestion, redistribution, analytics, training or prediction.

## Remaining qualification

1. Inspect the first scheduled artifact and verify both raw payload hashes.
2. Compare every captured future fixture with the latest official revised schedule.
3. Monitor manifest/file freshness and changes across repeated snapshots.
4. Keep the source quarantine-only until provenance, lifecycle semantics and repeated-capture reliability are demonstrated.

Evidence: `diagnostics/spl_fantasy_mirror_qualification_2026-11-23.json`.
