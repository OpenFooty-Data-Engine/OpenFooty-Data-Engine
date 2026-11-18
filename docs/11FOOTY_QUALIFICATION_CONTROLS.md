# 11footy qualification controls

Status: qualification design only; no 11footy records are approved for ingestion, training, or prediction.

## 1. Qualification boundary

The 11footy dataset is a non-commercial research candidate under its published CC BY-NC 4.0 notice. That notice is not treated as proof that the publisher can sublicense every upstream record or personal-data element. Qualification is assessed separately for each data layer and intended use.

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

If integrity and rights gates eventually permit a bounded inspection, begin with a single competition asset and exclude personal-data-heavy tables from the first pass.

Do not stage or expose `players`, `player_absences`, birth dates, current-club histories, or other personal-data fields in the initial trial. Player/absence data requires a separate documented necessity, privacy, provenance, and rights assessment.

No production ingestion, canonical promotion, training, or prediction use is permitted by this design document.

## 5. Required acceptance gates

1. Acquire the exact release assets and record immutable release/asset metadata.
2. Authenticate the detached signature against a signing-key fingerprint obtained independently of the release bundle.
3. Recompute the downloaded asset SHA-256 and compare it with the authenticated manifest; retain the verification transcript.
4. Inspect actual schemas, row counts, nulls, duplicates, keys, relationships, status semantics, score/event consistency, and date ranges.
5. Obtain layer-by-layer upstream lineage and collection-method documentation.
6. Obtain written clarification of redistribution authority and intended-use permissions for non-commercial research, model training, evaluation, and publication of derived predictions.
7. Reconcile stratified samples of fixtures, scores, statistics, lineups, events, and xG against independently accessible sources whose access and reuse terms permit the comparison.
8. Verify ongoing freshness using a subsequent independently inspected release and compare corrections/changed records.

A gate passes only with retained evidence. Documentation inspection, publisher claims, a valid checksum, or a successful parser test cannot substitute for the other gates.

## 6. Maintainer clarification questions

Request a table-by-table rights and provenance schedule identifying:

- Original provider/publisher and endpoint or collection method for each data layer.
- Whether each layer is first-party, licensed, compiled, derived, corrected, or manually curated.
- The legal basis on which 11footy may redistribute each upstream layer under CC BY-NC 4.0.
- Whether match reports, live feeds, player/lineup records, player absences, shot coordinates, xG, and corrections have different terms or restrictions.
- Whether non-commercial model training, feature extraction, evaluation, and publication of derived probabilities/predictions are permitted, and any attribution or share-alike obligations.
- Any takedown, retention, privacy, territorial, or downstream redistribution restrictions.
- The actual release cadence and evidence of at least one later release, including correction/update history.

Do not treat silence or a general statement that the dataset is CC BY-NC as resolution of upstream rights.

## 7. Current evidence snapshot

As of 2026-11-18:

- Repository documentation, licence text, schema, and Vesta data-format documentation have been inspected.
- The publisher's current default-branch `SHA256SUMS` contains the EPL CSV ZIP digest previously recorded in OpenFooty Issue #139. This is a manifest consistency check only.
- The exact release binary and detached signature have not been downloaded or verified in this execution environment.
- Actual data-quality inspection and independent record reconciliation have not started.
- Upstream provenance, redistribution authority, and model-training permission remain unresolved.
- Only one public release was identified in the reviewed release listing; ongoing freshness is not established.

This snapshot must be updated when new evidence is obtained. Do not upgrade a gate based on assumptions.
