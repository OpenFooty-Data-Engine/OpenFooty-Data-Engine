# Phase A — Owner Decision Worksheet (2 December 2026)

**Purpose:** Human review aid only. This document does not approve, reject, insert, or consume any mapping.

## Decision controls

- Only the authenticated project owner `github:jacksonader003-ship-it` may record an approval under the current policy.
- Leave owner decision and owner timestamp blank until the owner has personally reviewed the cited evidence.
- AI/technical review attribution (including `assistant_technical_review_gpt6`) is not owner approval.
- Candidate, blocked, stale, ambiguous, duplicate, hash-mismatched, or timezone-unverified rows are not eligible for consumption.
- No fixture-count ceiling applies. This worksheet represents every row in the retained snapshot; it does not limit collection or valid fixture counts.
- No provider collection, database write, canonical ID minting, prediction, training, or ledger write is authorized by this worksheet.

## Snapshot provenance and totals

- Engine snapshot: `data/identity/cross_source_fixture_identity.v1.snapshot.json`
- Snapshot generated: `2026-12-02T00:09:06Z`
- Candidate build report: `reports/cross_source_fixture_identity_candidate_build/latest.json`
- Fixture rows: **380** (329 candidate; 51 blocked; 0 approved).
- 11footy team candidate IDs referenced by these rows: **20**.
- All 329 candidate rows carry an unreviewed cross-source timezone assumption. The 11footy snapshot was retrieved 24 November 2026 and is stale for current fixture selection.
- The retained OpenFootball kickoff has no source timezone; Europe/London is an assumption sourced from 11footy competition timezone and must be reviewed explicitly, not silently accepted.

## A. Competition and season crosswalk decisions

Evidence: [App P12.1 crosswalk evidence](https://github.com/OpenFooty-Data-Engine/football-prediction-app/blob/main/docs/verification/P12_1_APP_ENGINE_CROSSWALK_EVIDENCE_2026-12-02.md)

| Type | App repository ID | Engine canonical ID | Scope | Technical disposition | Owner decision | Owner review timestamp (UTC) |
|---|---|---|---|---|---|---|
| Competition | `sportmonks:8` | `eng-pl` | Premier League | CANDIDATE — historical audit lacks reviewer identity | | |
| Competition | `sportmonks:564` | `es-laliga` | La Liga | CANDIDATE — historical audit lacks reviewer identity | | |
| Competition | `sportmonks:384` | `it-serie-a` | Serie A | CANDIDATE — historical audit lacks reviewer identity | | |
| Season | `sportmonks:28083` | `eng-pl:2026-27` | Premier League 2026/27 | CANDIDATE — exact scope join needs owner decision | | |
| Season | `sportmonks:27965` | `es-laliga:2026-27` | La Liga 2026/27 | CANDIDATE — exact scope join needs owner decision | | |
| Season | `sportmonks:27895` | `it-serie-a:2026-27` | Serie A 2026/27 | CANDIDATE — exact scope join needs owner decision | | |

La Liga 2 app season `sportmonks:28479` remains unmapped: no matching engine scope exists in the inspected catalogue. The three 2025/26 app seasons remain unmapped because no matching 2025/26 engine scope was present in that catalogue. Do not infer either set.

## B. 11footy team-link candidate review

Evidence: [P12.3 11footy team-link packet](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/main/docs/verification/P12_3_11FOOTY_TEAM_LINK_CANDIDATES_2026-12-02.md)

All 20 links remain `candidate / NOT_APPROVED`. The 11footy archive is the 2026/27 EPL snapshot retrieved 24 November 2026. The packet cites 38 fixture appearances per source team and official membership references, but exact names or current-season membership alone do not approve identity links. Legacy reviewer attribution is not owner approval.

| Candidate ID (from fixture evidence refs) | Technical disposition | Owner decision | Owner evidence note | Owner review timestamp (UTC) |
|---|---|---|---|---|
| `11footy:1:270:100` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |
| `11footy:1:270:133` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |
| `11footy:1:270:159` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |
| `11footy:1:270:207` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |
| `11footy:1:270:213` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |
| `11footy:1:270:320` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |
| `11footy:1:270:483` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |
| `11footy:1:270:545` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |
| `11footy:1:270:559` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |
| `11footy:1:270:648` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |
| `11footy:1:270:649` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |
| `11footy:1:270:652` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |
| `11footy:1:270:708` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |
| `11footy:1:270:711` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |
| `11footy:1:270:712` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |
| `11footy:1:270:773` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |
| `11footy:1:270:775` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |
| `11footy:1:270:82` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |
| `11footy:1:270:93` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |
| `11footy:1:270:99` | HOLD — verify full candidate record, source team ID/hash, canonical team UUID and season membership | | | |

**Important:** The candidate packet states there are 20 candidate links. This list contains the candidate IDs actually referenced by the retained fixture registry; if fewer than 20 appear here, the remaining packet rows must be retrieved from its original retained artifact before review. No missing candidate is inferred.

## C. Cross-source fixture identity review

Evidence: [P12.2 cross-source fixture identity contract](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/main/docs/verification/P12_2_CROSS_SOURCE_FIXTURE_IDENTITY_2026-12-02.md)

Each row below is an exact row from the retained snapshot. The kickoff column is the stored UTC value after the recorded interpretation; it is not independent proof that the OpenFootball timezone assumption is correct. All fixture candidates remain HOLD until both participating 11footy team links and the kickoff assumption are independently reviewed. Blocked rows remain blocked unless new source evidence resolves the conflict.

| # | 11footy fixture ID | OpenFootball fixture ID | Stored kickoff UTC | Canonical home UUID | Canonical away UUID | Status | TZ review | 11footy hash prefix | OpenFootball hash prefix | Owner decision | Owner review timestamp (UTC) |
|---:|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 58086 | openfootball:fixture:63c464ba73f55b3cc25d | 2026-08-21T19:00:00Z | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | 021b8bc7-32bb-4fc2-833e-a245d2980070 | CANDIDATE | UNREVIEWED | f264f1972c07… | 51eda9f266c0… | | |
| 2 | 58087 | openfootball:fixture:1e7fc17bc2c5b2ace497 | 2026-08-22T11:30:00Z | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | 375866db-1985-4698-8112-d0c5c3eabd5c | CANDIDATE | UNREVIEWED | 1b7ce25c36bf… | 7d168d0c5ada… | | |
| 3 | 58088 | openfootball:fixture:5f5083f246160f634fe9 | 2026-08-22T14:00:00Z | 0b503094-f942-433f-8daa-355e4ace4912 | d735df4f-891a-406f-a165-0f78885c2089 | CANDIDATE | UNREVIEWED | 48ac66e5c337… | 4de06bd69ea1… | | |
| 4 | 58089 | openfootball:fixture:9fe98a146603e474501c | 2026-08-22T14:00:00Z | 7378b76c-0d65-4793-b75a-0758da540ccf | 40ad2706-a8fb-4570-899d-7ec17f342586 | CANDIDATE | UNREVIEWED | a0b47fbaca02… | 5acc8a6c6cac… | | |
| 5 | 58090 | openfootball:fixture:c61a270c7e7d9d3077ff | 2026-08-22T14:00:00Z | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | aae54070-cca9-43e6-a53d-0236b354d981 | CANDIDATE | UNREVIEWED | 7cc5bae4fb0d… | 97c48d8ba7ee… | | |
| 6 | 58091 | openfootball:fixture:8a8b83fe8fe57c62f6d4 | 2026-08-22T16:30:00Z | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | a882d16d-3a5d-4b19-b005-185ddaa41b72 | CANDIDATE | UNREVIEWED | f206bf26edae… | 002479310f1d… | | |
| 7 | 58092 | openfootball:fixture:3d0e24f22af96302b0dc | 2026-08-23T13:00:00Z | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | 27c6b990-4be4-4950-aa3b-af4342f30d56 | CANDIDATE | UNREVIEWED | 448386034b8f… | dc47f8a379a0… | | |
| 8 | 58093 | openfootball:fixture:d804091aee3e9cb36f5f | 2026-08-23T13:00:00Z | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | CANDIDATE | UNREVIEWED | 4595ad0a6eaf… | ff0dc81a7586… | | |
| 9 | 58094 | openfootball:fixture:908966dc643fe0652f2b | 2026-08-23T15:30:00Z | 2e32061a-41e1-484f-adfc-8e0194e912e2 | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | CANDIDATE | UNREVIEWED | a1be8cfd99e0… | 4daf199ac650… | | |
| 10 | 58095 | openfootball:fixture:00a9c104870f3a2510d8 | 2026-08-24T19:00:00Z | afc8affa-f823-454d-baee-826ec761f2d0 | f1210eff-2509-47ba-8c90-4bc33a994ef6 | CANDIDATE | UNREVIEWED | f643eab88dd7… | 45adeea5805a… | | |
| 11 | 58096 | openfootball:fixture:eac1bcf2474a2bd47811 | 2026-08-28T19:00:00Z | aae54070-cca9-43e6-a53d-0236b354d981 | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | CANDIDATE | UNREVIEWED | 34cad591e33c… | 5f656ac39f17… | | |
| 12 | 58097 | openfootball:fixture:dafccbf81c0b026d623c | 2026-08-29T11:30:00Z | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | 0b503094-f942-433f-8daa-355e4ace4912 | CANDIDATE | UNREVIEWED | b9721a26df75… | f37f6837668e… | | |
| 13 | 58098 | openfootball:fixture:ee1042d31b7a65800716 | 2026-08-29T14:00:00Z | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | CANDIDATE | UNREVIEWED | e510f94b4f24… | 58cdab919ce0… | | |
| 14 | 58099 | openfootball:fixture:338a51a0ffa67dc60df8 | 2026-08-29T14:00:00Z | 021b8bc7-32bb-4fc2-833e-a245d2980070 | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | CANDIDATE | UNREVIEWED | bdf5a32e6924… | 867d7f2f87fa… | | |
| 15 | 58100 | openfootball:fixture:4614cec808e254a66dfb | 2026-08-29T16:30:00Z | a882d16d-3a5d-4b19-b005-185ddaa41b72 | 2e32061a-41e1-484f-adfc-8e0194e912e2 | CANDIDATE | UNREVIEWED | 3bff58c67be7… | 01d3bf5214da… | | |
| 16 | 58101 | openfootball:fixture:a3b44690683805bbed7d | 2026-08-30T13:00:00Z | 40ad2706-a8fb-4570-899d-7ec17f342586 | afc8affa-f823-454d-baee-826ec761f2d0 | CANDIDATE | UNREVIEWED | 7d9f142c447d… | 8bc6f60908e1… | | |
| 17 | 58102 | openfootball:fixture:3abb644b6232b9c1161d | 2026-08-30T13:00:00Z | d735df4f-891a-406f-a165-0f78885c2089 | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | CANDIDATE | UNREVIEWED | d3e165604dfb… | 0a6d7ae8c390… | | |
| 18 | 58103 | openfootball:fixture:9abf609cfae5432e4ce5 | 2026-08-30T13:00:00Z | f1210eff-2509-47ba-8c90-4bc33a994ef6 | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | CANDIDATE | UNREVIEWED | 16d2e269c28f… | 72860e529661… | | |
| 19 | 58104 | openfootball:fixture:b3bbe9d08bbd8473daa6 | 2026-08-30T15:30:00Z | 375866db-1985-4698-8112-d0c5c3eabd5c | 7378b76c-0d65-4793-b75a-0758da540ccf | CANDIDATE | UNREVIEWED | f204b8de1416… | cd62cfa608ff… | | |
| 20 | 58105 | openfootball:fixture:d98197f0bd25d233622e | 2026-08-31T19:00:00Z | 27c6b990-4be4-4950-aa3b-af4342f30d56 | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | CANDIDATE | UNREVIEWED | 3163fdd884ea… | 49b9f1b4a729… | | |
| 21 | 58106 | openfootball:fixture:221fba0ef03934c42477 | 2026-09-04T19:00:00Z | 7378b76c-0d65-4793-b75a-0758da540ccf | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | CANDIDATE | UNREVIEWED | 25fc6d28e519… | f7f9b0301279… | | |
| 22 | 58107 | openfootball:fixture:cd4c481cd6af363d3932 | 2026-09-05T11:30:00Z | 2e32061a-41e1-484f-adfc-8e0194e912e2 | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | CANDIDATE | UNREVIEWED | b8451cd9259e… | eced06fc7c3e… | | |
| 23 | 58108 | openfootball:fixture:add1b18894031d75f245 | 2026-09-05T14:00:00Z | 0b503094-f942-433f-8daa-355e4ace4912 | a882d16d-3a5d-4b19-b005-185ddaa41b72 | CANDIDATE | UNREVIEWED | 6c077e85396d… | 544816c7c700… | | |
| 24 | 58109 | openfootball:fixture:914af8a43986d6c27c3f | 2026-09-05T14:00:00Z | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | 021b8bc7-32bb-4fc2-833e-a245d2980070 | CANDIDATE | UNREVIEWED | 57b21b7fc771… | 79f9bc7a4d0a… | | |
| 25 | 58110 | openfootball:fixture:ad45aac371317bf26ea3 | 2026-09-05T14:00:00Z | afc8affa-f823-454d-baee-826ec761f2d0 | aae54070-cca9-43e6-a53d-0236b354d981 | CANDIDATE | UNREVIEWED | 0a1ab9349f3e… | fb29eaa719bc… | | |
| 26 | 58111 | openfootball:fixture:682918d821adb8630319 | 2026-09-05T14:00:00Z | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | d735df4f-891a-406f-a165-0f78885c2089 | CANDIDATE | UNREVIEWED | 38ad520e52af… | 09a3673094d7… | | |
| 27 | 58112 | openfootball:fixture:53ba6957b2ef05bcae28 | 2026-09-05T14:00:00Z | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | 40ad2706-a8fb-4570-899d-7ec17f342586 | CANDIDATE | UNREVIEWED | 7c0822f98996… | be4f3f505b5d… | | |
| 28 | 58113 | openfootball:fixture:26821d630b9b845e1856 | 2026-09-05T16:30:00Z | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | 27c6b990-4be4-4950-aa3b-af4342f30d56 | CANDIDATE | UNREVIEWED | 27e79c4df80d… | 6ea112b0e258… | | |
| 29 | 58114 | openfootball:fixture:4e80fb92529d5d014c25 | 2026-09-06T13:00:00Z | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | 375866db-1985-4698-8112-d0c5c3eabd5c | CANDIDATE | UNREVIEWED | dd1e20bf953d… | 3005b23da2e4… | | |
| 30 | 58115 | openfootball:fixture:3b70daa9830a6b9d247e | 2026-09-06T15:30:00Z | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | f1210eff-2509-47ba-8c90-4bc33a994ef6 | CANDIDATE | UNREVIEWED | 932345201027… | c59a77c1899b… | | |
| 31 | 58116 | openfootball:fixture:28434bfe16500cb24eb6 | 2026-09-12T14:00:00Z | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | afc8affa-f823-454d-baee-826ec761f2d0 | CANDIDATE | UNREVIEWED | 8036d309875a… | 2efb2c28ac81… | | |
| 32 | 58117 | openfootball:fixture:079782557b52ddcf909c | 2026-09-12T14:00:00Z | aae54070-cca9-43e6-a53d-0236b354d981 | 7378b76c-0d65-4793-b75a-0758da540ccf | CANDIDATE | UNREVIEWED | c12bd00eddfd… | e07dd8911a48… | | |
| 33 | 58118 | openfootball:fixture:95070e60e17878abaa7c | 2026-09-12T14:00:00Z | f1210eff-2509-47ba-8c90-4bc33a994ef6 | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | CANDIDATE | UNREVIEWED | 3cb334ad3b79… | 23a54b765380… | | |
| 34 | 58119 | openfootball:fixture:e3002d18ce8c32e02d32 | 2026-09-12T14:00:00Z | 27c6b990-4be4-4950-aa3b-af4342f30d56 | 0b503094-f942-433f-8daa-355e4ace4912 | CANDIDATE | UNREVIEWED | af6338ffc78a… | 1eebbc5c0412… | | |
| 35 | 58120 | openfootball:fixture:72a88e7ebd0a1e50ca2e | 2026-09-12T14:00:00Z | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | CANDIDATE | UNREVIEWED | 850ba36b05ff… | 720c8abadc62… | | |
| 36 | 58121 | openfootball:fixture:983ceff9929c69016bd3 | 2026-09-12T16:30:00Z | a882d16d-3a5d-4b19-b005-185ddaa41b72 | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | CANDIDATE | UNREVIEWED | 61392777311e… | d1faff268990… | | |
| 37 | 58122 | openfootball:fixture:d3a7668251678cda3008 | 2026-09-12T19:00:00Z | 40ad2706-a8fb-4570-899d-7ec17f342586 | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | CANDIDATE | UNREVIEWED | ce7cf677b16c… | 43a9354c53c9… | | |
| 38 | 58123 | openfootball:fixture:61a37152cb19c17dd2e4 | 2026-09-13T13:00:00Z | 021b8bc7-32bb-4fc2-833e-a245d2980070 | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | CANDIDATE | UNREVIEWED | 990b38d36ade… | a51f896c3b07… | | |
| 39 | 58124 | openfootball:fixture:44fe5f27d84640b88de9 | 2026-09-13T15:30:00Z | 375866db-1985-4698-8112-d0c5c3eabd5c | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | CANDIDATE | UNREVIEWED | 2a054600fa81… | 91c1b6e9917a… | | |
| 40 | 58125 | openfootball:fixture:89f972bf466c60295e2f | 2026-09-14T19:00:00Z | d735df4f-891a-406f-a165-0f78885c2089 | 2e32061a-41e1-484f-adfc-8e0194e912e2 | CANDIDATE | UNREVIEWED | 1a641c20d3bb… | 9d15a43df1fb… | | |
| 41 | 58126 | openfootball:fixture:064abf9c1f1433fbd4e9 | 2026-09-18T19:00:00Z | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | f1210eff-2509-47ba-8c90-4bc33a994ef6 | CANDIDATE | UNREVIEWED | c050c267c93b… | e5aa5461c244… | | |
| 42 | 58127 | openfootball:fixture:131eb6d8f4d7fdf68c0a | 2026-09-19T11:30:00Z | a882d16d-3a5d-4b19-b005-185ddaa41b72 | 27c6b990-4be4-4950-aa3b-af4342f30d56 | CANDIDATE | UNREVIEWED | 60d71ec1ecd4… | 57f3ed7a3f4f… | | |
| 43 | 58128 | openfootball:fixture:6624479af8fe78cb7090 | 2026-09-19T14:00:00Z | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | 7378b76c-0d65-4793-b75a-0758da540ccf | CANDIDATE | UNREVIEWED | 2475aae52587… | 8ce7358e6917… | | |
| 44 | 58129 | openfootball:fixture:21347c42105165123d09 | 2026-09-19T14:00:00Z | 2e32061a-41e1-484f-adfc-8e0194e912e2 | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | CANDIDATE | UNREVIEWED | cb064da20ed6… | df154df3ac51… | | |
| 45 | 58130 | openfootball:fixture:d96fc75a564dcc680104 | 2026-09-19T14:00:00Z | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | CANDIDATE | UNREVIEWED | c565e008e5fb… | 331d7998b60c… | | |
| 46 | 58131 | openfootball:fixture:c7f215a43fc02e32cc4e | 2026-09-19T16:30:00Z | 0b503094-f942-433f-8daa-355e4ace4912 | 021b8bc7-32bb-4fc2-833e-a245d2980070 | CANDIDATE | UNREVIEWED | cdffcfd7fc4d… | 7dd97895aeae… | | |
| 47 | 58132 | openfootball:fixture:c0b71664228b9cbd70bd | 2026-09-20T13:00:00Z | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | 40ad2706-a8fb-4570-899d-7ec17f342586 | CANDIDATE | UNREVIEWED | 4371b843df63… | c2daa9d78dec… | | |
| 48 | 58133 | openfootball:fixture:474d6f62d9233427c5fb | 2026-09-20T13:00:00Z | d735df4f-891a-406f-a165-0f78885c2089 | aae54070-cca9-43e6-a53d-0236b354d981 | CANDIDATE | UNREVIEWED | b8ebdfb53e5e… | 6ecfbf8af041… | | |
| 49 | 58134 | openfootball:fixture:ed5c579ef2d237c8b776 | 2026-09-20T13:00:00Z | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | CANDIDATE | UNREVIEWED | 212e0bb6cc2a… | 231af7782d5d… | | |
| 50 | 58135 | openfootball:fixture:6ac0aec4e46c3403297f | 2026-09-20T15:30:00Z | afc8affa-f823-454d-baee-826ec761f2d0 | 375866db-1985-4698-8112-d0c5c3eabd5c | CANDIDATE | UNREVIEWED | b329e642a0e9… | 462baea528bf… | | |
| 51 | 58136 | openfootball:fixture:5669eed42366897de190 | 2026-10-10T11:30:00Z | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | d735df4f-891a-406f-a165-0f78885c2089 | CANDIDATE | UNREVIEWED | a0d64fa2317a… | af405c6e6e3a… | | |
| 52 | 58137 | openfootball:fixture:2acecd0db6c64f2d55ad | 2026-10-10T14:00:00Z | 40ad2706-a8fb-4570-899d-7ec17f342586 | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | CANDIDATE | UNREVIEWED | 20fd465b33b0… | f211cc9748ef… | | |
| 53 | 58138 | openfootball:fixture:977ff35d2ec5d511ace8 | 2026-10-10T14:00:00Z | f1210eff-2509-47ba-8c90-4bc33a994ef6 | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | CANDIDATE | UNREVIEWED | c0db4d913395… | c199ebe1003b… | | |
| 54 | 58139 | openfootball:fixture:06e2b1572f11391fc0ed | 2026-10-10T14:00:00Z | 27c6b990-4be4-4950-aa3b-af4342f30d56 | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | CANDIDATE | UNREVIEWED | c1a807f95562… | 775484c022b0… | | |
| 55 | 58140 | openfootball:fixture:04479c4f38adcf006777 | 2026-10-10T14:00:00Z | 7378b76c-0d65-4793-b75a-0758da540ccf | afc8affa-f823-454d-baee-826ec761f2d0 | CANDIDATE | UNREVIEWED | 29a923946051… | e9727b8f6aa8… | | |
| 56 | 58141 | openfootball:fixture:37ab0c425365e3ffee7e | 2026-10-10T16:30:00Z | 375866db-1985-4698-8112-d0c5c3eabd5c | a882d16d-3a5d-4b19-b005-185ddaa41b72 | CANDIDATE | UNREVIEWED | 23f5b6663f96… | 04ffd96304ca… | | |
| 57 | 58142 | openfootball:fixture:3d36fb00b6aef2c5cdfa | 2026-10-11T13:00:00Z | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | CANDIDATE | UNREVIEWED | 44689031fd85… | f21a611a67f2… | | |
| 58 | 58143 | openfootball:fixture:f3e83350b008aceca111 | 2026-10-11T13:00:00Z | aae54070-cca9-43e6-a53d-0236b354d981 | 0b503094-f942-433f-8daa-355e4ace4912 | CANDIDATE | UNREVIEWED | efa4c7922ba5… | dae267287a2e… | | |
| 59 | 58144 | openfootball:fixture:9b33018886d5be3a59fc | 2026-10-11T15:30:00Z | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | CANDIDATE | UNREVIEWED | 6fbd54dcdd93… | 04d7ecb43b56… | | |
| 60 | 58145 | openfootball:fixture:f5ae5c6f1cfd41551715 | 2026-10-12T19:00:00Z | 021b8bc7-32bb-4fc2-833e-a245d2980070 | 2e32061a-41e1-484f-adfc-8e0194e912e2 | CANDIDATE | UNREVIEWED | b561de624011… | d5de0bd8e998… | | |
| 61 | 58146 | openfootball:fixture:3b26332aa4ba0d04f6c2 | 2026-10-17T11:30:00Z | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | f1210eff-2509-47ba-8c90-4bc33a994ef6 | CANDIDATE | UNREVIEWED | 5cfdc73df26e… | 8a0b05ef1683… | | |
| 62 | 58147 | openfootball:fixture:55aa4cf70ad182260f58 | 2026-10-17T14:00:00Z | afc8affa-f823-454d-baee-826ec761f2d0 | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | CANDIDATE | UNREVIEWED | 48955e31dfcc… | 177032f0005c… | | |
| 63 | 58148 | openfootball:fixture:824cdae1123f73ef8932 | 2026-10-17T14:00:00Z | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | 7378b76c-0d65-4793-b75a-0758da540ccf | CANDIDATE | UNREVIEWED | cf0b76962939… | ec2553bee761… | | |
| 64 | 58149 | openfootball:fixture:6f33b9a784bd37b4d9e9 | 2026-10-17T14:00:00Z | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | CANDIDATE | UNREVIEWED | 2810d91008f3… | 2f05c6c2730e… | | |
| 65 | 58150 | openfootball:fixture:f72000530617abf97650 | 2026-10-17T16:30:00Z | 2e32061a-41e1-484f-adfc-8e0194e912e2 | 27c6b990-4be4-4950-aa3b-af4342f30d56 | CANDIDATE | UNREVIEWED | cc1fc7c70137… | 3853007caf21… | | |
| 66 | 58151 | openfootball:fixture:3ac47d71ae484fd120dc | 2026-10-18T13:00:00Z | d735df4f-891a-406f-a165-0f78885c2089 | 375866db-1985-4698-8112-d0c5c3eabd5c | CANDIDATE | UNREVIEWED | 20935715ab2c… | aab04d3a14f3… | | |
| 67 | 58152 | openfootball:fixture:39fa5ea6b10be0152eb4 | 2026-10-18T13:00:00Z | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | aae54070-cca9-43e6-a53d-0236b354d981 | CANDIDATE | UNREVIEWED | 632916d62a1a… | 7600c9285a15… | | |
| 68 | 58153 | openfootball:fixture:8686a7ffd69a9e77d01f | 2026-10-18T13:00:00Z | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | 40ad2706-a8fb-4570-899d-7ec17f342586 | CANDIDATE | UNREVIEWED | 334d7fed580b… | 6b2abc2cc49e… | | |
| 69 | 58154 | openfootball:fixture:1d820884e3296d6586da | 2026-10-18T15:30:00Z | 0b503094-f942-433f-8daa-355e4ace4912 | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | CANDIDATE | UNREVIEWED | ee0f76ea6048… | 30d47c2af241… | | |
| 70 | 58155 | openfootball:fixture:07c0b3d631b8b4261471 | 2026-10-19T19:00:00Z | a882d16d-3a5d-4b19-b005-185ddaa41b72 | 021b8bc7-32bb-4fc2-833e-a245d2980070 | CANDIDATE | UNREVIEWED | 60a265f51c4e… | 5b000ab366b2… | | |
| 71 | 58156 | openfootball:fixture:2091030551b992038be3 | 2026-10-23T19:00:00Z | 7378b76c-0d65-4793-b75a-0758da540ccf | 0b503094-f942-433f-8daa-355e4ace4912 | CANDIDATE | UNREVIEWED | 7cb839ba9240… | 9185ee92d57c… | | |
| 72 | 58157 | openfootball:fixture:6d72edbb768b3e6ad053 | 2026-10-24T11:30:00Z | 27c6b990-4be4-4950-aa3b-af4342f30d56 | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | CANDIDATE | UNREVIEWED | e6aeb1685e7d… | 05ba83bdfb8b… | | |
| 73 | 58158 | openfootball:fixture:9352b9096ab680a272f9 | 2026-10-24T14:00:00Z | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | CANDIDATE | UNREVIEWED | 594d3f56557c… | 134cb1ed31fe… | | |
| 74 | 58159 | openfootball:fixture:cd2566c3bd11409de313 | 2026-10-24T14:00:00Z | 021b8bc7-32bb-4fc2-833e-a245d2980070 | afc8affa-f823-454d-baee-826ec761f2d0 | CANDIDATE | UNREVIEWED | 2b33955521f5… | 0bfc2251315a… | | |
| 75 | 58160 | openfootball:fixture:1733d254a1e71e3b7b2f | 2026-10-24T16:30:00Z | f1210eff-2509-47ba-8c90-4bc33a994ef6 | a882d16d-3a5d-4b19-b005-185ddaa41b72 | CANDIDATE | UNREVIEWED | 4ab84c108662… | 370eb983fa71… | | |
| 76 | 73474 | openfootball:fixture:2f0928074360c7438515 | 2026-10-25T14:00:00Z | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | CANDIDATE | UNREVIEWED | eb4408ed7c66… | 8b95f6b808a0… | | |
| 77 | 73475 | openfootball:fixture:5a84bce8e4102013fa4d | 2026-10-25T14:00:00Z | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | CANDIDATE | UNREVIEWED | 1c77ee868165… | 1f0012404e03… | | |
| 78 | 73476 | openfootball:fixture:8c5da50bd2572aaf13ea | 2026-10-25T14:00:00Z | 375866db-1985-4698-8112-d0c5c3eabd5c | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | CANDIDATE | UNREVIEWED | 5b0d0c3242fe… | d40c06040828… | | |
| 79 | 73477 | openfootball:fixture:2013bd7ce36f204d3405 | 2026-10-25T14:00:00Z | aae54070-cca9-43e6-a53d-0236b354d981 | 2e32061a-41e1-484f-adfc-8e0194e912e2 | CANDIDATE | UNREVIEWED | 54b5c9e6134b… | e7bbdd5d1ad9… | | |
| 80 | 73489 | openfootball:fixture:3843e892e3638c1e2e5a | 2026-10-25T16:30:00Z | 40ad2706-a8fb-4570-899d-7ec17f342586 | d735df4f-891a-406f-a165-0f78885c2089 | CANDIDATE | UNREVIEWED | 10ca7ede2d06… | 94f72a34beac… | | |
| 81 | 73536 | openfootball:fixture:fe5fbfcfa60ad4571a28 | 2026-10-31T12:30:00Z | f1210eff-2509-47ba-8c90-4bc33a994ef6 | 375866db-1985-4698-8112-d0c5c3eabd5c | CANDIDATE | UNREVIEWED | d8bd1e4a53e4… | 388b9840a187… | | |
| 82 | 73553 | openfootball:fixture:19b6df4f9be4bc212e0f | 2026-10-31T15:00:00Z | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | 7378b76c-0d65-4793-b75a-0758da540ccf | CANDIDATE | UNREVIEWED | c90da6ad05f7… | 4961b245db22… | | |
| 83 | 73554 | openfootball:fixture:99474d1026d058e85fae | 2026-10-31T15:00:00Z | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | CANDIDATE | UNREVIEWED | 44bcf53857f7… | 24f069ecb546… | | |
| 84 | 73555 | openfootball:fixture:d477486a39c2efaf6514 | 2026-10-31T15:00:00Z | 021b8bc7-32bb-4fc2-833e-a245d2980070 | 40ad2706-a8fb-4570-899d-7ec17f342586 | CANDIDATE | UNREVIEWED | f00b6abd25bb… | 0702abbf23d6… | | |
| 85 | 73556 | openfootball:fixture:f92d73d6e972b60ffa71 | 2026-10-31T15:00:00Z | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | 0b503094-f942-433f-8daa-355e4ace4912 | CANDIDATE | UNREVIEWED | ed70a5b062c5… | 78333e567fc2… | | |
| 86 | 73557 | openfootball:fixture:25f3028a373ba549f27d | 2026-10-31T15:00:00Z | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | d735df4f-891a-406f-a165-0f78885c2089 | CANDIDATE | UNREVIEWED | 2bac0ce9b3ad… | a461fd09d47a… | | |
| 87 | 73571 | openfootball:fixture:78900890deaf1af35853 | 2026-10-31T17:30:00Z | a882d16d-3a5d-4b19-b005-185ddaa41b72 | aae54070-cca9-43e6-a53d-0236b354d981 | CANDIDATE | UNREVIEWED | 02e0e4b13936… | deeb69deb6bd… | | |
| 88 | 73582 | openfootball:fixture:fc781b9f7095b050df68 | 2026-10-31T20:00:00Z | 27c6b990-4be4-4950-aa3b-af4342f30d56 | afc8affa-f823-454d-baee-826ec761f2d0 | CANDIDATE | UNREVIEWED | 326140006a02… | b434abf7b49b… | | |
| 89 | 73602 | openfootball:fixture:e3710b8c530c93e5dfbb | 2026-11-01T16:30:00Z | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | CANDIDATE | UNREVIEWED | 449c2a53ae4e… | 5710d4a11ab3… | | |
| 90 | 73617 | openfootball:fixture:2834e1b2eb4a27c7f908 | 2026-11-02T20:00:00Z | 2e32061a-41e1-484f-adfc-8e0194e912e2 | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | CANDIDATE | UNREVIEWED | 9f2b524cc73e… | 6c856aa3e0b7… | | |
| 91 | 73698 | openfootball:fixture:8ca92ba139314bc7f4f5 | 2026-11-06T20:00:00Z | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | 021b8bc7-32bb-4fc2-833e-a245d2980070 | BLOCKED | UNREVIEWED | 4d5fb0bb12c4… | 1e8b4c6f0c45… | | |
| 92 | 73704 | openfootball:fixture:33883b33a6ce1b9b5467 | 2026-11-07T12:30:00Z | d735df4f-891a-406f-a165-0f78885c2089 | a882d16d-3a5d-4b19-b005-185ddaa41b72 | BLOCKED | UNREVIEWED | 0817b5e74f49… | 02c37bb463be… | | |
| 93 | 73722 | openfootball:fixture:640f36eb1a178f71b895 | 2026-11-07T15:00:00Z | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | CANDIDATE | UNREVIEWED | 26ecd69cefd4… | c80e90b29961… | | |
| 94 | 73723 | openfootball:fixture:7027edf88d1c52b1ca26 | 2026-11-07T15:00:00Z | afc8affa-f823-454d-baee-826ec761f2d0 | 2e32061a-41e1-484f-adfc-8e0194e912e2 | CANDIDATE | UNREVIEWED | dea250d101a6… | e796c77396fe… | | |
| 95 | 73737 | openfootball:fixture:1695ddcfb8129fdff5fc | 2026-11-07T17:30:00Z | 0b503094-f942-433f-8daa-355e4ace4912 | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | BLOCKED | UNREVIEWED | e90a64c211db… | 549960a759ea… | | |
| 96 | 108972 | openfootball:fixture:d911187685f8e6a205c7 | 2026-11-08T14:00:00Z | 7378b76c-0d65-4793-b75a-0758da540ccf | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | BLOCKED | UNREVIEWED | 7f164986adae… | 39a0e67870a2… | | |
| 97 | 108973 | openfootball:fixture:f90a5103b807579f0a7c | 2026-11-08T14:00:00Z | 40ad2706-a8fb-4570-899d-7ec17f342586 | f1210eff-2509-47ba-8c90-4bc33a994ef6 | BLOCKED | UNREVIEWED | 4289ca76d384… | 60fa71f27da6… | | |
| 98 | 108974 | openfootball:fixture:88d52c114b8dec1fe0cd | 2026-11-08T14:00:00Z | aae54070-cca9-43e6-a53d-0236b354d981 | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | BLOCKED | UNREVIEWED | 9cddcb459a26… | 98a76d453de3… | | |
| 99 | 108975 | openfootball:fixture:50cc29c36c25e8852ddf | 2026-11-08T14:00:00Z | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | BLOCKED | UNREVIEWED | 6458279dc8b3… | cc142db77285… | | |
| 100 | 108985 | openfootball:fixture:3a768f1f0c47231b37f2 | 2026-11-08T16:30:00Z | 375866db-1985-4698-8112-d0c5c3eabd5c | 27c6b990-4be4-4950-aa3b-af4342f30d56 | BLOCKED | UNREVIEWED | 3ae09945e903… | eec02b98c873… | | |
| 101 | 109208 | openfootball:fixture:c5ec7b1ed3546bcc82bd | 2026-11-21T12:30:00Z | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | afc8affa-f823-454d-baee-826ec761f2d0 | BLOCKED | UNREVIEWED | fae1075e7073… | 99d9c94d2665… | | |
| 102 | 109228 | openfootball:fixture:c50e80f67f9d56a1a0de | 2026-11-21T15:00:00Z | a882d16d-3a5d-4b19-b005-185ddaa41b72 | 7378b76c-0d65-4793-b75a-0758da540ccf | CANDIDATE | UNREVIEWED | a64707dc96a4… | 57cc5665e3f5… | | |
| 103 | 109229 | openfootball:fixture:869b96a8cd9cce38e7d5 | 2026-11-21T15:00:00Z | 27c6b990-4be4-4950-aa3b-af4342f30d56 | 40ad2706-a8fb-4570-899d-7ec17f342586 | CANDIDATE | UNREVIEWED | 8e247e9dde04… | ec525eb9e462… | | |
| 104 | 109230 | openfootball:fixture:d1edd034ea9152a9fd8d | 2026-11-21T15:00:00Z | 021b8bc7-32bb-4fc2-833e-a245d2980070 | aae54070-cca9-43e6-a53d-0236b354d981 | CANDIDATE | UNREVIEWED | 96c5825786d4… | cc378277962e… | | |
| 105 | 109231 | openfootball:fixture:ab7bf8cbe13ed93ddb94 | 2026-11-21T15:00:00Z | f1210eff-2509-47ba-8c90-4bc33a994ef6 | d735df4f-891a-406f-a165-0f78885c2089 | CANDIDATE | UNREVIEWED | 23e069bf771d… | 7e5fd3c7558f… | | |
| 106 | 109232 | openfootball:fixture:851d4e16cd6aa0ac09cd | 2026-11-21T15:00:00Z | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | 0b503094-f942-433f-8daa-355e4ace4912 | CANDIDATE | UNREVIEWED | 301568b067b9… | 3a24734c4a2d… | | |
| 107 | 109246 | openfootball:fixture:db0ee9ca04d3db21c338 | 2026-11-21T17:30:00Z | 2e32061a-41e1-484f-adfc-8e0194e912e2 | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | BLOCKED | UNREVIEWED | 95af71c8efca… | 9f2b50172395… | | |
| 108 | 109270 | openfootball:fixture:9d045c3fe48d48620b96 | 2026-11-22T14:00:00Z | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | BLOCKED | UNREVIEWED | 14ad74a02e63… | 06ae3f83e7fc… | | |
| 109 | 109277 | openfootball:fixture:4e96277e715af0be1b49 | 2026-11-22T16:30:00Z | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | 375866db-1985-4698-8112-d0c5c3eabd5c | BLOCKED | UNREVIEWED | 75fde0e31cf9… | 1864ac2bf6cd… | | |
| 110 | 109290 | openfootball:fixture:f5970e2893b5a99fddea | 2026-11-23T20:00:00Z | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | BLOCKED | UNREVIEWED | 3f96d12043ca… | d56d4d5c6c00… | | |
| 111 | 109373 | openfootball:fixture:250f6abb7ae29646465b | 2026-11-27T20:00:00Z | 0b503094-f942-433f-8daa-355e4ace4912 | f1210eff-2509-47ba-8c90-4bc33a994ef6 | BLOCKED | UNREVIEWED | b27478ac3b73… | 10eadd3c2173… | | |
| 112 | 109389 | openfootball:fixture:a1641d16dabfef06f4ce | 2026-11-28T15:00:00Z | 375866db-1985-4698-8112-d0c5c3eabd5c | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | CANDIDATE | UNREVIEWED | a49c2b038f6a… | 8be3d0fb2e3a… | | |
| 113 | 109390 | openfootball:fixture:ab7b459c844d8226c1f2 | 2026-11-28T15:00:00Z | d735df4f-891a-406f-a165-0f78885c2089 | 021b8bc7-32bb-4fc2-833e-a245d2980070 | CANDIDATE | UNREVIEWED | 1d1efe227216… | 86a6651b9a3f… | | |
| 114 | 109402 | openfootball:fixture:dcf243872b804a3a5dcc | 2026-11-28T17:30:00Z | 7378b76c-0d65-4793-b75a-0758da540ccf | 27c6b990-4be4-4950-aa3b-af4342f30d56 | BLOCKED | UNREVIEWED | 8d557f8f7867… | ede462eb810b… | | |
| 115 | 109412 | openfootball:fixture:7c1014c3d3122a0d4de5 | 2026-11-29T12:00:00Z | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | BLOCKED | UNREVIEWED | d798084a2140… | 358a47520615… | | |
| 116 | 109421 | openfootball:fixture:df64bcee05743b2fe78e | 2026-11-29T14:05:00Z | 40ad2706-a8fb-4570-899d-7ec17f342586 | a882d16d-3a5d-4b19-b005-185ddaa41b72 | BLOCKED | UNREVIEWED | 018a05faf6aa… | 660dd49131f8… | | |
| 117 | 109422 | openfootball:fixture:78244c97dee0194d031d | 2026-11-29T14:05:00Z | afc8affa-f823-454d-baee-826ec761f2d0 | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | BLOCKED | UNREVIEWED | 0f53ba43eb8a… | 4f94388ad5a5… | | |
| 118 | 109423 | openfootball:fixture:65eb8431b4429f0687f8 | 2026-11-29T14:05:00Z | aae54070-cca9-43e6-a53d-0236b354d981 | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | BLOCKED | UNREVIEWED | 370b1fc5c7e7… | ff15fcbf0ec4… | | |
| 119 | 109424 | openfootball:fixture:e0f4980852ab3014ef81 | 2026-11-29T14:05:00Z | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | 2e32061a-41e1-484f-adfc-8e0194e912e2 | BLOCKED | UNREVIEWED | e9da4cfdfcf2… | 73f9508f03cd… | | |
| 120 | 109428 | openfootball:fixture:474984890a112b17b6b8 | 2026-11-29T16:30:00Z | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | BLOCKED | UNREVIEWED | ad20860d7577… | 09eae3b729bc… | | |
| 121 | 109459 | openfootball:fixture:5fa23b07b1efa5a3e82b | 2026-12-01T20:00:00Z | 021b8bc7-32bb-4fc2-833e-a245d2980070 | 7378b76c-0d65-4793-b75a-0758da540ccf | BLOCKED | UNREVIEWED | b67d6d951bfe… | 19c2ff0fe6c8… | | |
| 122 | 109460 | openfootball:fixture:11c7b418d19d6f2b9c4b | 2026-12-02T19:30:00Z | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | d735df4f-891a-406f-a165-0f78885c2089 | BLOCKED | UNREVIEWED | 9827a2399457… | 65107c169d4f… | | |
| 123 | 109461 | openfootball:fixture:9c2fc7a837db77f58990 | 2026-12-02T19:30:00Z | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | 40ad2706-a8fb-4570-899d-7ec17f342586 | BLOCKED | UNREVIEWED | ca8f6abf9cef… | 0f0324e4e06d… | | |
| 124 | 109462 | openfootball:fixture:7bbbbc758ade08aea7b5 | 2026-12-02T19:30:00Z | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | 0b503094-f942-433f-8daa-355e4ace4912 | BLOCKED | UNREVIEWED | c0eb6d0e04c7… | 982b53333c09… | | |
| 125 | 109463 | openfootball:fixture:9783b44cfd138bc93dca | 2026-12-02T19:30:00Z | f1210eff-2509-47ba-8c90-4bc33a994ef6 | aae54070-cca9-43e6-a53d-0236b354d981 | BLOCKED | UNREVIEWED | fd771b9d4f10… | f09f83f09522… | | |
| 126 | 109464 | openfootball:fixture:b55fd1996cdd40864109 | 2026-12-02T20:15:00Z | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | BLOCKED | UNREVIEWED | 11c27b18350b… | f69e468ff26e… | | |
| 127 | 109465 | openfootball:fixture:e28212aee187b18cd0ed | 2026-12-02T20:15:00Z | 27c6b990-4be4-4950-aa3b-af4342f30d56 | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | BLOCKED | UNREVIEWED | 190c160e9bff… | e8bf8e8d8159… | | |
| 128 | 109466 | openfootball:fixture:e50e3e839c999c9b663a | 2026-12-02T20:15:00Z | 2e32061a-41e1-484f-adfc-8e0194e912e2 | 375866db-1985-4698-8112-d0c5c3eabd5c | BLOCKED | UNREVIEWED | 1dca964cf4d5… | fe96ddad7860… | | |
| 129 | 109467 | openfootball:fixture:365d53ab8742f5973690 | 2026-12-02T20:15:00Z | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | BLOCKED | UNREVIEWED | edd424b5b10a… | fec197efa979… | | |
| 130 | 109468 | openfootball:fixture:b4e713c154aa07277ed8 | 2026-12-03T20:00:00Z | a882d16d-3a5d-4b19-b005-185ddaa41b72 | afc8affa-f823-454d-baee-826ec761f2d0 | BLOCKED | UNREVIEWED | 4bb9ec074cfc… | 1e1969094531… | | |
| 131 | 109478 | openfootball:fixture:5a82ad6f2da13bfabbb9 | 2026-12-05T12:30:00Z | f1210eff-2509-47ba-8c90-4bc33a994ef6 | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | BLOCKED | UNREVIEWED | 0af649d6be1f… | b54fa42f9baa… | | |
| 132 | 109489 | openfootball:fixture:930a3817e0b195963143 | 2026-12-05T15:00:00Z | 375866db-1985-4698-8112-d0c5c3eabd5c | 021b8bc7-32bb-4fc2-833e-a245d2980070 | CANDIDATE | UNREVIEWED | f0b8ee611106… | 8d765a3cbcda… | | |
| 133 | 109490 | openfootball:fixture:60cf8f63bbed1108a417 | 2026-12-05T15:00:00Z | d735df4f-891a-406f-a165-0f78885c2089 | 7378b76c-0d65-4793-b75a-0758da540ccf | CANDIDATE | UNREVIEWED | d67b6a43e895… | 3da517419eb0… | | |
| 134 | 109491 | openfootball:fixture:ebbd28e9c83468916f35 | 2026-12-05T15:00:00Z | 27c6b990-4be4-4950-aa3b-af4342f30d56 | aae54070-cca9-43e6-a53d-0236b354d981 | CANDIDATE | UNREVIEWED | 814a250c622a… | 31c7bc271939… | | |
| 135 | 109492 | openfootball:fixture:ecf4e8118c0457b1d9e2 | 2026-12-05T15:00:00Z | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | CANDIDATE | UNREVIEWED | ebf2c6c6e93e… | 74d59e6bc757… | | |
| 136 | 109502 | openfootball:fixture:e02008966ddde183abd8 | 2026-12-05T17:30:00Z | 0b503094-f942-433f-8daa-355e4ace4912 | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | BLOCKED | UNREVIEWED | b9be10985389… | 6597c6798e10… | | |
| 137 | 109511 | openfootball:fixture:cfc48fb38bc5fea8cbea | 2026-12-05T20:00:00Z | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | BLOCKED | UNREVIEWED | a56d581d0ee8… | aa783efdd1ad… | | |
| 138 | 109534 | openfootball:fixture:49972be2a4d35cc4d1d4 | 2026-12-06T14:00:00Z | 2e32061a-41e1-484f-adfc-8e0194e912e2 | 40ad2706-a8fb-4570-899d-7ec17f342586 | BLOCKED | UNREVIEWED | 8d84bc9fd7cf… | f2a320a9716c… | | |
| 139 | 109535 | openfootball:fixture:c77d646bd8c5f8a5cfe4 | 2026-12-06T14:00:00Z | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | afc8affa-f823-454d-baee-826ec761f2d0 | BLOCKED | UNREVIEWED | 9eafe2791519… | 89e0b0647b8f… | | |
| 140 | 109540 | openfootball:fixture:f5d93e70ecdb55227191 | 2026-12-06T16:30:00Z | a882d16d-3a5d-4b19-b005-185ddaa41b72 | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | BLOCKED | UNREVIEWED | f27ba3d4e091… | 33788cb942de… | | |
| 141 | 109663 | openfootball:fixture:a614ad212f9d8e049c8f | 2026-12-12T15:00:00Z | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | d735df4f-891a-406f-a165-0f78885c2089 | CANDIDATE | UNREVIEWED | 1274ed4b1a7e… | 1376ff8f13ac… | | |
| 142 | 109664 | openfootball:fixture:9794203d4c9637baaeaa | 2026-12-12T15:00:00Z | 7378b76c-0d65-4793-b75a-0758da540ccf | 2e32061a-41e1-484f-adfc-8e0194e912e2 | CANDIDATE | UNREVIEWED | d68a4279a5b5… | 15a59378bea0… | | |
| 143 | 109665 | openfootball:fixture:fd4f1865933a47c20543 | 2026-12-12T15:00:00Z | afc8affa-f823-454d-baee-826ec761f2d0 | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | CANDIDATE | UNREVIEWED | e0a58b613b84… | 259f6ad8242a… | | |
| 144 | 109676 | openfootball:fixture:ac1fe453b8f43c6bf05f | 2026-12-12T17:30:00Z | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | f1210eff-2509-47ba-8c90-4bc33a994ef6 | BLOCKED | UNREVIEWED | b3d901f9b353… | c66d5d24329e… | | |
| 145 | 109705 | openfootball:fixture:94b04d48b34c1b4e90a0 | 2026-12-13T14:00:00Z | 40ad2706-a8fb-4570-899d-7ec17f342586 | 0b503094-f942-433f-8daa-355e4ace4912 | BLOCKED | UNREVIEWED | 9518a3b122e6… | 2285e5ff9d25… | | |
| 146 | 109706 | openfootball:fixture:b53b2e9e3de550b8b852 | 2026-12-13T14:00:00Z | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | BLOCKED | UNREVIEWED | 8c1ab3924639… | 1ca7eac21ffe… | | |
| 147 | 109707 | openfootball:fixture:9cfdb3a5fd8b1547b76a | 2026-12-13T14:00:00Z | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | BLOCKED | UNREVIEWED | 2e9caf8ed7d2… | d84f7506b2e6… | | |
| 148 | 109714 | openfootball:fixture:36e59710c857387defd2 | 2026-12-13T16:30:00Z | 021b8bc7-32bb-4fc2-833e-a245d2980070 | 27c6b990-4be4-4950-aa3b-af4342f30d56 | BLOCKED | UNREVIEWED | 667115ada5a4… | 36376c14664b… | | |
| 149 | 109717 | openfootball:fixture:eff20abaa70421e0ee39 | 2026-12-13T19:00:00Z | aae54070-cca9-43e6-a53d-0236b354d981 | 375866db-1985-4698-8112-d0c5c3eabd5c | BLOCKED | UNREVIEWED | dde4e1d4fc85… | 5e93f11289c6… | | |
| 150 | 109745 | openfootball:fixture:369169a25207b92d1565 | 2026-12-14T20:00:00Z | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | a882d16d-3a5d-4b19-b005-185ddaa41b72 | BLOCKED | UNREVIEWED | 9262e87118f3… | dc7481ab882a… | | |
| 151 | 109768 | openfootball:fixture:58ec163a2ba9fa6504f7 | 2026-12-19T12:30:00Z | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | 2e32061a-41e1-484f-adfc-8e0194e912e2 | BLOCKED | UNREVIEWED | 3c9c2d92bfee… | e079d6fc40e1… | | |
| 152 | 109780 | openfootball:fixture:a2a93f9b1d5caa468cf2 | 2026-12-19T15:00:00Z | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | 021b8bc7-32bb-4fc2-833e-a245d2980070 | CANDIDATE | UNREVIEWED | 1f4eac17aa70… | cba86f6da907… | | |
| 153 | 109781 | openfootball:fixture:ac3b2ce28045b3a86447 | 2026-12-20T14:00:00Z | 0b503094-f942-433f-8daa-355e4ace4912 | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | BLOCKED | UNREVIEWED | 9bab37621b6f… | 87b43b153aa6… | | |
| 154 | 109782 | openfootball:fixture:4ba80aae4617a4811db5 | 2026-12-19T15:00:00Z | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | CANDIDATE | UNREVIEWED | 576c371dd102… | ad5ac397ee76… | | |
| 155 | 109783 | openfootball:fixture:52647cb6ba20c23bef72 | 2026-12-19T15:00:00Z | d735df4f-891a-406f-a165-0f78885c2089 | afc8affa-f823-454d-baee-826ec761f2d0 | CANDIDATE | UNREVIEWED | 9496ae256128… | 01eeb0a9543a… | | |
| 156 | 109792 | openfootball:fixture:8980afb167b7ded748da | 2026-12-19T17:30:00Z | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | a882d16d-3a5d-4b19-b005-185ddaa41b72 | BLOCKED | UNREVIEWED | 142d53c3caf7… | a5258d082351… | | |
| 157 | 109816 | openfootball:fixture:349eb6064f036e5d261b | 2026-12-20T14:00:00Z | 40ad2706-a8fb-4570-899d-7ec17f342586 | aae54070-cca9-43e6-a53d-0236b354d981 | BLOCKED | UNREVIEWED | 38c7c109a235… | f0adf2f32774… | | |
| 158 | 109817 | openfootball:fixture:085086ceb89d0c340810 | 2026-12-20T14:00:00Z | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | 7378b76c-0d65-4793-b75a-0758da540ccf | BLOCKED | UNREVIEWED | 1270e44d3587… | 6c15b1c1f4cd… | | |
| 159 | 109820 | openfootball:fixture:20c194fb8c6197bc8471 | 2026-12-20T16:30:00Z | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | 375866db-1985-4698-8112-d0c5c3eabd5c | BLOCKED | UNREVIEWED | af644b9cf9cd… | 21ee81582fa4… | | |
| 160 | 109844 | openfootball:fixture:bcaf54fa515c953bdaf0 | 2026-12-21T20:00:00Z | f1210eff-2509-47ba-8c90-4bc33a994ef6 | 27c6b990-4be4-4950-aa3b-af4342f30d56 | BLOCKED | UNREVIEWED | 3de897d41cb9… | 7de3ba64c832… | | |
| 161 | 109845 | openfootball:fixture:abee084e24a2c08ae4be | 2026-12-26T12:30:00Z | 27c6b990-4be4-4950-aa3b-af4342f30d56 | d735df4f-891a-406f-a165-0f78885c2089 | CANDIDATE | UNREVIEWED | 57d5d2b2ae28… | 4c75b596c7bb… | | |
| 162 | 109848 | openfootball:fixture:099f0aecfee1796caf71 | 2026-12-26T15:00:00Z | a882d16d-3a5d-4b19-b005-185ddaa41b72 | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | CANDIDATE | UNREVIEWED | 25b7cd9f52fb… | a7af708b199c… | | |
| 163 | 109849 | openfootball:fixture:43cbd9d4026d8317cb62 | 2026-12-26T15:00:00Z | afc8affa-f823-454d-baee-826ec761f2d0 | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | CANDIDATE | UNREVIEWED | d1e4dadd7e24… | 747e0e957b97… | | |
| 164 | 109850 | openfootball:fixture:aafd9a0aea76ef213adc | 2026-12-26T15:00:00Z | 7378b76c-0d65-4793-b75a-0758da540ccf | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | CANDIDATE | UNREVIEWED | 2c42b34bb29c… | c89c7a623dc1… | | |
| 165 | 109851 | openfootball:fixture:f0bf9e2da9b3a7880379 | 2026-12-26T15:00:00Z | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | 40ad2706-a8fb-4570-899d-7ec17f342586 | CANDIDATE | UNREVIEWED | 3dfc0742f10e… | 0b5b8b639b29… | | |
| 166 | 109863 | openfootball:fixture:3466bfe88f5c6393fb22 | 2026-12-26T17:30:00Z | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | CANDIDATE | UNREVIEWED | ce2c4470bac3… | 3a7063a104f0… | | |
| 167 | 109864 | openfootball:fixture:765680c4f88925aa9b2d | 2026-12-26T20:00:00Z | 2e32061a-41e1-484f-adfc-8e0194e912e2 | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | CANDIDATE | UNREVIEWED | 9240db6d9502… | d8374314d957… | | |
| 168 | 109866 | openfootball:fixture:252c5d4dabe7f0dbf60e | 2026-12-27T14:00:00Z | 021b8bc7-32bb-4fc2-833e-a245d2980070 | f1210eff-2509-47ba-8c90-4bc33a994ef6 | CANDIDATE | UNREVIEWED | d861bacf058d… | af2a92762316… | | |
| 169 | 109875 | openfootball:fixture:4003897be10e9b4eae1d | 2026-12-27T16:30:00Z | 375866db-1985-4698-8112-d0c5c3eabd5c | 0b503094-f942-433f-8daa-355e4ace4912 | CANDIDATE | UNREVIEWED | d5e92c0b48f9… | 4774c6b6fdae… | | |
| 170 | 109877 | openfootball:fixture:a4ee2ae2452a841bd7ec | 2026-12-27T19:00:00Z | aae54070-cca9-43e6-a53d-0236b354d981 | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | CANDIDATE | UNREVIEWED | 93d839648c15… | cfc268cc2af5… | | |
| 171 | 109879 | openfootball:fixture:7df8ff2390cd34fb2779 | 2026-12-29T19:30:00Z | a882d16d-3a5d-4b19-b005-185ddaa41b72 | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | CANDIDATE | UNREVIEWED | 4a77f774193e… | 8857e221ef8f… | | |
| 172 | 109880 | openfootball:fixture:b86fb3e5fdb7c566a748 | 2026-12-29T19:30:00Z | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | d735df4f-891a-406f-a165-0f78885c2089 | CANDIDATE | UNREVIEWED | 6be8338d1dd5… | 1fd3c0c60025… | | |
| 173 | 109891 | openfootball:fixture:7a1fbbd57e7a2e8c94f3 | 2026-12-29T20:15:00Z | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | CANDIDATE | UNREVIEWED | 32c7b1018b48… | 0da7a043807e… | | |
| 174 | 109893 | openfootball:fixture:d64d5e967b8539b1d1c3 | 2026-12-30T19:30:00Z | 021b8bc7-32bb-4fc2-833e-a245d2980070 | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | CANDIDATE | UNREVIEWED | a19c901fc862… | 2c268c1ee090… | | |
| 175 | 109894 | openfootball:fixture:47129fb4cd823e0df91a | 2026-12-30T19:30:00Z | 2e32061a-41e1-484f-adfc-8e0194e912e2 | 0b503094-f942-433f-8daa-355e4ace4912 | CANDIDATE | UNREVIEWED | db0929c01cc4… | 33e27e5399a0… | | |
| 176 | 109895 | openfootball:fixture:9b60b22dcc55dec53b12 | 2026-12-30T19:30:00Z | 375866db-1985-4698-8112-d0c5c3eabd5c | 40ad2706-a8fb-4570-899d-7ec17f342586 | CANDIDATE | UNREVIEWED | 62ceb3300fba… | 7c3066a3fce2… | | |
| 177 | 109896 | openfootball:fixture:cc40272978a8d7f4a5bf | 2026-12-30T19:30:00Z | afc8affa-f823-454d-baee-826ec761f2d0 | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | CANDIDATE | UNREVIEWED | 238bf4d50a76… | ba97e0c7ee48… | | |
| 178 | 109897 | openfootball:fixture:db97e50043c0a6529a6d | 2026-12-30T19:30:00Z | aae54070-cca9-43e6-a53d-0236b354d981 | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | CANDIDATE | UNREVIEWED | cbf19773242d… | dab54dc612be… | | |
| 179 | 109898 | openfootball:fixture:c32ed84f319fb5080238 | 2026-12-30T20:15:00Z | 7378b76c-0d65-4793-b75a-0758da540ccf | f1210eff-2509-47ba-8c90-4bc33a994ef6 | CANDIDATE | UNREVIEWED | e7d7b28be236… | fa48ec5a599c… | | |
| 180 | 109899 | openfootball:fixture:58001c741e70d73d5dec | 2026-12-30T20:15:00Z | 27c6b990-4be4-4950-aa3b-af4342f30d56 | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | CANDIDATE | UNREVIEWED | 5130bc7c39ca… | 555dd00d3425… | | |
| 181 | 109912 | openfootball:fixture:50d349cf57fb042b6353 | 2027-01-01T20:00:00Z | d735df4f-891a-406f-a165-0f78885c2089 | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | CANDIDATE | UNREVIEWED | 9fbc8f1c6176… | 1c8a2f4d0f27… | | |
| 182 | 109914 | openfootball:fixture:0a8f176db7a368408eab | 2027-01-02T12:30:00Z | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | 375866db-1985-4698-8112-d0c5c3eabd5c | CANDIDATE | UNREVIEWED | 20e50e52c754… | 602f2a6ada7a… | | |
| 183 | 109917 | openfootball:fixture:96392b16a904776056ae | 2027-01-02T15:00:00Z | 40ad2706-a8fb-4570-899d-7ec17f342586 | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | CANDIDATE | UNREVIEWED | 2c303afe0cdb… | 57a1abe1d0e8… | | |
| 184 | 109918 | openfootball:fixture:b1490d566328cc0c1825 | 2027-01-02T15:00:00Z | 0b503094-f942-433f-8daa-355e4ace4912 | afc8affa-f823-454d-baee-826ec761f2d0 | CANDIDATE | UNREVIEWED | 9a56c2ead443… | 4947a6597764… | | |
| 185 | 109919 | openfootball:fixture:609218f977b5e1fac7b6 | 2027-01-02T15:00:00Z | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | 021b8bc7-32bb-4fc2-833e-a245d2980070 | CANDIDATE | UNREVIEWED | 519b97da09e8… | e5ec3d22d90d… | | |
| 186 | 109920 | openfootball:fixture:b891b0be032d71e825e1 | 2027-01-02T15:00:00Z | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | aae54070-cca9-43e6-a53d-0236b354d981 | CANDIDATE | UNREVIEWED | 36f7b0ce2745… | 73cea2d6a2a1… | | |
| 187 | 109921 | openfootball:fixture:3e727e729a5c56362e40 | 2027-01-02T15:00:00Z | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | 7378b76c-0d65-4793-b75a-0758da540ccf | CANDIDATE | UNREVIEWED | 48c4574009d2… | e696ce402d01… | | |
| 188 | 109925 | openfootball:fixture:d72595e0753f55360429 | 2027-01-02T17:30:00Z | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | 27c6b990-4be4-4950-aa3b-af4342f30d56 | CANDIDATE | UNREVIEWED | 15871f0c39ed… | 48f7a1d63701… | | |
| 189 | 109945 | openfootball:fixture:51fbfa80200f7ca8c553 | 2027-01-03T14:00:00Z | f1210eff-2509-47ba-8c90-4bc33a994ef6 | 2e32061a-41e1-484f-adfc-8e0194e912e2 | CANDIDATE | UNREVIEWED | 587c83718801… | 9ad8a7377dd0… | | |
| 190 | 109947 | openfootball:fixture:9db79fb31c5987d46c01 | 2027-01-03T16:30:00Z | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | a882d16d-3a5d-4b19-b005-185ddaa41b72 | CANDIDATE | UNREVIEWED | d261066f71d4… | 58e1d4bc99d5… | | |
| 191 | 109974 | openfootball:fixture:b7b0e772f301570f46f3 | 2027-01-05T19:30:00Z | 0b503094-f942-433f-8daa-355e4ace4912 | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | CANDIDATE | UNREVIEWED | eb30c847238b… | 6ca910193b27… | | |
| 192 | 109975 | openfootball:fixture:4838a5f5a336c07f0eb3 | 2027-01-05T19:30:00Z | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | 27c6b990-4be4-4950-aa3b-af4342f30d56 | CANDIDATE | UNREVIEWED | 8219eef88f18… | 51909fe3d37c… | | |
| 193 | 109976 | openfootball:fixture:95dc0940e9d9af13b801 | 2027-01-05T19:30:00Z | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | CANDIDATE | UNREVIEWED | 98affda6d532… | 2828d15b510e… | | |
| 194 | 109977 | openfootball:fixture:7291127e170ba68451ac | 2027-01-05T19:30:00Z | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | CANDIDATE | UNREVIEWED | 175ca03bab78… | 31bc88059b3b… | | |
| 195 | 109979 | openfootball:fixture:0dbb1edf1cae28fcb0bd | 2027-01-05T20:15:00Z | 40ad2706-a8fb-4570-899d-7ec17f342586 | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | CANDIDATE | UNREVIEWED | d269fce5855d… | 27d84d6cc0ff… | | |
| 196 | 109984 | openfootball:fixture:1fe4a19dc912fae10cf3 | 2027-01-06T19:30:00Z | 7378b76c-0d65-4793-b75a-0758da540ccf | 021b8bc7-32bb-4fc2-833e-a245d2980070 | CANDIDATE | UNREVIEWED | 2f26c32e948f… | ee254d4b4d53… | | |
| 197 | 109985 | openfootball:fixture:bc39cb52ddb47378a556 | 2027-01-06T19:30:00Z | afc8affa-f823-454d-baee-826ec761f2d0 | a882d16d-3a5d-4b19-b005-185ddaa41b72 | CANDIDATE | UNREVIEWED | aa74da5d29ce… | fa56f9659822… | | |
| 198 | 109986 | openfootball:fixture:b0413fc75cdf4d5c85c3 | 2027-01-06T19:30:00Z | aae54070-cca9-43e6-a53d-0236b354d981 | f1210eff-2509-47ba-8c90-4bc33a994ef6 | CANDIDATE | UNREVIEWED | 7e3d6c15350e… | 0ff680374606… | | |
| 199 | 109988 | openfootball:fixture:b01a7f1285fc6a44bfbd | 2027-01-06T20:15:00Z | d735df4f-891a-406f-a165-0f78885c2089 | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | CANDIDATE | UNREVIEWED | 59b5638f6ed9… | 4baa080af534… | | |
| 200 | 109992 | openfootball:fixture:a9d6ab117f29e2de6156 | 2027-01-07T20:00:00Z | 375866db-1985-4698-8112-d0c5c3eabd5c | 2e32061a-41e1-484f-adfc-8e0194e912e2 | CANDIDATE | UNREVIEWED | ad5f947c8607… | de340582ec4a… | | |
| 201 | 110084 | openfootball:fixture:97e8aea98af21364b0d9 | 2027-01-16T15:00:00Z | 2e32061a-41e1-484f-adfc-8e0194e912e2 | afc8affa-f823-454d-baee-826ec761f2d0 | CANDIDATE | UNREVIEWED | d732fa572930… | a2006746d302… | | |
| 202 | 110085 | openfootball:fixture:5b13f0afb36e430da0ba | 2027-01-16T15:00:00Z | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | 0b503094-f942-433f-8daa-355e4ace4912 | CANDIDATE | UNREVIEWED | 51a2722b58c8… | d5e0f280b276… | | |
| 203 | 110086 | openfootball:fixture:a9d2583f68f722fe8111 | 2027-01-16T15:00:00Z | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | CANDIDATE | UNREVIEWED | f0d039339004… | 05df17c932dd… | | |
| 204 | 110087 | openfootball:fixture:a738fc5e6859c3bbda8a | 2027-01-16T15:00:00Z | 021b8bc7-32bb-4fc2-833e-a245d2980070 | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | CANDIDATE | UNREVIEWED | 4e37d41eb700… | e3015d2363be… | | |
| 205 | 110088 | openfootball:fixture:3d4f20a33e5560cefaee | 2027-01-16T15:00:00Z | 27c6b990-4be4-4950-aa3b-af4342f30d56 | 375866db-1985-4698-8112-d0c5c3eabd5c | CANDIDATE | UNREVIEWED | f132cb3d2666… | c11b48cf3a9c… | | |
| 206 | 110089 | openfootball:fixture:3f144b2ae3f9b6978bf6 | 2027-01-16T15:00:00Z | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | 7378b76c-0d65-4793-b75a-0758da540ccf | CANDIDATE | UNREVIEWED | eeded9fab696… | 0bb4960e8011… | | |
| 207 | 110090 | openfootball:fixture:f867e6ab481e66391878 | 2027-01-16T15:00:00Z | a882d16d-3a5d-4b19-b005-185ddaa41b72 | d735df4f-891a-406f-a165-0f78885c2089 | CANDIDATE | UNREVIEWED | a76e03f479df… | d9ec2b59bc3d… | | |
| 208 | 110091 | openfootball:fixture:96350fc4e04f6e495187 | 2027-01-16T15:00:00Z | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | aae54070-cca9-43e6-a53d-0236b354d981 | CANDIDATE | UNREVIEWED | 91cbab49a8e6… | 287a02867f57… | | |
| 209 | 110092 | openfootball:fixture:3c2e346733ee588a9311 | 2027-01-16T15:00:00Z | f1210eff-2509-47ba-8c90-4bc33a994ef6 | 40ad2706-a8fb-4570-899d-7ec17f342586 | CANDIDATE | UNREVIEWED | 14ec87d41081… | e2a746ef7c38… | | |
| 210 | 110093 | openfootball:fixture:f915ad40f8d3f426af5d | 2027-01-16T15:00:00Z | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | CANDIDATE | UNREVIEWED | 8d0891750216… | e0905e58bab0… | | |
| 211 | 110234 | openfootball:fixture:48ad97e0a3766c6585bb | 2027-01-23T15:00:00Z | 0b503094-f942-433f-8daa-355e4ace4912 | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | CANDIDATE | UNREVIEWED | 28f3644a6e03… | f8d0bd8f239d… | | |
| 212 | 110235 | openfootball:fixture:d5eab3a96c3ccfe1e2c7 | 2027-01-23T15:00:00Z | 375866db-1985-4698-8112-d0c5c3eabd5c | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | CANDIDATE | UNREVIEWED | 5691dbefff20… | cbe612f5de0c… | | |
| 213 | 110236 | openfootball:fixture:b41fbfaf9cba2e8ad1b4 | 2027-01-23T15:00:00Z | afc8affa-f823-454d-baee-826ec761f2d0 | 27c6b990-4be4-4950-aa3b-af4342f30d56 | CANDIDATE | UNREVIEWED | 82ec0d3f06b4… | f755f4804be0… | | |
| 214 | 110237 | openfootball:fixture:011e25e549f0aa2db690 | 2027-01-23T15:00:00Z | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | 2e32061a-41e1-484f-adfc-8e0194e912e2 | CANDIDATE | UNREVIEWED | 3e67f96fca4c… | b0c2b0846c42… | | |
| 215 | 110238 | openfootball:fixture:2f46fe3c5ff9042825e8 | 2027-01-23T15:00:00Z | 40ad2706-a8fb-4570-899d-7ec17f342586 | 021b8bc7-32bb-4fc2-833e-a245d2980070 | CANDIDATE | UNREVIEWED | 3bd6654b4b22… | db06aabaf25c… | | |
| 216 | 110239 | openfootball:fixture:aaaebe9859d4741f4b92 | 2027-01-23T15:00:00Z | d735df4f-891a-406f-a165-0f78885c2089 | f1210eff-2509-47ba-8c90-4bc33a994ef6 | CANDIDATE | UNREVIEWED | 59e5b7dc5368… | f858d6ef92f4… | | |
| 217 | 110240 | openfootball:fixture:a61635680ef634063e6b | 2027-01-23T15:00:00Z | 7378b76c-0d65-4793-b75a-0758da540ccf | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | CANDIDATE | UNREVIEWED | 2b7075826bea… | 86718859d0c7… | | |
| 218 | 110241 | openfootball:fixture:b7beecc33a09fb2624d2 | 2027-01-23T15:00:00Z | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | CANDIDATE | UNREVIEWED | 688fa77bcf37… | bd4832f091b1… | | |
| 219 | 110242 | openfootball:fixture:363dbf11d2a2215f078d | 2027-01-23T15:00:00Z | aae54070-cca9-43e6-a53d-0236b354d981 | a882d16d-3a5d-4b19-b005-185ddaa41b72 | CANDIDATE | UNREVIEWED | 3141725fca9f… | f4f362c82add… | | |
| 220 | 110243 | openfootball:fixture:c8cb06fa250cca5649ca | 2027-01-23T15:00:00Z | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | CANDIDATE | UNREVIEWED | 583f2864c4ac… | 24c0d6ac588b… | | |
| 221 | 110391 | openfootball:fixture:7534ff2d03c1d57e4e68 | 2027-01-30T15:00:00Z | 2e32061a-41e1-484f-adfc-8e0194e912e2 | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | CANDIDATE | UNREVIEWED | 6fc259baccc4… | e8e4465227c9… | | |
| 222 | 110392 | openfootball:fixture:dce86bb23c145a3d4369 | 2027-01-30T15:00:00Z | f1210eff-2509-47ba-8c90-4bc33a994ef6 | 0b503094-f942-433f-8daa-355e4ace4912 | CANDIDATE | UNREVIEWED | 367d08bdd7aa… | f3a784e306c9… | | |
| 223 | 110393 | openfootball:fixture:50ea7ce180b7c5c3be02 | 2027-01-30T15:00:00Z | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | 375866db-1985-4698-8112-d0c5c3eabd5c | CANDIDATE | UNREVIEWED | 87d799ebb129… | b00a6c84beaf… | | |
| 224 | 110394 | openfootball:fixture:ec40b20c227cdf4d5118 | 2027-01-30T15:00:00Z | 27c6b990-4be4-4950-aa3b-af4342f30d56 | 7378b76c-0d65-4793-b75a-0758da540ccf | CANDIDATE | UNREVIEWED | c30c7dc8dd15… | 6c0ab23e598c… | | |
| 225 | 110395 | openfootball:fixture:8472352f27ea572223c6 | 2027-01-30T15:00:00Z | a882d16d-3a5d-4b19-b005-185ddaa41b72 | 40ad2706-a8fb-4570-899d-7ec17f342586 | CANDIDATE | UNREVIEWED | 387924038ed5… | 4cfe002ec76a… | | |
| 226 | 110396 | openfootball:fixture:a43699099b02010e2e15 | 2027-01-30T15:00:00Z | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | CANDIDATE | UNREVIEWED | 9df8d951a30a… | bcdb8f028d29… | | |
| 227 | 110397 | openfootball:fixture:2f46ee01dae94fac18a0 | 2027-01-30T15:00:00Z | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | CANDIDATE | UNREVIEWED | fed0596c04ef… | a33cb6ff1ab0… | | |
| 228 | 110398 | openfootball:fixture:dea908e3c14e8843c9b6 | 2027-01-30T15:00:00Z | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | aae54070-cca9-43e6-a53d-0236b354d981 | CANDIDATE | UNREVIEWED | 01d8c22ebcda… | 607f76e6ca5e… | | |
| 229 | 110399 | openfootball:fixture:f1d87d0f172f66550089 | 2027-01-30T15:00:00Z | 021b8bc7-32bb-4fc2-833e-a245d2980070 | d735df4f-891a-406f-a165-0f78885c2089 | CANDIDATE | UNREVIEWED | b32aadc9c023… | 2af68db9d475… | | |
| 230 | 110400 | openfootball:fixture:a6092543e8ac01d08fbf | 2027-01-30T15:00:00Z | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | afc8affa-f823-454d-baee-826ec761f2d0 | CANDIDATE | UNREVIEWED | 008cbf7f220b… | 9617f5b44394… | | |
| 231 | 110489 | openfootball:fixture:354c84d4cae280d2ef79 | 2027-02-06T15:00:00Z | 40ad2706-a8fb-4570-899d-7ec17f342586 | 27c6b990-4be4-4950-aa3b-af4342f30d56 | CANDIDATE | UNREVIEWED | a3fbc8de73ac… | 0cfaf138cdbb… | | |
| 232 | 110490 | openfootball:fixture:1345202577a9ad2561f0 | 2027-02-06T15:00:00Z | d735df4f-891a-406f-a165-0f78885c2089 | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | CANDIDATE | UNREVIEWED | 41ec2f3709ca… | 7a7060c47b20… | | |
| 233 | 110491 | openfootball:fixture:5b3dad980731312b07dd | 2027-02-06T15:00:00Z | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | CANDIDATE | UNREVIEWED | bb5f2b94d05b… | 4759107d2011… | | |
| 234 | 110492 | openfootball:fixture:b316d5c179cdf848ae97 | 2027-02-06T15:00:00Z | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | CANDIDATE | UNREVIEWED | 0417baf66e7f… | 972c9fff1d86… | | |
| 235 | 110493 | openfootball:fixture:dd21c9c6d9fef2468369 | 2027-02-06T15:00:00Z | 0b503094-f942-433f-8daa-355e4ace4912 | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | CANDIDATE | UNREVIEWED | a9c8facb6a25… | 4c6ac8ada7aa… | | |
| 236 | 110494 | openfootball:fixture:dd892e2bd2d3c6448b13 | 2027-02-06T15:00:00Z | 375866db-1985-4698-8112-d0c5c3eabd5c | f1210eff-2509-47ba-8c90-4bc33a994ef6 | CANDIDATE | UNREVIEWED | f2f758f678ab… | 09f739c3253e… | | |
| 237 | 110495 | openfootball:fixture:c983e73c7dccf9ccc349 | 2027-02-06T15:00:00Z | 7378b76c-0d65-4793-b75a-0758da540ccf | a882d16d-3a5d-4b19-b005-185ddaa41b72 | CANDIDATE | UNREVIEWED | 0c8149acbe32… | 0c457f893dff… | | |
| 238 | 110496 | openfootball:fixture:a7e290cce5c8209a3be1 | 2027-02-06T15:00:00Z | afc8affa-f823-454d-baee-826ec761f2d0 | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | CANDIDATE | UNREVIEWED | 3450a049f699… | c5bcabe4e63c… | | |
| 239 | 110497 | openfootball:fixture:0fdfacb32c35adbfdb2b | 2027-02-06T15:00:00Z | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | 2e32061a-41e1-484f-adfc-8e0194e912e2 | CANDIDATE | UNREVIEWED | e11f6110dfad… | 15b501119a61… | | |
| 240 | 110498 | openfootball:fixture:feb4485b0c11b8b8ae42 | 2027-02-06T15:00:00Z | aae54070-cca9-43e6-a53d-0236b354d981 | 021b8bc7-32bb-4fc2-833e-a245d2980070 | CANDIDATE | UNREVIEWED | ed9594f76bf0… | 1f9a4455ed79… | | |
| 241 | 110579 | openfootball:fixture:80fb43d2459ed80c3ba5 | 2027-02-10T20:00:00Z | 7378b76c-0d65-4793-b75a-0758da540ccf | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | CANDIDATE | UNREVIEWED | 3515175ac81b… | 16b6345458d9… | | |
| 242 | 110580 | openfootball:fixture:c56639f18e72638e56a1 | 2027-02-10T20:00:00Z | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | d735df4f-891a-406f-a165-0f78885c2089 | CANDIDATE | UNREVIEWED | 79c63318de56… | 7ab7714c2d9a… | | |
| 243 | 110581 | openfootball:fixture:36398e935e350d911ff6 | 2027-02-10T20:00:00Z | aae54070-cca9-43e6-a53d-0236b354d981 | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | CANDIDATE | UNREVIEWED | 91c5e446aa71… | d3974cc12d4c… | | |
| 244 | 110582 | openfootball:fixture:3ae50ba8286ce00172ee | 2027-02-10T20:00:00Z | a882d16d-3a5d-4b19-b005-185ddaa41b72 | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | CANDIDATE | UNREVIEWED | 49094eee3a1a… | 333624bf1c3f… | | |
| 245 | 110583 | openfootball:fixture:eb2064af9552d9646dae | 2027-02-10T20:00:00Z | 2e32061a-41e1-484f-adfc-8e0194e912e2 | f1210eff-2509-47ba-8c90-4bc33a994ef6 | CANDIDATE | UNREVIEWED | 219ed40962ce… | 375d5b774fa9… | | |
| 246 | 110584 | openfootball:fixture:5a5bf7304ec301f2b4f0 | 2027-02-10T20:00:00Z | 375866db-1985-4698-8112-d0c5c3eabd5c | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | CANDIDATE | UNREVIEWED | 7d254c79a0cf… | 2d7ca1226e3a… | | |
| 247 | 110585 | openfootball:fixture:38c5bbfdd05795e0d20d | 2027-02-10T20:00:00Z | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | 40ad2706-a8fb-4570-899d-7ec17f342586 | CANDIDATE | UNREVIEWED | 62e5d52e8944… | b6b827c5f487… | | |
| 248 | 110586 | openfootball:fixture:6fe460c13948922468a2 | 2027-02-10T20:00:00Z | afc8affa-f823-454d-baee-826ec761f2d0 | 0b503094-f942-433f-8daa-355e4ace4912 | CANDIDATE | UNREVIEWED | 71d306444f82… | 021f803d35ae… | | |
| 249 | 110587 | openfootball:fixture:7074920434eb180e7446 | 2027-02-10T20:00:00Z | 021b8bc7-32bb-4fc2-833e-a245d2980070 | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | CANDIDATE | UNREVIEWED | 950830d7cccc… | bfea20e08df7… | | |
| 250 | 110588 | openfootball:fixture:13f6111f09bed27cbefb | 2027-02-10T20:00:00Z | 27c6b990-4be4-4950-aa3b-af4342f30d56 | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | CANDIDATE | UNREVIEWED | 59e380beb614… | 4993a0a792d0… | | |
| 251 | 110699 | openfootball:fixture:eece3032c3cfea6f49b3 | 2027-02-20T15:00:00Z | 40ad2706-a8fb-4570-899d-7ec17f342586 | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | CANDIDATE | UNREVIEWED | 26d895342afa… | b0e05552d902… | | |
| 252 | 110700 | openfootball:fixture:1d2c05140e1834085edb | 2027-02-20T15:00:00Z | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | CANDIDATE | UNREVIEWED | b5bc75ea624d… | aa36c4988e9f… | | |
| 253 | 110701 | openfootball:fixture:0fe8386d296a02ae5fc0 | 2027-02-20T15:00:00Z | f1210eff-2509-47ba-8c90-4bc33a994ef6 | 7378b76c-0d65-4793-b75a-0758da540ccf | CANDIDATE | UNREVIEWED | e5689019bde9… | 43f210a2ff3c… | | |
| 254 | 110702 | openfootball:fixture:389b828bb9f7b7eeaeb9 | 2027-02-20T15:00:00Z | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | afc8affa-f823-454d-baee-826ec761f2d0 | CANDIDATE | UNREVIEWED | 9b1682b2849d… | f1c3a63019d0… | | |
| 255 | 110703 | openfootball:fixture:cb2d032790ef33954362 | 2027-02-20T15:00:00Z | 0b503094-f942-433f-8daa-355e4ace4912 | 375866db-1985-4698-8112-d0c5c3eabd5c | CANDIDATE | UNREVIEWED | aaa35baf7772… | 6ee3864c88c3… | | |
| 256 | 110704 | openfootball:fixture:4f328e85ff4ec3855b8b | 2027-02-20T15:00:00Z | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | 2e32061a-41e1-484f-adfc-8e0194e912e2 | CANDIDATE | UNREVIEWED | 71c0aa8328c5… | b9b13473fc8d… | | |
| 257 | 110705 | openfootball:fixture:55fc6396d3ee3c7d34f2 | 2027-02-20T15:00:00Z | d735df4f-891a-406f-a165-0f78885c2089 | 27c6b990-4be4-4950-aa3b-af4342f30d56 | CANDIDATE | UNREVIEWED | d3e310367574… | 8e065e727d7e… | | |
| 258 | 110706 | openfootball:fixture:5bfd08494838ce7879a4 | 2027-02-20T15:00:00Z | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | a882d16d-3a5d-4b19-b005-185ddaa41b72 | CANDIDATE | UNREVIEWED | c0d1430f3aa6… | 4edd03f6e677… | | |
| 259 | 110707 | openfootball:fixture:65c92d1c0c2ad2bd53ab | 2027-02-20T15:00:00Z | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | 021b8bc7-32bb-4fc2-833e-a245d2980070 | CANDIDATE | UNREVIEWED | 26d218ea9dac… | c18a8ec2d849… | | |
| 260 | 110708 | openfootball:fixture:011a38878e88fd39d3b4 | 2027-02-20T15:00:00Z | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | aae54070-cca9-43e6-a53d-0236b354d981 | CANDIDATE | UNREVIEWED | 698ff493c7d2… | 408009873ed8… | | |
| 261 | 110798 | openfootball:fixture:da3a78f6bbf05582bfd5 | 2027-02-27T15:00:00Z | 375866db-1985-4698-8112-d0c5c3eabd5c | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | CANDIDATE | UNREVIEWED | 32283c1d48fd… | c5c14d637b31… | | |
| 262 | 110799 | openfootball:fixture:e851ad0edd449ac40c3c | 2027-02-27T15:00:00Z | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | CANDIDATE | UNREVIEWED | c9a3ec80c158… | 9c6904e6f135… | | |
| 263 | 110800 | openfootball:fixture:28d55d64e757c1557c5e | 2027-02-27T15:00:00Z | afc8affa-f823-454d-baee-826ec761f2d0 | d735df4f-891a-406f-a165-0f78885c2089 | CANDIDATE | UNREVIEWED | 662db0d4efa9… | 3369684e3361… | | |
| 264 | 110801 | openfootball:fixture:bf368272b45fc48a1eaf | 2027-02-27T15:00:00Z | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | 0b503094-f942-433f-8daa-355e4ace4912 | CANDIDATE | UNREVIEWED | cd854343f0ea… | 1b04884aaed4… | | |
| 265 | 110802 | openfootball:fixture:996e6aeec0a77494605c | 2027-02-27T15:00:00Z | aae54070-cca9-43e6-a53d-0236b354d981 | 40ad2706-a8fb-4570-899d-7ec17f342586 | CANDIDATE | UNREVIEWED | d42da5eb8ad2… | eebd0f4081c8… | | |
| 266 | 110803 | openfootball:fixture:45b9a5faca95571406e4 | 2027-02-27T15:00:00Z | a882d16d-3a5d-4b19-b005-185ddaa41b72 | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | CANDIDATE | UNREVIEWED | 74f1e4109b3d… | 2efb08c138bf… | | |
| 267 | 110804 | openfootball:fixture:be2e39d51decbfbea7db | 2027-02-27T15:00:00Z | 2e32061a-41e1-484f-adfc-8e0194e912e2 | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | CANDIDATE | UNREVIEWED | 503eef04199c… | d0c17b92e7a9… | | |
| 268 | 110805 | openfootball:fixture:72debad6012e33ea9b45 | 2027-02-27T15:00:00Z | 7378b76c-0d65-4793-b75a-0758da540ccf | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | CANDIDATE | UNREVIEWED | 63146805c58d… | f063d85dcc8c… | | |
| 269 | 110806 | openfootball:fixture:de88024047787858e027 | 2027-02-27T15:00:00Z | 021b8bc7-32bb-4fc2-833e-a245d2980070 | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | CANDIDATE | UNREVIEWED | ec8570c9c188… | 6d590fb4332f… | | |
| 270 | 110807 | openfootball:fixture:2baf4ee897ba61320d2a | 2027-02-27T15:00:00Z | 27c6b990-4be4-4950-aa3b-af4342f30d56 | f1210eff-2509-47ba-8c90-4bc33a994ef6 | CANDIDATE | UNREVIEWED | 2ad062ddf14f… | 111e46a5fb26… | | |
| 271 | 110910 | openfootball:fixture:e532f4d3784f19e673d0 | 2027-03-03T20:00:00Z | d735df4f-891a-406f-a165-0f78885c2089 | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | CANDIDATE | UNREVIEWED | dfb0c9f8aa8f… | b9c6ad0f8f2f… | | |
| 272 | 110911 | openfootball:fixture:6766bb5564e627c6a3a1 | 2027-03-03T20:00:00Z | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | afc8affa-f823-454d-baee-826ec761f2d0 | CANDIDATE | UNREVIEWED | 6ce74541c51e… | 705a1a0725fc… | | |
| 273 | 110912 | openfootball:fixture:03f73c0abe6bc7820d97 | 2027-03-03T20:00:00Z | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | aae54070-cca9-43e6-a53d-0236b354d981 | CANDIDATE | UNREVIEWED | 97f5623ebd1f… | a672af7804a2… | | |
| 274 | 110913 | openfootball:fixture:c4fc5c8c1d8c8d6571f1 | 2027-03-03T20:00:00Z | 40ad2706-a8fb-4570-899d-7ec17f342586 | 375866db-1985-4698-8112-d0c5c3eabd5c | CANDIDATE | UNREVIEWED | 36e68a4fe49d… | 77c8cd538940… | | |
| 275 | 110914 | openfootball:fixture:640e8edea5defc0dace5 | 2027-03-03T20:00:00Z | 0b503094-f942-433f-8daa-355e4ace4912 | 2e32061a-41e1-484f-adfc-8e0194e912e2 | CANDIDATE | UNREVIEWED | e760d912abea… | 6eab8391b314… | | |
| 276 | 110915 | openfootball:fixture:2ef8507a81ce66129a45 | 2027-03-03T20:00:00Z | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | CANDIDATE | UNREVIEWED | f455878516ca… | e1a3584eae17… | | |
| 277 | 110916 | openfootball:fixture:108df5d3d3a26ab00574 | 2027-03-03T20:00:00Z | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | 27c6b990-4be4-4950-aa3b-af4342f30d56 | CANDIDATE | UNREVIEWED | bc0658d5b61e… | 1a894e2d6a8b… | | |
| 278 | 110917 | openfootball:fixture:8102793f7e42a70239fc | 2027-03-03T20:00:00Z | f1210eff-2509-47ba-8c90-4bc33a994ef6 | 021b8bc7-32bb-4fc2-833e-a245d2980070 | CANDIDATE | UNREVIEWED | c34a4a440989… | 1fbef7e87dc2… | | |
| 279 | 110918 | openfootball:fixture:a84a4780df385cbdc26e | 2027-03-03T20:00:00Z | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | 7378b76c-0d65-4793-b75a-0758da540ccf | CANDIDATE | UNREVIEWED | d52f181875fd… | 8d5c8700f242… | | |
| 280 | 110919 | openfootball:fixture:98eaeccd27656f7ab00d | 2027-03-03T20:00:00Z | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | a882d16d-3a5d-4b19-b005-185ddaa41b72 | CANDIDATE | UNREVIEWED | 5ae2624344d1… | 19383706cf1d… | | |
| 281 | 111036 | openfootball:fixture:785264cc7c550e26bc4f | 2027-03-13T15:00:00Z | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | 7378b76c-0d65-4793-b75a-0758da540ccf | CANDIDATE | UNREVIEWED | 46eb053ef09b… | e90e12b5bcb5… | | |
| 282 | 111037 | openfootball:fixture:bee89fc3839ae42e01a1 | 2027-03-13T15:00:00Z | aae54070-cca9-43e6-a53d-0236b354d981 | afc8affa-f823-454d-baee-826ec761f2d0 | CANDIDATE | UNREVIEWED | 93fd7fcb8ac6… | 2f000bd6cdfc… | | |
| 283 | 111038 | openfootball:fixture:b692c88c3aab27c79867 | 2027-03-13T15:00:00Z | 021b8bc7-32bb-4fc2-833e-a245d2980070 | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | CANDIDATE | UNREVIEWED | 2240884f6b8a… | d56de6d656d3… | | |
| 284 | 111039 | openfootball:fixture:d81dfbc62b1d2e31e39a | 2027-03-13T15:00:00Z | f1210eff-2509-47ba-8c90-4bc33a994ef6 | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | CANDIDATE | UNREVIEWED | c6067a739850… | d0f24a6d97c9… | | |
| 285 | 111040 | openfootball:fixture:c29fad4065838cceec7f | 2027-03-13T15:00:00Z | a882d16d-3a5d-4b19-b005-185ddaa41b72 | 0b503094-f942-433f-8daa-355e4ace4912 | CANDIDATE | UNREVIEWED | cfdadfa62e5b… | 5c9290106f8b… | | |
| 286 | 111041 | openfootball:fixture:6e10f4d643989353cbb7 | 2027-03-13T15:00:00Z | 40ad2706-a8fb-4570-899d-7ec17f342586 | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | CANDIDATE | UNREVIEWED | 0cfb49a64a95… | 4e2270f4c338… | | |
| 287 | 111042 | openfootball:fixture:ccfa10220724968ec9a6 | 2027-03-13T15:00:00Z | 375866db-1985-4698-8112-d0c5c3eabd5c | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | CANDIDATE | UNREVIEWED | 6734f5eca9ad… | 8dde34404566… | | |
| 288 | 111043 | openfootball:fixture:0fe722f7ef9178c96eb8 | 2027-03-13T15:00:00Z | d735df4f-891a-406f-a165-0f78885c2089 | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | CANDIDATE | UNREVIEWED | 269adbae03a9… | ea4321f924a5… | | |
| 289 | 111044 | openfootball:fixture:658cfd4937907e592b8d | 2027-03-13T15:00:00Z | 27c6b990-4be4-4950-aa3b-af4342f30d56 | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | CANDIDATE | UNREVIEWED | 3cd73a34a60b… | 488eaaf869bc… | | |
| 290 | 111045 | openfootball:fixture:959512adf801f9e99ad8 | 2027-03-13T15:00:00Z | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | 2e32061a-41e1-484f-adfc-8e0194e912e2 | CANDIDATE | UNREVIEWED | b09293ca7e57… | 95db86617889… | | |
| 291 | 111147 | openfootball:fixture:8da7449ee734a018a39f | 2027-03-20T15:00:00Z | 0b503094-f942-433f-8daa-355e4ace4912 | 27c6b990-4be4-4950-aa3b-af4342f30d56 | CANDIDATE | UNREVIEWED | 99909569649c… | e2d7ffce64e1… | | |
| 292 | 111148 | openfootball:fixture:0b093210a31aba38b49d | 2027-03-20T15:00:00Z | 2e32061a-41e1-484f-adfc-8e0194e912e2 | d735df4f-891a-406f-a165-0f78885c2089 | CANDIDATE | UNREVIEWED | 83d21eaef502… | 0e439c6acaec… | | |
| 293 | 111149 | openfootball:fixture:accd58f1efdf2994282e | 2027-03-20T15:00:00Z | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | 375866db-1985-4698-8112-d0c5c3eabd5c | CANDIDATE | UNREVIEWED | 1390dacf347b… | c9b25af558c8… | | |
| 294 | 111150 | openfootball:fixture:b151f990574a6b952c80 | 2027-03-20T15:00:00Z | 7378b76c-0d65-4793-b75a-0758da540ccf | aae54070-cca9-43e6-a53d-0236b354d981 | CANDIDATE | UNREVIEWED | 24c76027958b… | b4785d416eef… | | |
| 295 | 111151 | openfootball:fixture:f4836a5538b184badf74 | 2027-03-20T15:00:00Z | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | f1210eff-2509-47ba-8c90-4bc33a994ef6 | CANDIDATE | UNREVIEWED | acafb2b924b1… | ce4d9062ab58… | | |
| 296 | 111152 | openfootball:fixture:4b7163a880ef09be7476 | 2027-03-20T15:00:00Z | afc8affa-f823-454d-baee-826ec761f2d0 | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | CANDIDATE | UNREVIEWED | 65538e423338… | 2d8800e67b10… | | |
| 297 | 111153 | openfootball:fixture:e9b00a2d57ec66286653 | 2027-03-20T15:00:00Z | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | a882d16d-3a5d-4b19-b005-185ddaa41b72 | CANDIDATE | UNREVIEWED | 2fdcd06ef4cc… | c6a5972ac894… | | |
| 298 | 111154 | openfootball:fixture:ebf8405829b819d405e0 | 2027-03-20T15:00:00Z | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | 021b8bc7-32bb-4fc2-833e-a245d2980070 | CANDIDATE | UNREVIEWED | ca254275db46… | dd83de65ff76… | | |
| 299 | 111155 | openfootball:fixture:22f94e09f5a20569829b | 2027-03-20T15:00:00Z | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | CANDIDATE | UNREVIEWED | a51d94944d55… | 2c5c249de592… | | |
| 300 | 111156 | openfootball:fixture:bebb46f26ed7c387b11a | 2027-03-20T15:00:00Z | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | 40ad2706-a8fb-4570-899d-7ec17f342586 | CANDIDATE | UNREVIEWED | 6fbb88d96b26… | 313db9356103… | | |
| 301 | 111358 | openfootball:fixture:9f513db1ebe796fab483 | 2027-04-10T14:00:00Z | 40ad2706-a8fb-4570-899d-7ec17f342586 | 7378b76c-0d65-4793-b75a-0758da540ccf | CANDIDATE | UNREVIEWED | 0f964f2ef70e… | 818d6e9f31ad… | | |
| 302 | 111359 | openfootball:fixture:9ff14f0c243788370d2a | 2027-04-10T14:00:00Z | d735df4f-891a-406f-a165-0f78885c2089 | 0b503094-f942-433f-8daa-355e4ace4912 | CANDIDATE | UNREVIEWED | f3f666f53520… | 88a2b1d96862… | | |
| 303 | 111360 | openfootball:fixture:62efbad3bf9d388f847e | 2027-04-10T14:00:00Z | a882d16d-3a5d-4b19-b005-185ddaa41b72 | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | CANDIDATE | UNREVIEWED | 0b8be04745cc… | a98974ca180e… | | |
| 304 | 111361 | openfootball:fixture:e36d06fba8808c7e1395 | 2027-04-10T14:00:00Z | 375866db-1985-4698-8112-d0c5c3eabd5c | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | CANDIDATE | UNREVIEWED | 8f57ae2cc8de… | 8c9b55138969… | | |
| 305 | 111362 | openfootball:fixture:b59573708ba98eead2bf | 2027-04-10T14:00:00Z | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | 2e32061a-41e1-484f-adfc-8e0194e912e2 | CANDIDATE | UNREVIEWED | 38caa4a19921… | 507e4a79c015… | | |
| 306 | 111363 | openfootball:fixture:60f4594001a1315bea6e | 2027-04-10T14:00:00Z | aae54070-cca9-43e6-a53d-0236b354d981 | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | CANDIDATE | UNREVIEWED | 7b3bc6663e7f… | d26202235f1e… | | |
| 307 | 111364 | openfootball:fixture:56a0c19eb0d50873a4ed | 2027-04-10T14:00:00Z | 021b8bc7-32bb-4fc2-833e-a245d2980070 | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | CANDIDATE | UNREVIEWED | 3aaa36dd275f… | 135a91cd8949… | | |
| 308 | 111365 | openfootball:fixture:f80bb934678018bd8491 | 2027-04-10T14:00:00Z | f1210eff-2509-47ba-8c90-4bc33a994ef6 | afc8affa-f823-454d-baee-826ec761f2d0 | CANDIDATE | UNREVIEWED | 133a4ac5cd15… | 87891e426619… | | |
| 309 | 111366 | openfootball:fixture:1a3ced3ece48db1cf6ef | 2027-04-10T14:00:00Z | 27c6b990-4be4-4950-aa3b-af4342f30d56 | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | CANDIDATE | UNREVIEWED | dadfc7cd0767… | 19103c81387c… | | |
| 310 | 111367 | openfootball:fixture:5286fa0eae33a77f1afe | 2027-04-10T14:00:00Z | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | CANDIDATE | UNREVIEWED | 4feba42e5889… | 49fb4563762a… | | |
| 311 | 111457 | openfootball:fixture:97c84eeec176648072d0 | 2027-04-17T14:00:00Z | 0b503094-f942-433f-8daa-355e4ace4912 | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | CANDIDATE | UNREVIEWED | bed51ad52700… | d971cc5b1f96… | | |
| 312 | 111458 | openfootball:fixture:12b4655ebfe97eb4e130 | 2027-04-17T14:00:00Z | 2e32061a-41e1-484f-adfc-8e0194e912e2 | a882d16d-3a5d-4b19-b005-185ddaa41b72 | CANDIDATE | UNREVIEWED | 5e3192e26233… | 20458d8751a3… | | |
| 313 | 111459 | openfootball:fixture:311d245d4bd74d724d6a | 2027-04-17T14:00:00Z | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | 021b8bc7-32bb-4fc2-833e-a245d2980070 | CANDIDATE | UNREVIEWED | c4bc4f7f1634… | 37a1175e72f1… | | |
| 314 | 111460 | openfootball:fixture:8c9611141113caaf6de5 | 2027-04-17T14:00:00Z | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | CANDIDATE | UNREVIEWED | fa7440e7b87e… | 32897ce37a8c… | | |
| 315 | 111461 | openfootball:fixture:57993b47abf824f7f175 | 2027-04-17T14:00:00Z | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | f1210eff-2509-47ba-8c90-4bc33a994ef6 | CANDIDATE | UNREVIEWED | 46357000931e… | e37653d507f7… | | |
| 316 | 111462 | openfootball:fixture:0efa9bc292d3d933c0cc | 2027-04-17T14:00:00Z | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | 27c6b990-4be4-4950-aa3b-af4342f30d56 | CANDIDATE | UNREVIEWED | b5855f50242f… | ec16462d310c… | | |
| 317 | 111463 | openfootball:fixture:5731e20616d59b21f225 | 2027-04-17T14:00:00Z | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | aae54070-cca9-43e6-a53d-0236b354d981 | CANDIDATE | UNREVIEWED | 1e9a406eea63… | bb2256bc8a3a… | | |
| 318 | 111464 | openfootball:fixture:86a141aa7661bf9e9321 | 2027-04-17T14:00:00Z | 7378b76c-0d65-4793-b75a-0758da540ccf | 375866db-1985-4698-8112-d0c5c3eabd5c | CANDIDATE | UNREVIEWED | 4ff7abf83165… | 8474f5f32cf6… | | |
| 319 | 111465 | openfootball:fixture:53a980c2f4f1f87bb7aa | 2027-04-17T14:00:00Z | afc8affa-f823-454d-baee-826ec761f2d0 | 40ad2706-a8fb-4570-899d-7ec17f342586 | CANDIDATE | UNREVIEWED | 7ae0d00abc98… | c4141d8f6298… | | |
| 320 | 111466 | openfootball:fixture:efc2be7d88172bc54af1 | 2027-04-17T14:00:00Z | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | d735df4f-891a-406f-a165-0f78885c2089 | CANDIDATE | UNREVIEWED | f8e1320befe5… | ca4e769caf72… | | |
| 321 | 111578 | openfootball:fixture:deae6c66a3ba4b7580f5 | 2027-04-24T14:00:00Z | a882d16d-3a5d-4b19-b005-185ddaa41b72 | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | CANDIDATE | UNREVIEWED | 6114385d951a… | 694b322d8623… | | |
| 322 | 111579 | openfootball:fixture:f555536d697d9564d9f0 | 2027-04-24T14:00:00Z | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | afc8affa-f823-454d-baee-826ec761f2d0 | CANDIDATE | UNREVIEWED | 6f84e5112217… | 51f2c54b0a14… | | |
| 323 | 111580 | openfootball:fixture:898c30170d42f248ba4d | 2027-04-24T14:00:00Z | 27c6b990-4be4-4950-aa3b-af4342f30d56 | 021b8bc7-32bb-4fc2-833e-a245d2980070 | CANDIDATE | UNREVIEWED | d5a361ad0fdb… | 9996686eb88a… | | |
| 324 | 111581 | openfootball:fixture:ec5a89e93cf235b90dce | 2027-04-24T14:00:00Z | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | CANDIDATE | UNREVIEWED | 1c13a71ca0b9… | 7f11b2b67b8e… | | |
| 325 | 111582 | openfootball:fixture:fae784f7293b45091a70 | 2027-04-24T14:00:00Z | 0b503094-f942-433f-8daa-355e4ace4912 | 40ad2706-a8fb-4570-899d-7ec17f342586 | CANDIDATE | UNREVIEWED | 001fd649220c… | 53b32bc14e64… | | |
| 326 | 111583 | openfootball:fixture:d7ec1a4e98f9df57e800 | 2027-04-24T14:00:00Z | 2e32061a-41e1-484f-adfc-8e0194e912e2 | 7378b76c-0d65-4793-b75a-0758da540ccf | CANDIDATE | UNREVIEWED | d674d2a8b0c0… | 87671fd05bd8… | | |
| 327 | 111584 | openfootball:fixture:7cddddf74ff32f92b0b1 | 2027-04-24T14:00:00Z | 375866db-1985-4698-8112-d0c5c3eabd5c | aae54070-cca9-43e6-a53d-0236b354d981 | CANDIDATE | UNREVIEWED | 77d821ccfe66… | 2711dfe97aa3… | | |
| 328 | 111585 | openfootball:fixture:de48c5d2f03cfd771517 | 2027-04-24T14:00:00Z | d735df4f-891a-406f-a165-0f78885c2089 | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | CANDIDATE | UNREVIEWED | 2652f3e586e8… | fd1999f3b2a4… | | |
| 329 | 111586 | openfootball:fixture:33f67524dab8e8e65772 | 2027-04-24T14:00:00Z | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | CANDIDATE | UNREVIEWED | bdf72f55a630… | a3c2740fb3c6… | | |
| 330 | 111587 | openfootball:fixture:9fdb70ae5f8268e93c2a | 2027-04-24T14:00:00Z | f1210eff-2509-47ba-8c90-4bc33a994ef6 | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | CANDIDATE | UNREVIEWED | 0702f4c82eca… | dad5b9d5431d… | | |
| 331 | 111679 | openfootball:fixture:2f6e2f3f8f88deefb3b7 | 2027-05-01T14:00:00Z | 40ad2706-a8fb-4570-899d-7ec17f342586 | 2e32061a-41e1-484f-adfc-8e0194e912e2 | CANDIDATE | UNREVIEWED | 62b2c9de0e90… | 31f439781400… | | |
| 332 | 111680 | openfootball:fixture:de8c5378b46fa35f7b8d | 2027-05-01T14:00:00Z | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | f1210eff-2509-47ba-8c90-4bc33a994ef6 | CANDIDATE | UNREVIEWED | 3468c2ae4879… | 51ab30a0aa43… | | |
| 333 | 111681 | openfootball:fixture:42fdb7e1372b07058036 | 2027-05-01T14:00:00Z | 021b8bc7-32bb-4fc2-833e-a245d2980070 | 375866db-1985-4698-8112-d0c5c3eabd5c | CANDIDATE | UNREVIEWED | 4221b5f61265… | 7df96f4a213a… | | |
| 334 | 111682 | openfootball:fixture:f5ce563b9fe8912afb9b | 2027-05-01T14:00:00Z | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | a882d16d-3a5d-4b19-b005-185ddaa41b72 | CANDIDATE | UNREVIEWED | 254fde1650b2… | 6696e54e14f2… | | |
| 335 | 111683 | openfootball:fixture:1f5aa10ec201c675bcc1 | 2027-05-01T14:00:00Z | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | CANDIDATE | UNREVIEWED | 07d9d184b83a… | 092e83fbefde… | | |
| 336 | 111684 | openfootball:fixture:6a2920c9884c04be4e0b | 2027-05-01T14:00:00Z | 7378b76c-0d65-4793-b75a-0758da540ccf | d735df4f-891a-406f-a165-0f78885c2089 | CANDIDATE | UNREVIEWED | 11900b5cf207… | 55daf470ed3b… | | |
| 337 | 111685 | openfootball:fixture:303ceabeeb0d45b72c24 | 2027-05-01T14:00:00Z | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | CANDIDATE | UNREVIEWED | 8354578a339a… | a4386b8b9547… | | |
| 338 | 111686 | openfootball:fixture:7062de98c64f51de77d7 | 2027-05-01T14:00:00Z | afc8affa-f823-454d-baee-826ec761f2d0 | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | CANDIDATE | UNREVIEWED | 0697ad679d79… | 7ce15f55abae… | | |
| 339 | 111687 | openfootball:fixture:725ad5fbdee6584c21e7 | 2027-05-01T14:00:00Z | aae54070-cca9-43e6-a53d-0236b354d981 | 27c6b990-4be4-4950-aa3b-af4342f30d56 | CANDIDATE | UNREVIEWED | 64b17b8af013… | 40cc16440309… | | |
| 340 | 111688 | openfootball:fixture:522fd168a2cf53e86362 | 2027-05-01T14:00:00Z | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | 0b503094-f942-433f-8daa-355e4ace4912 | CANDIDATE | UNREVIEWED | 533232a71b8c… | c3e605066e81… | | |
| 341 | 111748 | openfootball:fixture:2379e4473ed5c1b8847a | 2027-05-08T14:00:00Z | a882d16d-3a5d-4b19-b005-185ddaa41b72 | f1210eff-2509-47ba-8c90-4bc33a994ef6 | CANDIDATE | UNREVIEWED | 6c6bc9d65cb5… | f4dacecdb9db… | | |
| 342 | 111749 | openfootball:fixture:0e756b48ce89da816276 | 2027-05-08T14:00:00Z | 0b503094-f942-433f-8daa-355e4ace4912 | aae54070-cca9-43e6-a53d-0236b354d981 | CANDIDATE | UNREVIEWED | 08c3ac85fcd9… | eeb7b713b868… | | |
| 343 | 111750 | openfootball:fixture:e2c562845049b5af2cf1 | 2027-05-08T14:00:00Z | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | CANDIDATE | UNREVIEWED | 24ae3c8c16d9… | 60cd86e3436a… | | |
| 344 | 111751 | openfootball:fixture:93dc1789ce1b434aa473 | 2027-05-08T14:00:00Z | afc8affa-f823-454d-baee-826ec761f2d0 | 7378b76c-0d65-4793-b75a-0758da540ccf | CANDIDATE | UNREVIEWED | 7334b3f1199d… | 595a3c6a8c06… | | |
| 345 | 111752 | openfootball:fixture:2c7014d3fdebce8bc763 | 2027-05-08T14:00:00Z | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | CANDIDATE | UNREVIEWED | 8984bb0d3402… | 0a17854bf1e1… | | |
| 346 | 111753 | openfootball:fixture:e93ae5687fc99f68a8bc | 2027-05-08T14:00:00Z | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | 40ad2706-a8fb-4570-899d-7ec17f342586 | CANDIDATE | UNREVIEWED | b6d4aacd5945… | b1787cfd9674… | | |
| 347 | 111754 | openfootball:fixture:e66361d221fb1f482524 | 2027-05-08T14:00:00Z | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | 375866db-1985-4698-8112-d0c5c3eabd5c | CANDIDATE | UNREVIEWED | 0f8db2edfb7e… | 11d6779ed310… | | |
| 348 | 111755 | openfootball:fixture:b155a00ab8b5de896a1b | 2027-05-08T14:00:00Z | 2e32061a-41e1-484f-adfc-8e0194e912e2 | 021b8bc7-32bb-4fc2-833e-a245d2980070 | CANDIDATE | UNREVIEWED | 03b3a93b775b… | 1dac1eb71def… | | |
| 349 | 111756 | openfootball:fixture:ecac6ea493c7f10be800 | 2027-05-08T14:00:00Z | d735df4f-891a-406f-a165-0f78885c2089 | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | CANDIDATE | UNREVIEWED | 2ed5528b3cc0… | 2342b327d3f4… | | |
| 350 | 111757 | openfootball:fixture:d70f82fbd3bb0d9c9d58 | 2027-05-08T14:00:00Z | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | 27c6b990-4be4-4950-aa3b-af4342f30d56 | CANDIDATE | UNREVIEWED | 2db29e695203… | 41c1e4fe3d9d… | | |
| 351 | 111845 | openfootball:fixture:5e842b074879d0b34ccd | 2027-05-15T14:00:00Z | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | CANDIDATE | UNREVIEWED | a2155e3b21cc… | 1ecb508d96ce… | | |
| 352 | 111846 | openfootball:fixture:13746b9a76bcaae16a08 | 2027-05-15T14:00:00Z | aae54070-cca9-43e6-a53d-0236b354d981 | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | CANDIDATE | UNREVIEWED | 598ddbd0c498… | bbf808f9ed39… | | |
| 353 | 111847 | openfootball:fixture:95c8d6fb5c57efd27cf3 | 2027-05-15T14:00:00Z | 27c6b990-4be4-4950-aa3b-af4342f30d56 | 2e32061a-41e1-484f-adfc-8e0194e912e2 | CANDIDATE | UNREVIEWED | 89da1b8e6a02… | 7e2ad5d4f5eb… | | |
| 354 | 111848 | openfootball:fixture:a7595863217e022c7fc5 | 2027-05-15T14:00:00Z | 40ad2706-a8fb-4570-899d-7ec17f342586 | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | CANDIDATE | UNREVIEWED | 5bdc3f5a1898… | 50419362c65c… | | |
| 355 | 111849 | openfootball:fixture:5061c9e0e80fcb1607fd | 2027-05-15T14:00:00Z | 375866db-1985-4698-8112-d0c5c3eabd5c | d735df4f-891a-406f-a165-0f78885c2089 | CANDIDATE | UNREVIEWED | f5a009ece1f8… | 8aeda186a972… | | |
| 356 | 111850 | openfootball:fixture:338dddcca20e45ca9ffb | 2027-05-15T14:00:00Z | 7378b76c-0d65-4793-b75a-0758da540ccf | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | CANDIDATE | UNREVIEWED | aecae1569fb6… | 1f1fee8967e1… | | |
| 357 | 111851 | openfootball:fixture:e1ea7823538841f19627 | 2027-05-15T14:00:00Z | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | afc8affa-f823-454d-baee-826ec761f2d0 | CANDIDATE | UNREVIEWED | 6030ff823dfe… | 788be3ccc139… | | |
| 358 | 111852 | openfootball:fixture:86f790b633046490ab7c | 2027-05-15T14:00:00Z | 021b8bc7-32bb-4fc2-833e-a245d2980070 | a882d16d-3a5d-4b19-b005-185ddaa41b72 | CANDIDATE | UNREVIEWED | df84c36c96ca… | 238336a14f11… | | |
| 359 | 111853 | openfootball:fixture:aa925e1985468f6484d3 | 2027-05-15T14:00:00Z | f1210eff-2509-47ba-8c90-4bc33a994ef6 | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | CANDIDATE | UNREVIEWED | 9f567330786b… | 634bc382000f… | | |
| 360 | 111854 | openfootball:fixture:d347f06fe75bb717eb13 | 2027-05-15T14:00:00Z | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | 0b503094-f942-433f-8daa-355e4ace4912 | CANDIDATE | UNREVIEWED | b779fe214dc2… | 2f0de8338eea… | | |
| 361 | 111940 | openfootball:fixture:0d90e38636f47dd31461 | 2027-05-23T14:00:00Z | 0b503094-f942-433f-8daa-355e4ace4912 | 7378b76c-0d65-4793-b75a-0758da540ccf | CANDIDATE | UNREVIEWED | 44d83403780c… | e4d3f9cc8946… | | |
| 362 | 111941 | openfootball:fixture:9de4eff71ef1584af522 | 2027-05-23T14:00:00Z | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | CANDIDATE | UNREVIEWED | 3e715ca07358… | 1af3ecec1312… | | |
| 363 | 111942 | openfootball:fixture:d53b2bf9919a69396aea | 2027-05-23T14:00:00Z | a882d16d-3a5d-4b19-b005-185ddaa41b72 | 375866db-1985-4698-8112-d0c5c3eabd5c | CANDIDATE | UNREVIEWED | d552444f7910… | 3a2e08d9c36b… | | |
| 364 | 111943 | openfootball:fixture:6355d0a9d4636a212e10 | 2027-05-23T14:00:00Z | 2e32061a-41e1-484f-adfc-8e0194e912e2 | aae54070-cca9-43e6-a53d-0236b354d981 | CANDIDATE | UNREVIEWED | 58c8078c696d… | 145cef67a1dd… | | |
| 365 | 111944 | openfootball:fixture:87125945072d5890eb53 | 2027-05-23T14:00:00Z | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | 27c6b990-4be4-4950-aa3b-af4342f30d56 | CANDIDATE | UNREVIEWED | b358f8d876ea… | 968eac2f05cb… | | |
| 366 | 111945 | openfootball:fixture:070f4a8f886dea207f70 | 2027-05-23T14:00:00Z | d735df4f-891a-406f-a165-0f78885c2089 | 40ad2706-a8fb-4570-899d-7ec17f342586 | CANDIDATE | UNREVIEWED | 2d593a5ff959… | 3eac82e580c5… | | |
| 367 | 111946 | openfootball:fixture:2d56ef3a02327f209c98 | 2027-05-23T14:00:00Z | afc8affa-f823-454d-baee-826ec761f2d0 | 021b8bc7-32bb-4fc2-833e-a245d2980070 | CANDIDATE | UNREVIEWED | 6f1653d22205… | 975d9b27321f… | | |
| 368 | 111947 | openfootball:fixture:a5ae32b6090a9de98bd0 | 2027-05-23T14:00:00Z | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | CANDIDATE | UNREVIEWED | a65238423998… | 0f012c6ba0f5… | | |
| 369 | 111948 | openfootball:fixture:db25693acec35380d429 | 2027-05-23T14:00:00Z | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | CANDIDATE | UNREVIEWED | de9646b31fc9… | af9aa5c6a8a9… | | |
| 370 | 111949 | openfootball:fixture:093362b45cc0566cd774 | 2027-05-23T14:00:00Z | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | f1210eff-2509-47ba-8c90-4bc33a994ef6 | CANDIDATE | UNREVIEWED | 2ecadc7ebe61… | d8f23f1d5552… | | |
| 371 | 111999 | openfootball:fixture:5863bda4ba12666b64bf | 2027-05-30T15:00:00Z | 40ad2706-a8fb-4570-899d-7ec17f342586 | 9c85f7e5-719d-40ee-a97f-fedf9886aaaa | CANDIDATE | UNREVIEWED | 146715126086… | 77c1ba3f5a5e… | | |
| 372 | 112000 | openfootball:fixture:26e230155a43f779e87c | 2027-05-30T15:00:00Z | 021b8bc7-32bb-4fc2-833e-a245d2980070 | 0b503094-f942-433f-8daa-355e4ace4912 | CANDIDATE | UNREVIEWED | 20eb533b1638… | 43473cfbe64d… | | |
| 373 | 112001 | openfootball:fixture:e12181976a2db4d0bc17 | 2027-05-30T15:00:00Z | 4e5fff92-ad4c-4915-8500-c42e8fee6be8 | c36313fc-b02a-48a7-bf92-3c0c9ae60dec | CANDIDATE | UNREVIEWED | b137345acb28… | 770e05292d2f… | | |
| 374 | 112002 | openfootball:fixture:87d9d54f331822de9539 | 2027-05-30T15:00:00Z | 375866db-1985-4698-8112-d0c5c3eabd5c | afc8affa-f823-454d-baee-826ec761f2d0 | CANDIDATE | UNREVIEWED | 4872c0292d6f… | 1f9ca32b2ff8… | | |
| 375 | 112003 | openfootball:fixture:2e3a5f1c1a6be6d8c4b1 | 2027-05-30T15:00:00Z | cb2d1b79-11b6-4577-8ce1-eef7d2413436 | bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b | CANDIDATE | UNREVIEWED | fb63cecd0299… | bf604a8333a7… | | |
| 376 | 112004 | openfootball:fixture:f757ba743b3831b1c840 | 2027-05-30T15:00:00Z | 7378b76c-0d65-4793-b75a-0758da540ccf | 9a1b3a22-3f75-4e27-ab05-244db9bcf971 | CANDIDATE | UNREVIEWED | 6d5ef2a73783… | 9500b6e56492… | | |
| 377 | 112005 | openfootball:fixture:d6474f1d2ad33c823dc8 | 2027-05-30T15:00:00Z | 046c6f93-9f0c-431a-9036-bdc3f8a15ece | 2e32061a-41e1-484f-adfc-8e0194e912e2 | CANDIDATE | UNREVIEWED | 6b59ecfaae70… | 829a98a6f9e4… | | |
| 378 | 112006 | openfootball:fixture:77a64bdfa40cc87cf51f | 2027-05-30T15:00:00Z | aae54070-cca9-43e6-a53d-0236b354d981 | d735df4f-891a-406f-a165-0f78885c2089 | CANDIDATE | UNREVIEWED | 4dfa8e495c25… | dd2e40f55889… | | |
| 379 | 112007 | openfootball:fixture:bde0d7d7b70b4ec5c323 | 2027-05-30T15:00:00Z | f1210eff-2509-47ba-8c90-4bc33a994ef6 | a3bd8804-5095-4b91-8e0c-ce10295d2af7 | CANDIDATE | UNREVIEWED | 9368ccbad438… | b3ba8f7833a9… | | |
| 380 | 112008 | openfootball:fixture:d2fdebba52edf3297b1c | 2027-05-30T15:00:00Z | 27c6b990-4be4-4950-aa3b-af4342f30d56 | a882d16d-3a5d-4b19-b005-185ddaa41b72 | CANDIDATE | UNREVIEWED | 86bbd886ab35… | 9ddac60f016c… | | |

## D. Mandatory owner review checklist

For each candidate decision, record the decision only after checking:
1. Exact source-native IDs and namespaces; never compare IDs across providers as if they share a namespace.
2. Both raw source records and their full SHA-256 hashes.
3. Ordered home/away team identity and the exact canonical UUIDs.
4. Competition and season scope evidence.
5. Kickoff provenance. A derived timezone assumption must be explicitly reviewed; date/name similarity is insufficient.
6. Source freshness and whether the source is suitable for the intended use.
7. Duplicate, conflicting, missing, or ambiguous evidence. Leave these on HOLD or BLOCKED.

## E. Technical disposition summary

- Competition crosswalk: 3 candidates; no approvals.
- Season crosswalk: 3 candidates; no approvals.
- 11footy team links: 20 candidates; no approvals.
- Cross-source fixtures: 329 candidates and 51 blocked; no approvals.
- Timezone assumptions: 380 unreviewed in the retained audit.
- App crosswalk and team bridge remain empty; app must continue to reject unapproved mappings.
- The app remains a read-only consumer of the canonical engine registry.
- This worksheet does not authorize production cutover, provider fallback, collection changes, or model-weight changes.

## F. Decision record template

For each reviewed row, the owner should record:
- Owner decision: `APPROVE`, `REJECT`, or `HOLD`
- Owner identity: `github:jacksonader003-ship-it`
- UTC timestamp
- Evidence references reviewed
- Rationale and any unresolved limitations

No owner decision is prefilled in this worksheet.


## D. AI technical recommendations (non-authorizing)

These are technical recommendations only. They are not owner decisions, do not satisfy the authenticated-owner approval requirement, and must not be copied into owner-decision or owner-timestamp fields.

| Queue | Current evidence | AI technical recommendation | Production eligibility |
|---|---|---|---|
| 3 competition crosswalk candidates | Existing evidence lacks an authenticated owner review record for these mappings | HOLD all 3. Reconcile each app-native competition ID to exactly one canonical competition ID and retain the evidence/version used. Then present each exact mapping for owner review. | Not eligible |
| 3 season crosswalk candidates | Candidate season IDs exist, but exact competition-season scope must be confirmed independently | HOLD all 3. Require a valid parent competition mapping, exact season identity, season boundaries and source-native namespace. Do not infer La Liga 2 or 2025/26 scopes absent from the engine catalogue. | Not eligible |
| 20 11footy team-link candidates | Candidate packet contains source IDs, hashes, canonical UUIDs and membership references; archive is dated 24 November 2026 | HOLD all 20. Refresh the source evidence for the intended use, verify each source ID/hash and canonical UUID against current official membership/profile evidence, then retain a row-level review packet. The old archive may support historical audit only, not current fixture selection. | Not eligible |
| 329 cross-source fixture identity candidates | Ordered team pairing and exact stored kickoff comparison exist; all rows rely on an unreviewed OpenFootball timezone interpretation | HOLD all 329. Do not promote until the OpenFootball kickoff timezone is established from source-specific evidence or independently corroborated for the relevant fixture/season, and both team links are approved. Preserve source namespaces and exact source IDs. | Not eligible |
| 51 blocked kickoff conflicts | The retained evidence contains conflicting kickoff values | BLOCK all 51 unless new primary-source evidence resolves each conflict. Never resolve by choosing the preferred provider or by applying an undocumented offset. | Not eligible |
| 380 timezone assumptions | The retained snapshot records timezone assumptions, not source-supplied timezone proof | HOLD all 380 assumptions for review. A competition timezone is not automatically proof of the timezone used by an individual source's naive timestamp. Require provenance and an explicit conversion rule per source/season. | Not eligible |

### Technical execution order

1. Keep every candidate and blocked record outside the production-approved identity registry.
2. Refresh 11footy evidence and verify archive integrity/provenance before using it for any current-scope work.
3. Establish OpenFootball timestamp semantics from source documentation or independent primary evidence; record the result by source and season. Do not assume all historical seasons share the same timezone behavior.
4. Rebuild the cross-source candidate snapshot from the refreshed evidence without a daily fixture ceiling. The number of valid fixtures may be any number, including zero.
5. Re-run duplicate, source-namespace, ordered home/away, kickoff, hash, season-scope and evidence-reference validation.
6. Present the resulting exact mapping records to the authenticated project owner. Only an owner-authenticated review can change mapping status to approved.
7. After approval, verify the app's read-only resolver against the approved registry and run a fresh database-backed parity audit before considering any consumer cutover.

### Non-negotiable safeguards

- Do not strip provider/source prefixes to manufacture identifier equivalence. Compare identifiers within their declared namespaces or use an explicit, evidence-backed crosswalk.
- Do not coerce timezone-naive timestamps to UTC. Preserve the raw value, timezone-awareness state, source provenance and any reviewed conversion separately.
- Do not use a fixture limit in collection, candidate generation, parity auditing or acceptance criteria. An audit may report the actual full scope; it must not silently truncate it.
- Do not populate owner decision, reviewer identity or owner review timestamp on behalf of the owner.
- No app write-back to the engine registry or database. The app remains a read-only consumer.
- No prediction, model-training or ledger activation follows from candidate generation or this worksheet.
