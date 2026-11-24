# 11footy EPL technical qualification — 24 November 2026

**Decision:** technical qualification only. Release integrity and parser checks passed, but signer identity and upstream lineage/reuse rights remain unresolved. No canonical ingestion, training, evaluation, prediction or redistribution is authorized.

## Retrieved asset and integrity

- Release: `11footy-2026-11-10`, published 11 November 2026.
- Asset: `england.premier-league.csv.zip`, 33,832,010 bytes.
- SHA-256: `1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f`.
- The locally recomputed hash matches both the publisher's `SHA256SUMS` entry and GitHub release metadata.
- ZIP CRC passed. The archive contains 26 CSV tables, including 9,880 matches across 26 seasons, 45 teams, 596,014 match events, 176,556 shots and 36,076 team-statistics rows.
- No duplicate match IDs or natural keys, malformed CSV rows, invalid UTC kickoff values, or missing critical match fields were found. Seven tested match-ID foreign-key relationships had zero orphan match IDs. Played-score/winner consistency checks passed.

## 2026/27 Premier League reconciliation

- 380 fixtures: 100 played and 280 scheduled.
- 271 scheduled rows have future kickoffs after 23 November; nine rows are already past-dated while still marked scheduled.
- No missing kickoff or venue IDs; all 380 kickoffs have minute precision.
- Against OpenLigaDB, all 380 ordered home/away pairings match. All 100 played-match kickoff instants match. 99/100 played scores match.
- The one score conflict is Bournemouth 2-2 Brentford in 11footy versus 2-1 in OpenLigaDB. The official Premier League match page confirms **2-2**, so this conflict is against OpenLigaDB.
- 21 future kickoff instants differ between 11footy and OpenLigaDB. Those fixture rows require row-level confirmation before use as prediction fixtures.
- A separate official Premier League schedule sample for 23–29 November matched all 11/11 ordered pairings and GMT kickoff times.

## Provenance and signature notes

- The selected EPL ZIP's own hash is verified against the publisher manifest and GitHub asset digest.
- The detached signature verifies against the Ed25519 key pinned in the publisher's Vesta repository at commit `ec2ef14b0d74258d786266e26231bbcbca6d5efb`, fingerprint `SHA256:EVCaZvE/5gajykcbJc24NjdMRNi7N260ZDODL5549mA`. The key is publisher-declared and the commit is unsigned; signer identity is not independently authenticated. The reusable workflow now checks this key when no independently trusted key is configured.
- The release has 41 assets; `track-record.csv.gz` and `track-record.db` are omitted from the 54-entry `SHA256SUMS` manifest. This does not invalidate the selected EPL ZIP hash.
- VDF 1 uses dataset-owned match IDs and supplies no upstream provider names or row-level source URLs. Upstream table/layer lineage remains unknown. Only one public release is available.

These are blocking rights/provenance gates; integrity verification does not authorize private model use.

## Use restrictions

- The source remains `TECHNICAL_TEST_ONLY` with `qualification` as its only allowed operation. Model-readiness flags remain false; no private training, evaluation or prediction is permitted.
- Keep team-statistics `report` and `feed` layers separate; do not sum them.
- Keep match-event `summary` and `play_by_play` layers separate; avoid double-counting.
- Keep shot `tracked` and `commentary` layers separate; treat 11footy's xG as a third-party model output, not ground truth.
- Preserve NULL/unknown values; do not impute missing values as zero.
- Exclude `player_absences.csv` and other personal-data-heavy player tables from the initial feature set.
- Use upcoming fixtures only after row-level kickoff/status validation against a current fixture source. The parser marks every scheduled row for review and none as prediction-ready. The parser currently marks all scheduled rows for review and zero future rows prediction-ready.
- The publisher's CC BY-NC 4.0 licence is non-commercial. No blanket permission is inferred; upstream lineage and signer identity remain unresolved, and commercial use or public redistribution is not authorized.

## Implementation status

The data is retained only for bounded technical qualification; no model use or canonical ingestion is authorized. A bounded EPL parser/adapter has now been implemented in `src/openfooty/elevenfooty_archive.py` and locally run against the exact 33.8 MB archive: 9,880 match rows, 45 teams, one competition, 26 seasons, zero duplicate IDs/natural keys, zero unknown team IDs, zero unmapped seasons and zero played rows missing scores. It preserves source-native IDs, UTC kickoff, publisher status, archive hash and per-row hash; all scheduled rows are marked for prediction review and none is marked prediction-ready. Four parser unit tests pass locally. The workflow integration and CI are pending. This qualification did not perform canonical ingestion, model training or prediction, and did not change the model's agreed weights.

Evidence:
- [Qualification workflow run #45293405114](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45293405114)
- [Evidence artifact #14875825581](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45293405114)
- [Official Premier League result: Bournemouth 2-2 Brentford](https://www.premierleague.com/en/match/2645225/bournemouth-vs-brentford/highlights)
- [Official 2026/27 Premier League fixture list](https://www.premierleague.com/en/news/4675097/all-380-fixtures-for-the-202627-premier-league-season)
