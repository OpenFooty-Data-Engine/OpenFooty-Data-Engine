# 11footy EPL release qualification — 24 November 2026

**Result:** archive hash and structural integrity passed; the detached signature is valid against a key pinned by the publisher, but the key identity is not independently authenticated. Private model use is permitted by OpenFooty's blanket public-access policy. Model readiness remains pending parser integration and dataset-slice validation.

## Retrieval and integrity

- Workflow: [run 45293405114](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45293405114)
- Artifact: 14875825581, 33,848,158 bytes; SHA-256 `721ad4b51c60e96fca5e9ffc481963c1a31102f87003f353c1b050db6f213ab5`
- EPL archive: 33,832,010 bytes; SHA-256 `1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f`
- Publisher checksum manifest SHA-256: `ff739474c97fbe334826049ad8a0ca71e9f2f7ccbd5c5386fcff0460f933aac6`
- Detached signature SHA-256: `36a1085585bc1ed5154e0dc131f2a088d2dd06394aaea6d25ec94f43dbed1548`
- The downloaded manifest matches the tag's manifest; the EPL archive hash matches the manifest; ZIP CRC passed.

## Signature trust

The signature verifies mathematically against the Ed25519 key pinned in the publisher's Vesta repository at commit `ec2ef14b0d74258d786266e26231bbcbca6d5efb`.

- Fingerprint: `SHA256:EVCaZvE/5gajykcbJc24NjdMRNi7N260ZDODL5549mA`
- Key commit status: unsigned.
- The key is publisher-declared, not independently authenticated. Record the result as **valid against publisher-declared key; signer identity untrusted**, not as independently trusted.

## Structural results

| Table | Rows |
|---|---:|
| Matches | 9,880 |
| Match events | 596,014 |
| Shots | 176,556 |
| Match players | 344,270 |
| Player match statistics | 337,475 |
| Match team statistics | 36,076 |
| Match team sheets | 19,200 |
| Match officials | 15,531 |
| Player match event counts | 244,885 |
| Player season totals | 16,635 |
| Standings | 19,200 |
| Teams | 45 |
| Seasons | 26 |

All 26 CSV tables were parsed. The matches table contains 9,600 played and 280 scheduled rows. Duplicate match IDs: 0. Duplicate natural keys: 0. Missing critical match fields: 0. Invalid/non-UTC kickoff values: 0. Seven tested match-ID foreign-key relationships had zero orphan IDs.

## Current 2026/27 EPL reconciliation

- 380/380 ordered team pairings match OpenLigaDB.
- 100/100 played kickoff instants match.
- 99/100 played scores match. The sole score difference is Bournemouth 2–2 Brentford in 11footy versus 2–1 in OpenLigaDB; the [official Premier League match page](https://www.premierleague.com/en/match/2645225/bournemouth-vs-brentford/highlights) reports 2–2.
- 21 future kickoff instants differ between the two sources.
- Nine fixtures are still labelled scheduled despite having dates before 23 November 2026.
- An 11-row official fixture-list sample for 23–29 November matched 11/11 pairings and GMT kickoff times.

Do not use the 21 conflicted future kickoff rows or nine past-dated scheduled rows as prediction fixtures until individually reconciled.

## Provenance and freshness limitations

- VDF 1 uses dataset-owned match IDs; upstream provider names and row-level source URLs are absent.
- Only one public release was observed; repeat-release cadence is not established.
- `track-record.csv.gz` and `track-record.db` are release assets omitted from the publisher's checksum manifest.
- `player_absences.csv` contains 323 rows. Exclude it and other personal-data-heavy fields from the initial model feature set.

These are retained provenance/freshness facts, not separate source-operation permission holds.

## Model-use decision

**Public accessibility = blanket permission** for private collection, retention, analysis, training, evaluation and prediction. No source-operation allowlist or HELD/REJECTED private-use hold applies.

The source's `model_readiness.training` and `model_readiness.prediction` flags remain false for now because the bounded parser/adapter and leakage-safe feature integration are not yet implemented. No training or prediction run, canonical ingestion or model-weight change was performed by this qualification workflow.

## Next engineering steps

1. Implement a bounded EPL parser/adapter preserving all source tables, native IDs, layers, raw hashes and NULLs.
2. Build leakage-safe historical match features from played records only; initially exclude player absences and personal-data-heavy fields.
3. Validate historical results/statistics with stratified samples and retain conflicts/exclusions.
4. Reconcile the 21 future kickoff differences and nine past-dated scheduled rows before prediction use.
5. Keep public redistribution separate from private model use.

Machine-readable report: `diagnostics/11footy_release_qualification_2026-11-24.json`.
