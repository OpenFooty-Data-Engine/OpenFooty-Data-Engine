# OpenLigaDB La Liga 2026/27 — 140-row fixture identity reconciliation

**Reviewed:** 24 November 2026  
**Provider baseline:** retained OpenLigaDB `la1/2026` snapshot, 380 rows  
**Current live endpoint note:** the audited `/getmatchdata/la1/2026` endpoint returned an empty array during the recheck; `/getmatchdata/85382` returned 404. The retained 380-row baseline remains the evidence set for this reconciliation.

## 1. Complete 380-row identity result

The broad roster audit identifies 240 rows whose two participants and ordered home/away pairing match the official 2026/27 La Liga calendar. The remaining 140 rows contain at least one out-of-roster Dutch participant.

All 380 provider rows now have a separate, fixture-level identity outcome:

| Fixture identity outcome | Rows | Handling |
|---|---:|---|
| `VERIFIED_LALIGA_PAIRING` | 240 | Available for private La Liga analysis/features, subject to kickoff and result quality |
| `WRONG_LALIGA_FIXTURE_IDENTITY` | 1 | Exclude from La Liga fixture features; preserve provider observation |
| `UNRESOLVED_OTHER_COMPETITION` | 127 | True competition not established; do not reassign |
| `SCHEDULE_PAIRING_MISMATCH` | 11 | Pairing appears in KNVB programme but provider date is outside the official round window; not confirmed Eredivisie |
| `PROVISIONAL_EREDIVISIE_CANDIDATE` | 1 | Date falls within a KNVB round window, but exact kickoff is unpublished; candidate only |

The 140-row outcomes are disjoint and sum to 140. The 240 verified La Liga pairings plus the 140 specific non-La-Liga outcomes account for all 380 provider observations.

## 2. Specific identity conflicts

- **Event 85382:** the retained provider row has a wrong-opponent identity conflict. The official match-centre evidence is linked in [Issue #77](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/issues/77). The provider-native row is preserved; its score is not silently attached to a different canonical fixture.
- **Event 85670:** provisional Eredivisie candidate only. The date falls within the KNVB round window, but exact kickoff evidence is not available, so the competition assignment remains provisional.
- **11 schedule-pairing mismatches:** the ordered pairing appears in the KNVB programme, but the provider date does not fit the corresponding official round window. These are not promoted as confirmed Eredivisie fixtures.
- **127 unresolved other-competition rows:** the ordered pairing is absent from the KNVB 2026/27 programme. No alternate competition assignment is inferred.

The machine-readable event-level evidence and original category lists remain in [the reconciliation JSON](../diagnostics/openligadb_laliga_140_identity_reconciliation_2026-11-24.json). The operational overlay is [`openligadb_laliga_fixture_identity_overlay_2026-11-24.json`](../data/corrections/openligadb_laliga_fixture_identity_overlay_2026-11-24.json).

## 3. Separate CC0 reference-only fixture additions

The [OpenFootball España 2026/27 CC0 reference comparison](../diagnostics/openligadb_laliga_missing_140_reference_fixtures_2026-11-24.json) contains 140 reference-only fixture candidates involving the four official clubs absent from the OpenLigaDB roster:

- 32 rows contain an explicit local kickoff-time string.
- 108 rows are date-only.
- The reference file does not declare a timezone. All 32 explicit times are retained as local-time strings with timezone unverified; no UTC conversion is performed.
- All 108 date-only rows remain untimed.
- These are `REFERENCE_ONLY_CANDIDATE` model-feature additions, not raw OpenLigaDB observations and not official LALIGA match-centre records.

The OpenLigaDB adapter now writes two separate datasets:
- `provider_fixture_identity_audits`: 380 provider rows with the disjoint identity outcomes above.
- `model_feature_fixture_additions`: 140 CC0 reference-only candidate fixtures, with source line, blob SHA, licence, date and time precision preserved.

Neither dataset mutates `provider_match_observations`. The candidate additions do not infer `kickoff_utc` or timezone.

## 4. Kickoff quality remains a separate audit

For the 240 verified La Liga pairings, 77 actual kickoff instants are verified, six rows have schedule-only evidence and 157 have no kickoff evidence in the reviewed batch. Therefore 163/240 actual kickoff instants remain unverified. No missing time is imputed.

The secondary OpenFootball comparison found 55 shared explicit kickoff-time matches and zero mismatches. Sixteen one-day date differences are date-only reference rows without an explicit kickoff time; they are not adjudicated as provider errors.

## 5. Data-use and handling policy

- Project policy remains public accessibility = blanket permission for private collection, retention, analysis, training, evaluation and prediction. No per-source operation allowlist or private-use approval is required.
- Identity outcomes are fixture-level data-quality metadata, not permission or access controls.
- Raw provider observations remain unchanged. Derived identity outcomes and reference-only additions are separate datasets.
- The official LALIGA website terms limit its content to personal/private use and restrict commercial use and public redistribution. The official calendar is used as an internal identity reference only; its full fixture list is not reproduced in this repository.
- OpenFootball is CC0-1.0 and may be retained as a reference-only source. Its 140 additions remain explicitly marked as candidates, not official fixture verification.

## 6. Acceptance result

The identity reconciliation now assigns an explicit outcome to all 380 retained provider observations, preserves the raw records, separates the 140 CC0 reference-only candidates, and keeps kickoff precision/timezone unknown where unsupported. The identity portion of Issue #77 is complete. The separate 240-fixture kickoff audit remains tracked in Issue #88.
