# 11footy qualification controls

Status: private model training, evaluation and prediction are permitted under the blanket public-access policy. The EPL parser is implemented and has run successfully; per-record and per-feature checks determine which observations contribute.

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
| signing_key_fingerprint | Fingerprint and key source; state whether independently authenticated |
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

The first bounded parser handles the single EPL competition asset and reads only matches, teams, competitions and seasons into the normalized snapshot. The original archive is retained intact; personal-data-heavy tables are not emitted into the normalized output.

Do not stage or expose `players`, `player_absences`, birth dates, current-club histories, or other personal-data fields in the initial trial. Player/absence data requires a separate documented necessity, privacy, provenance and data-minimization assessment.

Private model use is permitted by project policy. The parser preserves source-native IDs and raw hashes; record/feature-level quality and leakage checks determine which rows contribute. Lifecycle labels and per-source operation allowlists are not permission gates.

## 5. Required acceptance gates

1. Acquire the exact release assets and record immutable release/asset metadata.
2. Verify the detached signature against the publisher-declared signing key and record the trust level. The signature is mathematically valid against the key pinned in the publisher's Vesta repository; that key's identity is not independently authenticated. Independent identity confirmation is a provenance-confidence improvement, not a separate private-use permission requirement.
3. Recompute the downloaded asset SHA-256 and compare it with the publisher checksum manifest and GitHub release asset digest; retain the verification transcript.
4. Inspect actual schemas, row counts, nulls, duplicates, keys, relationships, status semantics, score/event consistency, and date ranges.
5. Obtain layer-by-layer upstream lineage and collection-method documentation.
6. Document upstream lineage and any separate redistribution/public-release restrictions. Private model training, evaluation and prediction are permitted by the project-owner public-accessibility policy; no separate source-specific rights approval is required for those private model activities.
7. Reconcile stratified samples of fixtures, scores, statistics, lineups, events, and xG against independently accessible sources whose access and reuse terms permit the comparison.
8. Verify ongoing freshness using a subsequent independently inspected release and compare corrections/changed records.

A technical check passes only with retained evidence. Preserve unknown upstream lineage and the single-release freshness limitation; neither is a source-operation permission hold. Exclude only affected records/features from a model run when their specific quality requirements fail.

## 6. Optional provenance and redistribution questions

No maintainer permission request is required for private model use under the project policy. If further upstream provenance or separate redistribution detail is needed later, document:

- Original provider/publisher and endpoint or collection method for each data layer.
- Whether each layer is first-party, licensed, compiled, derived, corrected, or manually curated.
- The legal basis on which 11footy may redistribute each upstream layer under CC BY-NC 4.0.
- Whether match reports, live feeds, player/lineup records, player absences, shot coordinates, xG, and corrections have different terms or restrictions.
- Any restrictions that apply specifically to raw/derived redistribution, public release, or commercial republication. These are separate from blanket private-use permission.
- Any takedown, retention, privacy, territorial, or downstream redistribution restrictions.
- The actual release cadence and evidence of at least one later release, including correction/update history.

Do not treat silence or a general statement that the dataset is CC BY-NC as resolution of upstream rights.

## 7. Current evidence snapshot

As of 2026-11-24, after the one-time public release qualification run:

- Repository documentation, licence text, schema, and Vesta data-format documentation have been inspected.
- Release `11footy-2026-11-10` was downloaded twice by GitHub Actions. Latest run: [44360660655](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44360660655), artifact 14453619765.
- The original EPL archive is 33,832,010 bytes. Its SHA-256, `1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f`, matches both GitHub release metadata and the publisher SHA256SUMS entry.
- The detached OpenSSH signature verifies against the Ed25519 key pinned in the publisher's Vesta repository at commit `ec2ef14b0d74258d786266e26231bbcbca6d5efb`. Fingerprint: `SHA256:EVCaZvE/5gajykcbJc24NjdMRNi7N260ZDODL5549mA`. The key is publisher-declared and its commit is unsigned, so signer identity is not independently authenticated. The reusable workflow records this as `VALID_AGAINST_PUBLISHER_DECLARED_KEY_UNTRUSTED_IDENTITY`.
- ZIP CRC and 26-table CSV structure passed: 9,880 matches across 26 seasons, 45 teams, 596,014 match events, 176,556 shots and 36,076 team-statistics rows. No duplicate match IDs/natural keys, invalid UTC kickoff values, missing critical match fields or orphan match IDs in seven tested relationships were found. Full evidence: `diagnostics/11footy_release_qualification_2026-11-24.json`.
- The parser emits 9,880 match records, 45 teams, one competition and 26 seasons. Duplicate match IDs/natural keys, unknown team IDs, unmapped seasons and played rows missing scores are all zero. It preserves source-native match IDs, UTC kickoff, status, archive SHA-256 and per-row hashes; it does not emit `player_absences`.
- The 2026/27 EPL slice contains 380 fixtures: 100 played and 280 scheduled. All 380 ordered pairings match the OpenLigaDB EPL season; 100/100 played kickoff instants match and 99/100 played scores match. The score difference is Bournemouth 2-2 Brentford in 11footy versus 2-1 in OpenLigaDB; the official Premier League match page reports 2-2. Eleven upcoming fixtures in the 23–29 November sample matched the official Premier League list 11/11. Twenty-one future kickoff instants differ from OpenLigaDB.
- In the parser run at 2026-11-24 00:47:47 UTC, 270 scheduled rows had future kickoffs, ten scheduled rows were already past-dated, and zero rows were marked prediction-ready. Reconcile future fixture rows individually before prediction.
- Upstream row-level lineage remains unknown and only one public release is evidenced. Preserve these facts as provenance/freshness limitations; they do not revoke blanket private-use permission. Public redistribution remains separate.
- A subsequent independently inspected release has not been established. Freshness and repeatability remain unverified.

This snapshot supersedes the earlier statement that no release bytes or structural audit were available. Private-use permission and model training/prediction configuration are enabled by project policy; source-level flags are descriptive, not permission gates. The parser is implemented and its workflow run succeeded. The publisher-pinned signature key's identity, upstream row-level lineage and repeat-release cadence remain unknown. All scheduled rows are marked for review; no future row is currently marked prediction-ready. No model training or prediction run, model-weight change or canonical promotion was performed by the qualification workflow.
