# E2E Retained Fixture Inventory — 2026-12-06

## Source snapshot

- **Provider:** OpenFootball (openfootball_football_json)
- **Workflow run:** #47475391545
- **Artifact:** #15913916175
- **Downloaded archive SHA-256:** 29fbbc0fe35eea4a8e97ed57b581f8511cb7ae437d334ae2fae9235d7290988c
- **Snapshot created:** 2026-12-05 03:50 UTC
- **File:** processed/fixtures.csv

## Coverage summary

- **Fixture rows:** 2,916
- **Lifecycle counts:** 441 completed; 2,475 unknown
- **Future rows (kickoff_date >= 2026-12-06):** 1,815
- **Future lifecycle:** all 1,815 rows have status=unknown
- **Timezone:** kickoff_timezone is blank for all 2,916 rows
- **Source-native fixture ID:** source_record_id is blank for all 2,916 rows
- **Record hashes:** populated for all 2,916 rows
- **Match statistics:** processed/match_statistics.csv contains 0 rows

## Example future row

Arsenal FC vs Liverpool FC:

- **Generated fixture ID:** openfootball:fixture:b316d5c179cdf848ae97
- **Record hash:** 326b5bc034b0a9842489822521b1588774cef2ae19a669c0239159e8a63f346c
- **Retrieved at:** 2026-12-05T03:50:13Z
- **Local kickoff:** 2027-02-06 15:00
- **Timezone:** blank
- **Lifecycle status:** unknown
- **Source-native fixture ID:** blank

The local kickoff must not be converted to UTC without an evidenced timezone. The generated fixture ID is not a canonical fixture ID.

## Readiness conclusion

This is a single-provider snapshot; a second-source corroboration is **not required** by the fixture admission policy. However, these future OpenFootball rows do not currently provide a scheduled lifecycle state, an exact UTC kickoff, or source-native fixture IDs. The snapshot therefore cannot establish an admissible prediction target on its own. The absence of match-statistics rows also means it cannot supply tactical/statistical feature evidence.

This inventory does not create or approve canonical team links, a canonical fixture ID, predictions, or training data. No values are imputed and no model weights or scoring rules are changed.
