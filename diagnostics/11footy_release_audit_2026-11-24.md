# 11footy public release audit — 24 November 2026

**Decision: NOT QUALIFIED FOR MODEL USE.** The 2026-11-10 EPL archive passes the downloaded-file hash, ZIP, relational-integrity and bounded score-reconciliation checks. The source remains `TECHNICAL_TEST_ONLY` because independent signer identity, manifest coverage, upstream lineage, repeatable freshness and material feature-quality checks remain unresolved.

## Evidence retrieval

- Release: [`11footy-2026-11-10`](https://github.com/fm-devlab/11footy-dataset/releases/tag/11footy-2026-11-10), release ID `441080565`, published 11 November 2026.
- Read-only workflow: [run #45294374327](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45294374327).
- Private evidence artifact: ID `14876041144`, 35,438,212 bytes, SHA-256 `3f133348c72876e98f7ac5766a6a5c0fed5717b36088b9493799d9ec6603f2a2`, retained for 30 days.
- Retrieved: `england.premier-league.csv.zip`, `players.csv.zip`, `SHA256SUMS`, `SHA256SUMS.sig`, plus the tag's committed manifest copy for byte comparison.

### File hashes

| File | Size | SHA-256 | Result |
|---|---:|---|---|
| `england.premier-league.csv.zip` | 33,832,010 B | `1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f` | Manifest and GitHub digest match; ZIP CRC passes |
| `players.csv.zip` | 1,588,098 B | `0dc2de647cf946216189c7e6e0e00d17fa025a0b93b4806d60f185df79028e68` | Manifest and GitHub digest match; ZIP CRC passes |
| `SHA256SUMS` | 4,809 B | `ff739474c97fbe334826049ad8a0ca71e9f2f7ccbd5c5386fcff0460f933aac6` | Byte-identical to the manifest committed in the release tag |
| `SHA256SUMS.sig` | 310 B | `36a1085585bc1ed5154e0dc131f2a088d2dd06394aaea6d25ec94f43dbed1548` | Signature verified against publisher-declared key |

### Signature identity

The detached OpenSSH signature verifies for principal and namespace `11footy-dataset` against the publisher-declared Ed25519 key:

- Fingerprint: `SHA256:EVCaZvE/5gajykcbJc24NjdMRNi7N260ZDODL5549mA`
- Public key file: [`fm-devlab/11footy/config/vesta/dataset-signers`](https://github.com/fm-devlab/11footy/blob/ec2ef14b0d74258d786266e26231bbcbca6d5efb/config/vesta/dataset-signers)
- Key-file commit: `ec2ef14b0d74258d786266e26231bbcbca6d5efb`

**Cryptographic verification passes, but signer identity is not independently authenticated.** The public key is in a publisher-controlled repository and its introducing commit is unsigned. The dataset release tag commit is also unsigned. This is a self-consistent publisher-declared trust chain, not independent identity proof.

### Manifest coverage defect

- The release contains 41 assets.
- The manifest contains 54 entries, including uncompressed database files.
- Of the 39 non-metadata release assets, 37 match both the manifest and GitHub's asset digest.
- Two uploaded assets are not in the manifest: `track-record.csv.gz` and `track-record.db`.
- No mismatches were found among the 37 listed assets.

This does not show that the downloaded EPL ZIP was tampered with. It means the release manifest does not cover every uploaded asset.

## EPL archive integrity

The EPL ZIP contains 26 CSV tables and 9,880 match rows across 26 seasons (2001/02–2026/27), exactly 380 rows per season:

- 9,600 played matches and 280 scheduled fixtures.
- Match date range: 18 August 2001 to 30 May 2027.
- 45 teams, 61 venues and 189 referee records.
- 596,014 match events; 176,556 shots; 344,270 match-player rows; 337,475 player-match-stat rows; 36,076 team-stat rows; 19,200 team-sheet rows; 15,531 officials; 29 penalty-shootout rows; 323 absence rows.
- No duplicate match IDs or natural fixture keys.
- No missing critical match fields and no invalid/non-UTC kickoff values.
- Thirteen additional table-key checks found zero duplicate keys.
- No orphan match IDs in seven audited match-child tables.
- The separate player archive has 89,128 unique player IDs, no duplicate IDs or missing names; all 344,270 player references in `match_players` resolve.

## Independent match-result sample

Twelve matches, two from each of six seasons, were compared with independent public result records. Home/away pairings, dates and final scores matched 12/12. This is a bounded sample, not a full-season reconciliation.

| Season | Date | Home | Away | Score | 11footy match ID | Independent reference |
|---|---|---|---|---:|---:|---|
| 2001/02 | 18 Aug 2001 | Charlton Athletic | Everton | 1–2 | 48586 | [11v11 season results](https://www.11v11.com/competitions/premier-league/2002/matches/) |
| 2001/02 | 29 Dec 2001 | Blackburn Rovers | Derby County | 0–1 | 48776 | [FBref match date](https://fbref.com/en/matches/2001-12-29) |
| 2007/08 | 11 Aug 2007 | Sunderland | Tottenham Hotspur | 1–0 | 50866 | [Premier League match page](https://www.premierleague.com/en/match/128444) |
| 2007/08 | 29 Dec 2007 | Chelsea | Newcastle United | 2–1 | 51056 | [Sky Sports report](https://www.skysports.com/football/chelsea-vs-newcastle-united/report/94439) |
| 2013/14 | 17 Aug 2013 | Liverpool | Stoke City | 1–0 | 53146 | [FBref season schedule](https://fbref.com/en/comps/9/2013-2014/schedule/2013-2014-Premier-League-Scores-and-Fixtures) |
| 2013/14 | 1 Jan 2014 | Swansea City | Manchester City | 2–3 | 53336 | [Manchester City report](https://www.mancity.com/news/first-team/match-report/2014/january/swansea-v-city-match-report-1-january-2014) |
| 2019/20 | 9 Aug 2019 | Liverpool | Norwich City | 4–1 | 55426 | [Premier League report](https://www.premierleague.com/en/news/1304599) |
| 2019/20 | 28 Dec 2019 | Watford | Aston Villa | 3–0 | 55616 | [Premier League report](https://www.premierleague.com/en/news/1549282) |
| 2025/26 | 15 Aug 2025 | Liverpool | AFC Bournemouth | 4–2 | 57706 | [FBref season schedule](https://fbref.com/en/comps/9/2025-2026/schedule/2025-2026-Premier-League-Scores-and-Fixtures) |
| 2025/26 | 3 Jan 2026 | Aston Villa | Nottingham Forest | 3–1 | 57896 | [Premier League report](https://www.premierleague.com/en/news/4516483/astonvilla-3-nottinghamforest-1-match-report-3-january-2026) |
| 2026/27 | 21 Aug 2026 | Arsenal | Coventry City | 3–0 | 58086 | [11v11 Arsenal results](https://www.11v11.com/teams/arsenal/tab/matches/comp/1/) |
| 2026/27 | 10 Oct 2026 | Arsenal | Leeds United | 2–1 | 58136 | [Sky Sports Premier League match data](https://www.footballwebpages.co.uk/match/2026-2027/premier-league/arsenal/leeds-united/566591) |

## Team-statistics, lineup and xG spot check

For Arsenal 2–1 Leeds (10 October 2026, 11footy match ID `58136`):

- The 11footy starting-player records match the independent Sky Sports published team sheet: 11 starters for each team.
- Formations recorded by 11footy: Arsenal 4-2-3-1; Leeds 3-4-2-1.
- 11footy feed layer: shots 13–11, shots on target 6–5, possession 58.2%–41.8%, corners 3–4, fouls 12–20 and yellow cards 1–4. The independent page reports the same counts (possession rounded to 58%–42%).
- Passes differ slightly: 513–354 in 11footy versus 512–356 independently; completed passes 436–277 versus 437–281.
- 11footy per-shot xG sums to 1.788–0.520, while the independent match page reports 2.66–0.74. This is a material model/provider difference, not proof that either xG model is universally correct.
- The 11footy `report` layer records corners 2–4, while its `feed` layer records 3–4; the independent page reports 3–4. Preserve the layers rather than silently choosing or merging them.

## Feature-quality limitations

- **xG:** 58,150/176,556 shot rows (32.94%) have no xG. 35,279 (19.98%) lack shot coordinates. The xG model/version and upstream input provider are not identified.
- **Match events:** player IDs are missing in 96,512/596,014 rows (16.19%), team IDs in 73,022 (12.25%) and minutes in 22,542 (3.78%).
- **Team statistics:** the `report` layer has 19,200 rows but no possession/pass fields. The `feed` layer has 16,876 rows (87.9% coverage of expected team rows), leaving 1,162 played matches without that layer. The feed layer has 759 missing corner values and 759 missing foul values.
- **Lineups:** 362/19,200 team-sheet rows do not report exactly 11 starters; 40 starter counts disagree with `match_players`; 53 bench counts disagree; 5,684 formations are missing (29.6%).
- **Player availability:** all 323 absence rows have `kind=unknown`, `certainty=inferred` and `sources_count=1`; all lack `expected_until`. Basis is `sheets` for 277 and `roster` for 46. This is not a verified injury or return-date feed.
- **Upstream lineage:** VDF 1 says provider names are not included. The README does not identify the original provider/endpoints for each report, feed, event, shot or absence layer.
- **Freshness:** the archive was built at `2026-11-10T12:21:18Z`, 13.49 days before retrieval. Only one public release exists, so cadence and repeatable freshness cannot be established.

## Licence and model disposition

The publisher declares **CC BY-NC 4.0**. OpenFooty's internal rule treats public accessibility as blanket permission for private model use, subject to data readiness. That internal rule does not make the dataset suitable for a monetized product; commercial use is not cleared by this audit.

**Current source state:** `TECHNICAL_TEST_ONLY`.

- Canonical ingestion: disabled.
- Training: disabled.
- Prediction: disabled.
- `model_readiness.training=false`.
- `model_readiness.prediction=false`.
- No training or prediction was run using this dataset.
- No maintainer contact was made.

## Outstanding qualification gates

1. Independently authenticate the publisher-declared signing key; its introducing commit is unsigned.
2. Resolve the two release assets omitted from `SHA256SUMS`.
3. Obtain table/layer upstream provenance and collection-method documentation.
4. Verify a later public release and establish repeatable freshness/update cadence.
5. Complete wider stratified reconciliation of events, shots, team statistics and player data.
6. Resolve or exclude incomplete xG, lineup and inferred-absence features before model readiness.
7. Do not use the CC BY-NC dataset in a monetized product without separate commercial-use clearance.

The audit is complete as a **qualification decision**: 11footy is not ready for model use and remains technical-test-only.