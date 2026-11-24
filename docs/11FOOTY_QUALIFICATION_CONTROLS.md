# 11footy qualification controls

Status: TECHNICAL_TEST_ONLY; no 11footy records are approved for canonical ingestion, model training or prediction. Public accessibility grants private model-use permission under OpenFooty's project policy, but the dataset has not passed its data-readiness gates.

## 1. Qualification boundary

The 11footy dataset is a non-commercial research candidate under its published CC BY-NC 4.0 notice. That notice is not treated as proof that the publisher can sublicense every upstream record or personal-data element. Under the 24 November 2026 project-owner policy, public accessibility permits private model training, evaluation and prediction; the remaining qualification gates here concern integrity, provenance, data quality, privacy and any separate redistribution/public-release activity.

The Vesta data format does not carry provider names, and its IDs are publisher-owned. OpenFooty must therefore preserve a provenance envelope outside the Vesta schema and must not infer upstream identities.

## 2. OpenFooty provenance envelope

Attach the following envelope to every staged file and, where feasible, every source-native record:

| Field | Requirement |
|---|---|
| source_name | `11footy` |
| source_repository | Exact publisher repository URL |
| dataset_id | Exact dataset identifier from `format_version` |
| release_tag | Exact immutable release tag |
| release_id | GitHub release ID, when available |
| asset_name | Exact downloaded asset filename |
| asset_url | Exact release asset URL |
| asset_sha256 | SHA-256 computed from downloaded bytes |
| manifest_name | Exact checksum manifest filename |
| manifest_sha256 | SHA-256 computed from manifest bytes |
| signature_name | Exact detached-signature filename |
| signature_verified | Boolean; true only after cryptographic verification |
| signing_key_fingerprint | Independently authenticated fingerprint |
| original_table | Publisher table name |
| original_record_id | Publisher-native primary/record identifier |
| source_layer | Original `layer` value, where present |
| source_attribution | Required attribution text and source link |
| licence_id | Exact licence identifier and version |
| retrieved_at_utc | ISO-8601 UTC retrieval timestamp |
| parser_version | OpenFooty parser version/commit |
| transform_version | OpenFooty transformation version/commit |
| raw_record_sha256 | Hash of canonicalized original record bytes, with canonicalization documented |
| verification_status | `UNVERIFIED`, `VERIFIED`, `CONFLICT`, `HELD`, `FAILED`, or `STALE` |
| evidence_refs | Links/IDs for independent reconciliation evidence |
| restrictions | Layer-specific use, privacy, retention and redistribution restrictions |

Do not silently drop fields when a value is unknown. Record them as unknown/unresolved and hold the record where the missing value is material to qualification.

## 3. Preserve publisher-native measurement layers

Do not merge these into a single undifferentiated feature:

- Team statistics: `report` and `feed`.
- Match events: `summary`, `play_by_play`, and `correction`.
- Shots: `tracked` and `commentary`.

Store the original layer value and publisher record unchanged. Any OpenFooty-selected default or derived value must be a separately named transformation with a reproducible rule and lineage back to all contributing records.

Treat 11footy's xG as a third-party model output, not verified ground truth. Keep it in a separate feature namespace, preserve its model/source label, and evaluate it independently before any research use.

## 4. Initial quarantine scope

If integrity, provenance and data-quality gates permit a bounded inspection, begin with a single competition asset and exclude personal-data-heavy tables from the first pass.

Do not stage or expose `players`, `player_absences`, birth dates, current-club histories, or other personal-data fields in the initial trial. Player/absence data requires a separate documented necessity, privacy, provenance, and rights assessment.

No production ingestion or canonical promotion is permitted by this design document. Private model use is permitted by project policy after the Model Data Readiness Gate passes and the per-source training/prediction operations are enabled.

## 5. Required acceptance gates

1. Acquire the exact release assets and record immutable release/asset metadata.
2. Authenticate the detached signature against a signing-key fingerprint obtained independently of the release bundle.
3. Recompute the downloaded asset SHA-256 and compare it with the authenticated manifest; retain the verification transcript.
4. Inspect actual schemas, row counts, nulls, duplicates, keys, relationships, status semantics, score/event consistency, and date ranges.
5. Obtain layer-by-layer upstream lineage and collection-method documentation.
6. Document upstream lineage and any separate redistribution/public-release restrictions. Private model training, evaluation and prediction are permitted by the project-owner public-accessibility policy; no separate source-specific rights approval is required for those private model activities.
7. Reconcile stratified samples of fixtures, scores, statistics, lineups, events, and xG against independently accessible sources whose access and reuse terms permit the comparison.
8. Verify ongoing freshness using a subsequent independently inspected release and compare corrections/changed records.

A gate passes only with retained evidence. Documentation inspection, publisher claims, a valid checksum, or a successful parser test cannot substitute for the other gates.

## 6. Outstanding public documentation questions (no outreach sent)

Request a table-by-table rights and provenance schedule identifying:

- Original provider/publisher and endpoint or collection method for each data layer.
- Whether each layer is first-party, licensed, compiled, derived, corrected, or manually curated.
- The legal basis on which 11footy may redistribute each upstream layer under CC BY-NC 4.0.
- Whether match reports, live feeds, player/lineup records, player absences, shot coordinates, xG, and corrections have different terms or restrictions.
- Any restrictions that apply specifically to raw/derived redistribution, public release, or commercial republication. Private model training, feature extraction, evaluation and prediction are permitted by the OpenFooty project-owner policy once the Model Data Readiness Gate passes.
- Any takedown, retention, privacy, territorial, or downstream redistribution restrictions.
- The actual release cadence and evidence of at least one later release, including correction/update history.

Do not treat silence or a general statement that the dataset is CC BY-NC as proof of upstream lineage or redistribution authority. No maintainer outreach has been sent.

## 7. Current evidence snapshot — 24 November 2026

### Release retrieval and integrity

- Exact release: `11footy-2026-11-10`, release ID `441080565`, published 2026-11-11.
- Read-only qualification workflow: [run #45294374327](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45294374327); evidence artifact ID `14876041144`, 35,438,212 bytes, SHA-256 `3f133348c72876e98f7ac5766a6a5c0fed5717b36088b9493799d9ec6603f2a2`, 30-day retention.
- EPL CSV ZIP: 33,832,010 bytes; SHA-256 `1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f`. It matches the publisher `SHA256SUMS` entry and GitHub release asset digest.
- Player reference ZIP: 1,588,098 bytes; SHA-256 `0dc2de647cf946216189c7e6e0e00d17fa025a0b93b4806d60f185df79028e68`; also matches the publisher manifest and GitHub release asset digest.
- `SHA256SUMS`: SHA-256 `ff739474c97fbe334826049ad8a0ca71e9f2f7ccbd5c5386fcff0460f933aac6`; the release asset is byte-identical to the tag's committed manifest.
- `SHA256SUMS.sig`: SHA-256 `36a1085585bc1ed5154e0dc131f2a088d2dd06394aaea6d25ec94f43dbed1548`.
- Both ZIP archives pass CRC/integrity tests. The EPL ZIP and player ZIP entries pass `sha256sum -c` against the publisher manifest.

### Signature — cryptographically valid, identity not independently authenticated

The detached OpenSSH signature verifies for namespace/principal `11footy-dataset` against the publisher-declared Ed25519 key with fingerprint `SHA256:EVCaZvE/5gajykcbJc24NjdMRNi7N260ZDODL5549mA`.

The key is published in `fm-devlab/11footy/config/vesta/dataset-signers` at commit `ec2ef14b0d74258d786266e26231bbcbca6d5efb`. GitHub reports that commit as unsigned, and the key is controlled by the same publisher identity. Therefore signature mathematics passes, but **independent signer identity authentication remains open**. The dataset tag commit is also unsigned.

### Manifest coverage

- The release has 41 uploaded assets; the signed `SHA256SUMS` manifest has 54 entries, including uncompressed database entries.
- Of the 39 release assets other than `SHA256SUMS` and `SHA256SUMS.sig`, 37 have matching manifest entries and GitHub asset digests.
- Two uploaded assets are absent from the manifest: `track-record.csv.gz` and `track-record.db`. This is a manifest coverage defect, not evidence of tampering.
- Only one public release is listed. No second release is available to establish cadence or reproducible freshness.

### EPL structural and relational audit

- 26 CSV tables; 9,880 match rows across 26 seasons (2001/02–2026/27), exactly 380 rows per season.
- 9,600 played matches and 280 scheduled fixtures; match date range 2001-08-18 to 2027-05-30.
- 45 teams, 61 venues and 189 referee records.
- 596,014 match events; 176,556 shots; 344,270 match-player rows; 337,475 player-match-stat rows; 36,076 team-stat rows; 19,200 team-sheet rows; 15,531 officials; 29 penalty-shootout rows; 323 absence rows.
- Match IDs and natural fixture keys are unique; no missing critical match fields; no invalid/non-UTC kickoff values.
- No orphan match IDs were found in match events, shots, match players, team statistics, team sheets, officials or penalty shootouts.
- The separate player archive has 89,128 unique player IDs, no duplicate IDs or missing names; all 344,270 match-player player IDs resolve.
- A 12-match sample spanning six seasons matched independent home/away pairings, dates and final scores (12/12). This is a bounded sample, not full-season reconciliation.
- One recent lineup check (Arsenal–Leeds, 10 October 2026) matched 11/11 starters for each side and the recorded formations against the independent Sky Sports team sheet.

### Data-quality limitations relevant to the model

- **xG:** 58,150 of 176,556 shot rows (32.9%) have no xG; 35,279 (20.0%) lack shot coordinates. The publisher says xG is generated by its own model, but the VDF format does not identify the model version or upstream input. In the Arsenal–Leeds sample, 11footy shot-xG totals were 1.788/0.520 while an independent match-stat page reported 2.66/0.74. This is a provider-model discrepancy; do not treat either value as universal ground truth.
- **Team statistics:** `report` has 19,200 rows and no possession/pass fields; `feed` has 16,876 rows and includes those fields. The feed layer is absent for 1,162 played matches. The two layers must remain separate. In the Arsenal–Leeds sample, corners were 2/4 in `report` and 3/4 in `feed`; the independent match-stat page reported 3/4.
- **Lineups:** 362 of 19,200 team-sheet rows do not report exactly 11 starters; 40 starter counts differ from `match_players`; 53 bench counts differ; 5,684 formation values are missing.
- **Events/shots:** match-event player IDs are missing in 96,512/596,014 rows (16.2%), team IDs in 73,022 (12.3%), and minutes in 22,542 (3.8%). Shot player IDs are missing in 1,691/176,556 rows (1.0%).
- **Player availability:** all 323 absence rows are `kind=unknown` and `certainty=inferred`; all have `sources_count=1`; none has `expected_until`. Their basis is `sheets` (277) or `roster` (46). This is not a verified injury/return-date feed and must not drive the model's player-availability feature.
- **Freshness:** `format_version.csv` says `built_at=2026-11-10T12:21:18Z`, about 13.49 days before artifact retrieval. The single-release history prevents repeatability/freshness qualification.
- **Upstream lineage:** VDF 1 explicitly says provider names are not included. The README does not identify the original publishers/endpoints for every report/feed/event/shot/absence layer.

### Licence and intended use

The publisher declares CC BY-NC 4.0. OpenFooty's internal public-accessibility policy permits private model use after the data-readiness gate, but this publisher licence is non-commercial. Do not treat the dataset as cleared for a monetized product or public redistribution.

### Current qualification decision

**Keep 11footy at `TECHNICAL_TEST_ONLY`.** The downloaded EPL and player archives pass hash/ZIP checks and the bounded structural audit, but the source is not model-ready because signer identity, manifest completeness, upstream lineage, later-release freshness and material feature-quality limitations remain unresolved. No canonical ingestion, training or prediction has occurred; both model-readiness flags remain false.

Evidence report: `diagnostics/11footy_release_audit_2026-11-24.md` and `diagnostics/11footy_release_audit_2026-11-24.json`.
