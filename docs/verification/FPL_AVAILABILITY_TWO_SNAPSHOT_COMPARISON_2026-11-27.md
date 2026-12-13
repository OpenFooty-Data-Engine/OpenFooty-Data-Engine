# FPL two-snapshot availability change audit — 27 November 2026

## Result

Two already-retained official FPL bootstrap snapshots, retrieved **24 hours and 3 minutes apart**, were compared offline.

| Measure | 25 Nov snapshot | 26 Nov snapshot |
|---|---:|---:|
| Teams | 20 | 20 |
| Player records | 674 | 674 |
| Matched player records | — | 674 |
| Missing news timestamps | 283 | 283 |
| News timestamps present | 391 | 391 |
| Validation errors | 0 | 0 |
| Future-dated news timestamps | 0 | 0 |

No player records were added or removed.

## Observed changes

- **6 of 674** matched player records had at least one tracked field change.
- Status code changed for six records: `a → d` (3), `d → a` (2), `d → i` (1).
- Next-round chance code changed for six records: `100 → 75` (3), `75 → 100` (2), `75 → 0` (1).
- The `news_added` timestamp changed for three records.
- This-round chance, season minutes, starts, team assignment and position type did not change.

These are source-code transitions, not verified match availability or guarantees. No player identities or names are included in this aggregate report.

## Provenance

- Older snapshot: `2026-11-25T23:39:02.706670Z`; payload SHA-256 `bf6d861b8d515d71369ede9a8f62e7c778ae72d6dabaf3a7769c003126e5b9f0`; snapshot SHA-256 `41d8de905a0c731ebda91efb1bfd43d9edfcb404c75ca84a60ed3ad008ca4d6b`.
- Newer snapshot: `2026-11-26T23:42:40.265763Z`; payload SHA-256 `055044fab0e2845299069ee672b301e76bd16feaae5c524940a231f880735550`; snapshot SHA-256 `9e6d2dcca5315914489577eecedcbbf2bbdae52f703a530fd8233ab9a153db5a`.

Both snapshots are retained on the private `fpl-availability-archive` branch. The reusable comparison script verifies each snapshot against its archive-index metadata and snapshot digest before comparing.

## Decision

This advances Layer 8 from a single-snapshot view to a prospective two-snapshot change observation. It does **not** establish an injury truth label, player importance, expected minutes, team impact or prediction-ready availability feature. The 283 missing news timestamps remain missing; absence of a timestamp is not availability evidence.

The next natural FPL snapshot is due 28 November at 02:00 EAT. The new workflow step will compare the latest two verified snapshots automatically without making additional source requests. Official pre-kickoff corroboration and a longer repeated history remain open.
