# 11footy qualification controls

Status: **private model use enabled for the validated England Premier League slice** under the 24 November 2026 public-accessibility blanket-permission policy. Source lifecycle labels do not block private use. Public/commercial redistribution remains separate.

## 1. Qualification boundary

The 11footy dataset is publicly accessible under its published CC BY-NC 4.0 notice. Under OpenFooty's 24 November 2026 project-owner policy, public accessibility grants blanket permission for private collection, analysis, training, evaluation and prediction; HELD/REJECTED/TECHNICAL_TEST_ONLY labels and source-specific operation lists are not permission blockers. The CC BY-NC 4.0 notice remains a non-commercial restriction on the publisher's dataset; do not use it in a commercial product or publicly redistribute the data without an applicable separate licence. Data provenance, data quality, privacy and freshness remain recorded as evidence/limitations, not blanket source holds.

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

## 4. Initial private-use scope

The validated England Premier League archive is available for private model training, evaluation and prediction. The selected asset contains 9,880 matches across 26 seasons, including 380 matches for 2026/27 (100 played and 280 marked scheduled).

For the initial model feature set:
- Use played match results and team-level statistics/standings after preserving their source-native provenance.
- Preserve team-statistics `report` and `feed` layers separately; do not sum them.
- Preserve event `summary` and `play_by_play` layers separately; avoid double-counting.
- Preserve shot `tracked` and `commentary` layers separately; treat 11footy's xG as a third-party model output, not ground truth.
- Exclude `player_absences` and other personal-data-heavy player tables from the initial feature set. Player-level availability can be added only after a separate necessity/privacy review.
- Keep missing fields NULL/unknown; do not impute them as zero.
- Use future fixtures only when the selected row's kickoff and lifecycle are validated against a current fixture source. Nine 2026/27 rows are marked scheduled but already past-dated as of 23 November, and 21 future kickoff instants differ from OpenLigaDB.

Private model use is enabled. Canonical storage/production promotion and fixture discovery are separate engineering choices; no lifecycle status is a permission hold.

## 5. Qualification evidence and remaining limitations

### Passed for the bounded EPL private-use slice

1. Exact release assets downloaded: `england.premier-league.csv.zip`, `SHA256SUMS`, and `SHA256SUMS.sig`.
2. The EPL ZIP is 33,832,010 bytes. Its SHA-256 `1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f` matches both the publisher checksum manifest and GitHub release metadata.
3. ZIP CRC passed. The archive contains 26 CSV tables. The bounded audit found 9,880 matches, 26 seasons, 45 teams, 61 venues, 596,014 match events, 176,556 shots, and 36,076 match-team-statistics rows.
4. Match IDs and natural keys have zero duplicates; no malformed CSV rows or invalid UTC kickoff values were found; seven tested match-ID foreign-key relationships have zero orphans. The match table has no missing critical fields.
5. The 2026/27 EPL slice has 380 rows (100 played, 280 scheduled), 20 teams, minute-precision UTC kickoffs, no missing venue IDs, and no duplicate match IDs or season/home/away/local-date keys.
6. Reconciliation against the OpenLigaDB 2026/27 EPL snapshot matched all 380 ordered home/away pairings and all 100 played-match kickoff instants. 99/100 played scores matched. The one conflict is Bournemouth 2-2 Brentford (11footy) versus 2-1 (OpenLigaDB); the official Premier League match page confirms 2-2.
7. A separate official Premier League schedule spot-check matched 11/11 upcoming fixtures for 23–29 November, including GMT kickoff times.

### Recorded but not blocking private use

- The detached signature is mathematically consistent with the embedded Ed25519 key according to the prior OpenSSH `check-novalidate` evidence. The fingerprint is `SHA256:EVCaZvE/5gajykcbJc24NjdMRNi7N260ZDODL5549mA`. The publisher's GitHub profile exposes no public SSH keys, so signer identity is not independently authenticated.
- The release has 41 assets and the checksum manifest has 54 entries. `track-record.csv.gz` and `track-record.db` are release assets omitted from `SHA256SUMS`. This is a release-wide manifest coverage gap, not evidence that the selected EPL ZIP hash is wrong.
- VDF 1 uses dataset-owned match IDs and does not provide upstream provider names or row-level source URLs. Upstream table/layer lineage remains unknown.
- Only one public release is visible. A later release and correction cadence are not established.
- The selected release was built on 10 November. Nine rows marked scheduled are already past-dated as of 23 November. There are 21 future kickoff differences between the 11footy and OpenLigaDB EPL snapshots. These future fixture rows must be checked individually before use as a prediction fixture.
- The publisher's CC BY-NC 4.0 licence is non-commercial. This does not prevent private non-commercial model research under the project policy; it does not grant commercial or public redistribution rights.


## 6. Provenance, privacy and redistribution follow-up

These are evidence and scope questions, not permission holds for private use under OpenFooty's blanket public-accessibility policy.

- Preserve the exact source/release/asset hash, table name, publisher-native record ID, retrieval timestamp, parser/transform version, and evidence references in the companion provenance envelope.
- Keep unknown upstream providers and collection methods explicitly unknown; do not infer them or claim that 11footy is independent corroboration.
- Keep the original report/feed, summary/play-by-play/correction, and tracked/commentary layers separate.
- Exclude player absences and other personal-data-heavy tables from the initial model feature set.
- Retain attribution to `11footy`, indicate modifications, and observe the CC BY-NC 4.0 non-commercial boundary. Any commercial product use or public redistribution requires a separate applicable licence.
- Recheck for a later release when one becomes publicly available; do not infer a release cadence from the README alone.


## 7. Current evidence snapshot — 2026-11-24

- Latest qualification run: [45293405114](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45293405114); artifact [14875825581](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45293405114).
- Release: `11footy-2026-11-10`, published 2026-11-11. Selected EPL ZIP: 33,832,010 bytes; SHA-256 `1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f`.
- GitHub asset digest and publisher manifest hash match the locally recomputed hash. ZIP CRC and the structural checks above passed.
- The detached signature was not verified in the latest run because no public key was available at `https://github.com/fm-devlab.keys`; the downloaded `github_profile_keys` file is empty. Prior `check-novalidate` evidence shows mathematical signature consistency only, not signer identity.
- Current-season reconciliation: 380/380 pairings match OpenLigaDB; 100/100 played kickoffs match; 99/100 scores match, with the one score conflict resolved in favour of 11footy by the official Premier League page. 11/11 upcoming fixture sample matchups and GMT kickoff times match the official Premier League published schedule.
- Future schedule caveats: 21 11footy/OpenLigaDB kickoff differences and nine past-dated rows still marked scheduled. Use another current fixture source or row-level official reconciliation for prediction fixture selection.
- Private model training and prediction are enabled for this source in `config/source_controls.json`. No commercial use or public redistribution is implied. The initial feature scope excludes player absences and personal-data-heavy tables.

**Decision:** 11footy is available for private model training/evaluation/prediction on the validated EPL data slice under the project-owner blanket public-access policy. Signature identity, release-wide manifest coverage, upstream lineage and later-release freshness remain documented limitations; they do not reinstate a source-level private-use hold.
