# 11footy qualification controls

Status: qualification design only; no 11footy records are approved for ingestion, training, or prediction.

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

## 6. Maintainer clarification questions

Request a table-by-table rights and provenance schedule identifying:

- Original provider/publisher and endpoint or collection method for each data layer.
- Whether each layer is first-party, licensed, compiled, derived, corrected, or manually curated.
- The legal basis on which 11footy may redistribute each upstream layer under CC BY-NC 4.0.
- Whether match reports, live feeds, player/lineup records, player absences, shot coordinates, xG, and corrections have different terms or restrictions.
- Any restrictions that apply specifically to raw/derived redistribution, public release, or commercial republication. Private model training, feature extraction, evaluation and prediction are permitted by the OpenFooty project-owner policy once the Model Data Readiness Gate passes.
- Any takedown, retention, privacy, territorial, or downstream redistribution restrictions.
- The actual release cadence and evidence of at least one later release, including correction/update history.

Do not treat silence or a general statement that the dataset is CC BY-NC as resolution of upstream rights.

## 7. Current evidence snapshot

As of 2026-11-18, after retrieval run #3:

- Repository documentation, licence text, schema, and Vesta data-format documentation have been inspected.
- Release `11footy-2026-11-10` was downloaded twice by GitHub Actions. Latest run: [44360660655](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44360660655), artifact 14453619765.
- The original EPL archive is 33,832,010 bytes. Its SHA-256, `1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f`, matches both GitHub release metadata and the publisher SHA256SUMS entry.
- The detached OpenSSH signature passes `ssh-keygen -Y check-novalidate` for namespace `11footy-dataset`. Embedded Ed25519 fingerprint: `SHA256:EVCaZvE/5gajykcbJc24NjdMRNi7N260ZDODL5549mA`. This proves signature mathematics only; the signer remains unauthenticated.
- ZIP CRC, CSV structure, 9,880 match rows, 26 seasons, 25 tested foreign-key relationships, duplicate natural-key checks, and basic played-score/winner consistency checks passed. The detailed counts and limitations are in `diagnostics/11footy_release_audit_2026-11-18.json`.
- The 2026/27 EPL slice contains 380 fixtures: 100 played and 280 scheduled. No prediction or training use is permitted.
- Upstream provenance and redistribution authority remain unresolved. Private model training/evaluation/prediction are permitted by OpenFooty's 24 November project policy, but no 11footy records are model-ready until the signer/integrity, lineage, freshness and independent reconciliation gates pass. The public Studio page says some upstream sources do not permit resale/redistribution; this requires table/layer-specific clarification only if OpenFooty plans to redistribute or publicly release those records.
- A subsequent independently inspected release has not been established. Freshness and repeatability remain unverified.

This snapshot supersedes the earlier statement that no release bytes or structural audit were available. It does not close the signer, rights, stratified reconciliation, or subsequent-release gates. Do not upgrade qualification based on retrieval, checksums, or structural integrity alone.
