# Forward readiness classification (PR-06)

- Fixtures in horizon: 130
- Status counts: {"BLOCKED": 88, "LIMITED": 42}
- Recoverable blockers: 54
- Unrecoverable or owner-gated blockers: 76

## By competition

| Competition | FULL | LIMITED | BLOCKED |
|---|---:|---:|---:|
| `de-2-bundesliga` | 0 | 0 | 4 |
| `de-bundesliga` | 0 | 4 | 7 |
| `eng-championship` | 0 | 6 | 5 |
| `eng-pl` | 0 | 5 | 5 |
| `eng-premier-league` | 0 | 0 | 3 |
| `es-laliga` | 0 | 6 | 13 |
| `esp-la-liga` | 0 | 0 | 1 |
| `esp-segunda-division` | 0 | 0 | 11 |
| `it-serie-a` | 0 | 8 | 2 |
| `it-serie-b` | 0 | 5 | 5 |
| `nl-eredivisie` | 0 | 5 | 7 |
| `pt-primeira-liga` | 0 | 3 | 10 |
| `saudi-pro-league` | 0 | 0 | 2 |
| `sco-premiership` | 0 | 0 | 6 |
| `tr-super-lig` | 0 | 0 | 7 |

## Deciding reasons

| Reason | Count | Recovery worker | Recoverable |
|---|---:|---|---|
| `INSUFFICIENT_HISTORY` | 19 | none: wait for completed matches | False |
| `READY` | 42 | none: already ready | True |
| `FIXTURE_IDENTITY_UNRESOLVED` | 57 | build-forward-evidence; owner identity approval | False |
| `PACKAGE_READINESS_BLOCKED:home:missing_results` | 5 | complete-football-data; result reconciliation | True |
| `PACKAGE_READINESS_BLOCKED:away:missing_results` | 7 | complete-football-data; result reconciliation | True |

## Fixture decisions

| Fixture | Competition | Status | Deciding reason | Statistics sources |
|---|---|---|---|---|
| `openfootball:fixture:362f42572cac35a203cf` | `eng-championship` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:5216cd17d428734c5c58` | `eng-championship` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json |
| `openfootball:fixture:5567db78e7d117f6931c` | `eng-championship` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:58ec163a2ba9fa6504f7` | `eng-pl` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:c462320ab539bab74579` | `eng-championship` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:f24718792b788669bc6e` | `eng-championship` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `api-ninjas:fixture:8404d870befbcfa2508f` | `es-laliga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `api-ninjas:fixture:8bc4b753db1e00ff41d3` | `esp-segunda-division` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `api-ninjas:fixture:d81ee407d4edbb7c0215` | `tr-super-lig` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `goal-api:fixture:b5a39ce73d19668572e7` | `tr-super-lig` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `goal-api:fixture:e3d187d4b7119b4b3d5a` | `es-laliga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:0d95bdae3c30a7a22506` | `es-laliga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `api-ninjas:fixture:21624f867816b097eb3a` | `it-serie-b` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `official:fixture:081c75a9309bde83c71a` | `it-serie-b` | LIMITED | `READY` | espn, openfootball_football_json |
| `official:fixture:45043c3845f79bdc6b6d` | `it-serie-b` | LIMITED | `READY` | espn, openfootball_football_json |
| `official:fixture:5bd060db14f543983eea` | `it-serie-b` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `official:fixture:61cd271174cc309f8bfe` | `it-serie-b` | LIMITED | `READY` | espn, openfootball_football_json |
| `official:fixture:c290383779c1468a3d53` | `it-serie-b` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:d74073fd17e85f081264` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `api-ninjas:fixture:097e7149c0d14f3ec2f3` | `de-bundesliga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `api-ninjas:fixture:45d6e235a5798d88177e` | `de-bundesliga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:18853377e8b8609f5abf` | `de-bundesliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:877e728616257bded214` | `de-bundesliga` | BLOCKED | `PACKAGE_READINESS_BLOCKED:home:missing_results` | espn, openfootball_football_json |
| `openfootball:fixture:a0786f553282967f5aa0` | `de-bundesliga` | BLOCKED | `PACKAGE_READINESS_BLOCKED:away:missing_results` | espn, openfootball_football_json |
| `openfootball:fixture:be35b0b554febf08fbca` | `de-bundesliga` | BLOCKED | `PACKAGE_READINESS_BLOCKED:home:missing_results` | espn, openfootball_football_json |
| `api-ninjas:fixture:a364789590157f359e49` | `sco-premiership` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `api-ninjas:fixture:bad6726199f4ba921a65` | `sco-premiership` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `api-ninjas:fixture:d8b3a60076d1470bca0c` | `sco-premiership` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `api-ninjas:fixture:f50153078d00c5fff86e` | `sco-premiership` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:0aeb1589970c589dd082` | `eng-championship` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:3b92ffbd83acb2f23e2c` | `eng-championship` | LIMITED | `READY` | espn, football-data-co-uk, openfootball_football_json |
| `openfootball:fixture:4ba80aae4617a4811db5` | `eng-pl` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:52647cb6ba20c23bef72` | `eng-pl` | BLOCKED | `PACKAGE_READINESS_BLOCKED:away:missing_results` | espn, openfootball_football_json |
| `openfootball:fixture:6aa1d9fa036d679e12fc` | `eng-championship` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:9a4738cf3c3de17ab317` | `eng-championship` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:a2a93f9b1d5caa468cf2` | `eng-pl` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:a51877595ede4645b827` | `eng-championship` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:c64ca611066db4b9956a` | `eng-championship` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `api-ninjas:fixture:7a273e8bb49394a01e64` | `esp-segunda-division` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `api-ninjas:fixture:d93b372fc02c2c63c141` | `es-laliga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:e1e4b635caa8a40a5518` | `es-laliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `api-ninjas:fixture:5bb82a271cb9155914ce` | `nl-eredivisie` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `goal-api:fixture:efde773f496aaf6c6313` | `nl-eredivisie` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:1e4b547d870890788252` | `nl-eredivisie` | LIMITED | `READY` | espn, openfootball_football_json |
| `api-ninjas:fixture:63e92d1ea62f3a89194a` | `tr-super-lig` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `official:fixture:77c7bf4751c2d273f5fd` | `it-serie-b` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:62cf5ad33ab028b8632e` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `api-ninjas:fixture:11cc6673ddf829721a7a` | `es-laliga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `api-ninjas:fixture:ab68fdb02a1ac29bd122` | `esp-segunda-division` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `api-ninjas:fixture:b675d06882185c770801` | `eng-premier-league` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `api-ninjas:fixture:e63aec4f60df64587a18` | `esp-segunda-division` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:364c84e4d38efecbfd33` | `es-laliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:8980afb167b7ded748da` | `eng-pl` | BLOCKED | `PACKAGE_READINESS_BLOCKED:home:missing_results` | espn, openfootball_football_json |
| `openfootball:fixture:fa9796f46a7b3b4a5f5b` | `de-bundesliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:f66287b44bf13e21a23e` | `nl-eredivisie` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:ddcac6c2f6ef8baba057` | `pt-primeira-liga` | BLOCKED | `PACKAGE_READINESS_BLOCKED:away:missing_results` | espn, openfootball_football_json |
| `official:fixture:d725c1c6c80c97cd4798` | `it-serie-b` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `api-ninjas:fixture:4a5db44b19a41dd10fa9` | `de-2-bundesliga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:cf54d558033926493963` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `api-ninjas:fixture:0e795bc0a607e7e935b4` | `esp-segunda-division` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `api-ninjas:fixture:d27b91d3da0404da3c58` | `es-laliga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:9d568a713ef9e8739ab2` | `nl-eredivisie` | BLOCKED | `PACKAGE_READINESS_BLOCKED:away:missing_results` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `openfootball:fixture:fbf542a76bc84c4cd1d4` | `es-laliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:ffc890b4ff2d3316b5ca` | `pt-primeira-liga` | BLOCKED | `PACKAGE_READINESS_BLOCKED:away:missing_results` | espn, openfootball_football_json |
| `goal-api:fixture:bbd438b6196c245cdd1d` | `tr-super-lig` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:7d102b0eeb2c13126bb0` | `nl-eredivisie` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:25ca35b23dc088f080e1` | `it-serie-a` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:a398fbdbaa90e5f17f68` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `goal-api:fixture:c2155206ae383dcbb047` | `sco-premiership` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `goal-api:fixture:4486f00bbab2e5b990c1` | `de-2-bundesliga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `goal-api:fixture:65f6eb632dc473e83daa` | `de-2-bundesliga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `goal-api:fixture:9265c968bfb1059afc4c` | `de-2-bundesliga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `goal-api:fixture:74074bf02123700d4614` | `tr-super-lig` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `goal-api:fixture:e6f2795245779e24408a` | `esp-segunda-division` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `goal-api:fixture:fe019920a5cc95b07d39` | `es-laliga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:ba68a5df5dc33be72642` | `es-laliga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:b6a187bfa566eb38f4c8` | `nl-eredivisie` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `goal-api:fixture:fc07b474fe8e5da461c9` | `nl-eredivisie` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:3b9ee71d58caa653318b` | `nl-eredivisie` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json |
| `openfootball:fixture:be377bea78b43548507e` | `nl-eredivisie` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:dc942013aeb88096b43b` | `eng-premier-league` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `official:fixture:647a143675a9e285e195` | `it-serie-b` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:085086ceb89d0c340810` | `eng-pl` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:349eb6064f036e5d261b` | `eng-pl` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:79a2e0071568a2694adf` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `openfootball:fixture:ac3b2ce28045b3a86447` | `eng-pl` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:cf68cd5131a41fa07aa8` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `goal-api:fixture:fd0f998d913211ebc797` | `sco-premiership` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:81fb550ad7a324c41897` | `de-bundesliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `goal-api:fixture:81fcfcbdf50b752bd729` | `esp-segunda-division` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:14e7873c7285a0a86299` | `es-laliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:64d46d699c37288d2a3b` | `pt-primeira-liga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:aeaa6d57f602888a9b59` | `nl-eredivisie` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `goal-api:fixture:7dea837d7c8c1193e196` | `tr-super-lig` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `official:fixture:6334935cc33a51c5ec99` | `it-serie-b` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:1d2940aad11e80a48daf` | `de-bundesliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:20c194fb8c6197bc8471` | `eng-pl` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:d201b181dbe9336ab929` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json |
| `goal-api:fixture:25de606481f336b1a42e` | `esp-segunda-division` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `goal-api:fixture:566fc636bb3e1b05f6cf` | `es-laliga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `goal-api:fixture:569e6ae0d3e90937650b` | `esp-segunda-division` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `goal-api:fixture:d052840ba6c097299767` | `esp-la-liga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:49a6d4055181d00b6ed9` | `es-laliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:ed6db7c0c25ecf5a7adf` | `es-laliga` | BLOCKED | `PACKAGE_READINESS_BLOCKED:away:missing_results` | espn, openfootball_football_json |
| `goal-api:fixture:b90a5ee5b6923e8bf545` | `pt-primeira-liga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:ca8ee4cca8f61c04751b` | `pt-primeira-liga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:0d9b22f54f57a6c80ef3` | `de-bundesliga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:2edc82e5b79033c71ef9` | `de-bundesliga` | BLOCKED | `PACKAGE_READINESS_BLOCKED:home:missing_results` | espn, openfootball_football_json |
| `openfootball:fixture:85bfa9a842838f778b31` | `nl-eredivisie` | LIMITED | `READY` | espn, openfootball_football_json |
| `goal-api:fixture:5c3d09edcd6426f85305` | `it-serie-a` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:120af9c0de897844edf2` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `goal-api:fixture:75d02830d577423616a5` | `esp-segunda-division` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `goal-api:fixture:f9507d3e922af4a2f423` | `es-laliga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:533688a1494f5307fe1a` | `es-laliga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:58221cb162cf3b12a991` | `pt-primeira-liga` | BLOCKED | `PACKAGE_READINESS_BLOCKED:away:missing_results` | espn, openfootball_football_json |
| `goal-api:fixture:f23f19f8d91dc59e8ba8` | `saudi-pro-league` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `goal-api:fixture:a43c36ead317f6ae447e` | `tr-super-lig` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `goal-api:fixture:a495f9066e7db3d29dee` | `saudi-pro-league` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `goal-api:fixture:256edc147e2cd00e3e2d` | `pt-primeira-liga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:e1c2f4975bc8770a4e2e` | `pt-primeira-liga` | LIMITED | `READY` | espn, openfootball_football_json |
| `goal-api:fixture:1dbcf2e032db541f6f93` | `esp-segunda-division` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `goal-api:fixture:843f84f79b287f00e15c` | `eng-premier-league` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `goal-api:fixture:bbab2cfa544b3ed20980` | `es-laliga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:193feb9f8e03de3a0806` | `es-laliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:bcaf54fa515c953bdaf0` | `eng-pl` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:9eb48d67b88a3818d8dd` | `pt-primeira-liga` | BLOCKED | `PACKAGE_READINESS_BLOCKED:home:missing_results` | espn, openfootball_football_json |
| `goal-api:fixture:9397bd36e44a3ebc3ef7` | `pt-primeira-liga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:80014d48fbab34f59281` | `pt-primeira-liga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:4987ba3983027efe1d81` | `pt-primeira-liga` | BLOCKED | `FIXTURE_IDENTITY_UNRESOLVED` | none |
| `openfootball:fixture:cdb2b18bc12d65d70b16` | `pt-primeira-liga` | LIMITED | `READY` | espn, openfootball_football_json |

No model prediction exists. No accuracy, Brier score, log loss or calibration is reported.
