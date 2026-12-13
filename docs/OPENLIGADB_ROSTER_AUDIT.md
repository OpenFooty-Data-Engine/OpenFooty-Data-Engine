# OpenLigaDB La Liga roster and fixture identity audit — 2026/27

## Current finding — 24 November 2026

The OpenLigaDB `la1/2026` payload contains **380 unique match observations and 20 observed club identities**. Reconciliation against the official 2026/27 LALIGA club register and calendar establishes:

- **240/380** provider rows have both participants on the official 20-club roster and their ordered home/away pairing matches the official season calendar.
- **140/380** rows do not match the official La Liga calendar. Every one contains at least one of four Dutch clubs: AFC Ajax, AZ Alkmaar, Excelsior Rotterdam or SC Cambuur.
- Four official La Liga clubs are absent from the provider roster: Athletic Club, Atlético de Madrid, CA Osasuna and FC Barcelona.
- The official calendar therefore contains **140 La Liga fixture pairings absent from this provider snapshot**.
- Racing Santander / R. Racing Club is handled as an explicit alias; no fuzzy matching is used.

The 140 out-of-roster provider event IDs are retained in `data/corrections/openligadb_laliga_fixture_identity_overlay_2026-11-24.json`. Raw OpenLigaDB observations are not deleted or rewritten.

## Fixture-level identity classification

`src/openfooty/roster_validation.py` classifies each observation by its own participants. A competition-wide roster mismatch no longer marks every fixture as held.

| Status | Meaning | Current count |
|---|---|---:|
| `ROSTER_MATCH` | Both participants belong to the official La Liga roster | 240 |
| `OUT_OF_ROSTER_TEAM` | At least one participant is outside the official La Liga roster | 140 |
| `IDENTITY_INCOMPLETE` | One or both participant names are missing | 0 |

The aggregate summary remains `ROSTER_MISMATCH` because four official clubs are missing and four foreign clubs appear. That aggregate status is descriptive data-quality metadata; it is **not** a permission, access, training or prediction authorization gate. The 240 fixture-level identity matches remain available for private analysis and model features subject to field-level validation.

The 140 out-of-roster rows now have disjoint fixture-specific outcomes:

| Fixture identity outcome | Count |
|---|---:|
| `WRONG_LALIGA_FIXTURE_IDENTITY` | 1 (event 85382) |
| `UNRESOLVED_OTHER_COMPETITION` | 127 |
| `SCHEDULE_PAIRING_MISMATCH` | 11 |
| `PROVISIONAL_EREDIVISIE_CANDIDATE` | 1 (event 85670) |

These classifications are separate from the broad `OUT_OF_ROSTER_TEAM` roster status. The 140 event-level outcomes are in `data/corrections/openligadb_laliga_fixture_identity_overlay_2026-11-24.json`; the adapter writes them to `provider_fixture_identity_audits`. It also writes 140 OpenFootball CC0 `REFERENCE_ONLY_CANDIDATE` additions to `model_feature_fixture_additions`: 32 explicit local-time strings with timezone unverified and 108 date-only rows. No UTC time is inferred, and these candidates are not merged into raw provider observations.

The adapter writes the separate `provider_roster_audits.csv` dataset and `openligadb_roster_audit.json` report. The audit retains provider-native IDs, team IDs, source URLs and retrieval metadata.

## Kickoff and result quality

Fixture identity is not the same as kickoff or result verification.

- 77 of the 240 identity-matched fixtures have an actual kickoff instant verified against official match-centre evidence.
- Six additional rows have schedule-only evidence.
- 157 have no kickoff evidence in the audit batch.
- Therefore **163/240 actual kickoff instants remain unverified**. Missing times are not imputed.
- OpenLigaDB result observations remain source observations; result type, score and correction latency require their own validation.

A secondary comparison against the CC0 OpenFootball España 2026/27 file found 240 shared ordered pairings, 140 provider-only pairings and 140 reference-only pairings. The reference contains 87 explicit kickoff times: 55 on shared pairings and 32 on pairings absent from OpenLigaDB. All 55 shared explicit-time comparisons matched; there were zero explicit-time mismatches. The 185 shared rows with date-only reference data include 16 one-day date differences. Because those 16 reference rows have no explicit kickoff time, they are retained as date-only discrepancies, not treated as verified provider errors. OpenFootball is a secondary reference, not ground truth for this fixture identity comparison.

## Source and use notes

- OpenLigaDB observations are retained with source-native provenance. The project policy is public accessibility = blanket permission for private collection, retention, analysis, training, evaluation and prediction. No per-source operation allowlist or private-use approval is required.
- The roster statuses above are data-quality labels only. They do not restrict private use of publicly accessible data.
- The official LALIGA website terms describe its content as for personal/noncommercial use and restrict copying/public redistribution. The official calendar was used for internal fixture-identity verification; this repository does not reproduce the 380-row official schedule. Do not treat the LALIGA page as a commercial or public-redistribution data feed without separate rights.
- The OpenFootball reference is CC0-1.0 and may be retained as a secondary source, with its known limitations preserved.
- No missing kickoff or result value is inferred.

## Regression evidence

The tests construct the documented 380-row provider shape and assert that 240 in-roster fixtures remain `ROSTER_MATCH`, while only the 140 rows containing out-of-roster participants receive `OUT_OF_ROSTER_TEAM`. Adapter tests confirm that all 380 raw provider observations remain stored and that result-verification quality remains separate from roster identity.
