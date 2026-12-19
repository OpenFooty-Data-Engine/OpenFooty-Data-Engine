# Forward readiness classification (PR-06)

- Fixtures in horizon: 108
- Status counts: {"BLOCKED": 61, "LIMITED": 47}
- Recoverable blockers: 47
- Unrecoverable or owner-gated blockers: 61

## By competition

| Competition | FULL | LIMITED | BLOCKED |
|---|---:|---:|---:|
| `de-2-bundesliga` | 0 | 0 | 4 |
| `de-bundesliga` | 0 | 4 | 1 |
| `eng-championship` | 0 | 7 | 5 |
| `eng-pl` | 0 | 9 | 2 |
| `eng-premier-league` | 0 | 0 | 5 |
| `es-laliga` | 0 | 6 | 8 |
| `esp-la-liga` | 0 | 0 | 1 |
| `esp-segunda-division` | 0 | 0 | 9 |
| `it-serie-a` | 0 | 7 | 2 |
| `it-serie-b` | 0 | 2 | 2 |
| `nl-eredivisie` | 0 | 5 | 4 |
| `pt-primeira-liga` | 0 | 7 | 6 |
| `saudi-pro-league` | 0 | 0 | 2 |
| `sco-premiership` | 0 | 0 | 6 |
| `tr-super-lig` | 0 | 0 | 4 |

## Deciding reasons

| Reason | Count | Recovery worker | Recoverable |
|---|---:|---|---|
| `READY` | 47 | none: already ready | True |
| `SCHEDULE_UNCONFIRMED` | 7 | build-forward-evidence; schedule review | False |
| `INSUFFICIENT_HISTORY` | 54 | none: wait for completed matches | False |

## Fixture decisions

| Fixture | Competition | Status | Deciding reason | Statistics sources |
|---|---|---|---|---|
| `official:fixture:77c7bf4751c2d273f5fd` | `it-serie-b` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:62cf5ad33ab028b8632e` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `api-ninjas:fixture:11cc6673ddf829721a7a` | `es-laliga` | BLOCKED | `SCHEDULE_UNCONFIRMED` | none |
| `api-ninjas:fixture:ab68fdb02a1ac29bd122` | `esp-segunda-division` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `api-ninjas:fixture:b675d06882185c770801` | `eng-premier-league` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `api-ninjas:fixture:e63aec4f60df64587a18` | `esp-segunda-division` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:364c84e4d38efecbfd33` | `es-laliga` | LIMITED | `READY` | espn, football-charts-free-api, openfootball_football_json |
| `openfootball:fixture:8980afb167b7ded748da` | `eng-pl` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json, premier-league-pulselive |
| `openfootball:fixture:fa9796f46a7b3b4a5f5b` | `de-bundesliga` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json, pitchapi |
| `openfootball:fixture:f66287b44bf13e21a23e` | `nl-eredivisie` | LIMITED | `READY` | espn, football-charts-free-api, openfootball_football_json |
| `openfootball:fixture:ddcac6c2f6ef8baba057` | `pt-primeira-liga` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json, pitchapi |
| `official:fixture:d725c1c6c80c97cd4798` | `it-serie-b` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `api-ninjas:fixture:4a5db44b19a41dd10fa9` | `de-2-bundesliga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:cf54d558033926493963` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `api-ninjas:fixture:0e795bc0a607e7e935b4` | `esp-segunda-division` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `api-ninjas:fixture:d27b91d3da0404da3c58` | `es-laliga` | BLOCKED | `SCHEDULE_UNCONFIRMED` | none |
| `openfootball:fixture:9d568a713ef9e8739ab2` | `nl-eredivisie` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, football-data-co-uk, openfootball_football_json, pitchapi |
| `openfootball:fixture:fbf542a76bc84c4cd1d4` | `es-laliga` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json |
| `openfootball:fixture:ffc890b4ff2d3316b5ca` | `pt-primeira-liga` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json, pitchapi |
| `goal-api:fixture:bbd438b6196c245cdd1d` | `tr-super-lig` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:7d102b0eeb2c13126bb0` | `nl-eredivisie` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:25ca35b23dc088f080e1` | `it-serie-a` | BLOCKED | `SCHEDULE_UNCONFIRMED` | none |
| `openfootball:fixture:a398fbdbaa90e5f17f68` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `goal-api:fixture:c2155206ae383dcbb047` | `sco-premiership` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:4486f00bbab2e5b990c1` | `de-2-bundesliga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:65f6eb632dc473e83daa` | `de-2-bundesliga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:9265c968bfb1059afc4c` | `de-2-bundesliga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:74074bf02123700d4614` | `tr-super-lig` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:e6f2795245779e24408a` | `esp-segunda-division` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:fe019920a5cc95b07d39` | `es-laliga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:ba68a5df5dc33be72642` | `es-laliga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:b6a187bfa566eb38f4c8` | `nl-eredivisie` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:fc07b474fe8e5da461c9` | `nl-eredivisie` | BLOCKED | `SCHEDULE_UNCONFIRMED` | none |
| `openfootball:fixture:3b9ee71d58caa653318b` | `nl-eredivisie` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, football-data-co-uk, openfootball_football_json |
| `openfootball:fixture:be377bea78b43548507e` | `nl-eredivisie` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:dc942013aeb88096b43b` | `eng-premier-league` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `official:fixture:647a143675a9e285e195` | `it-serie-b` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:085086ceb89d0c340810` | `eng-pl` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:349eb6064f036e5d261b` | `eng-pl` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json, premier-league-pulselive |
| `openfootball:fixture:79a2e0071568a2694adf` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `openfootball:fixture:ac3b2ce28045b3a86447` | `eng-pl` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json, premier-league-pulselive |
| `openfootball:fixture:cf68cd5131a41fa07aa8` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `goal-api:fixture:fd0f998d913211ebc797` | `sco-premiership` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:81fb550ad7a324c41897` | `de-bundesliga` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json, pitchapi |
| `goal-api:fixture:81fcfcbdf50b752bd729` | `esp-segunda-division` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:14e7873c7285a0a86299` | `es-laliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:64d46d699c37288d2a3b` | `pt-primeira-liga` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json, pitchapi |
| `openfootball:fixture:aeaa6d57f602888a9b59` | `nl-eredivisie` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, football-data-co-uk, openfootball_football_json, pitchapi |
| `goal-api:fixture:7dea837d7c8c1193e196` | `tr-super-lig` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `official:fixture:6334935cc33a51c5ec99` | `it-serie-b` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:1d2940aad11e80a48daf` | `de-bundesliga` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json, pitchapi |
| `openfootball:fixture:20c194fb8c6197bc8471` | `eng-pl` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json, premier-league-pulselive |
| `openfootball:fixture:d201b181dbe9336ab929` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json |
| `goal-api:fixture:25de606481f336b1a42e` | `esp-segunda-division` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:566fc636bb3e1b05f6cf` | `es-laliga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:569e6ae0d3e90937650b` | `esp-segunda-division` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:d052840ba6c097299767` | `esp-la-liga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:49a6d4055181d00b6ed9` | `es-laliga` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json |
| `openfootball:fixture:ed6db7c0c25ecf5a7adf` | `es-laliga` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json |
| `goal-api:fixture:b90a5ee5b6923e8bf545` | `pt-primeira-liga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:ca8ee4cca8f61c04751b` | `pt-primeira-liga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:0d9b22f54f57a6c80ef3` | `de-bundesliga` | BLOCKED | `SCHEDULE_UNCONFIRMED` | none |
| `openfootball:fixture:2edc82e5b79033c71ef9` | `de-bundesliga` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json |
| `openfootball:fixture:85bfa9a842838f778b31` | `nl-eredivisie` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json, pitchapi |
| `goal-api:fixture:5c3d09edcd6426f85305` | `it-serie-a` | BLOCKED | `SCHEDULE_UNCONFIRMED` | none |
| `openfootball:fixture:120af9c0de897844edf2` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `goal-api:fixture:75d02830d577423616a5` | `esp-segunda-division` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:f9507d3e922af4a2f423` | `es-laliga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:533688a1494f5307fe1a` | `es-laliga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:58221cb162cf3b12a991` | `pt-primeira-liga` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json, pitchapi |
| `goal-api:fixture:f23f19f8d91dc59e8ba8` | `saudi-pro-league` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:a43c36ead317f6ae447e` | `tr-super-lig` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:a495f9066e7db3d29dee` | `saudi-pro-league` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:256edc147e2cd00e3e2d` | `pt-primeira-liga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:e1c2f4975bc8770a4e2e` | `pt-primeira-liga` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json |
| `goal-api:fixture:1dbcf2e032db541f6f93` | `esp-segunda-division` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:843f84f79b287f00e15c` | `eng-premier-league` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:bbab2cfa544b3ed20980` | `es-laliga` | BLOCKED | `SCHEDULE_UNCONFIRMED` | none |
| `openfootball:fixture:193feb9f8e03de3a0806` | `es-laliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:bcaf54fa515c953bdaf0` | `eng-pl` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json, premier-league-pulselive |
| `openfootball:fixture:9eb48d67b88a3818d8dd` | `pt-primeira-liga` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json, pitchapi |
| `goal-api:fixture:9397bd36e44a3ebc3ef7` | `pt-primeira-liga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:80014d48fbab34f59281` | `pt-primeira-liga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:4987ba3983027efe1d81` | `pt-primeira-liga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:cdb2b18bc12d65d70b16` | `pt-primeira-liga` | LIMITED | `READY` | espn, openfootball_football_json |
| `goal-api:fixture:bcbecf2555ec8fd129bf` | `eng-premier-league` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:abee084e24a2c08ae4be` | `eng-pl` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json, premier-league-pulselive |
| `openfootball:fixture:b351dc0baf8a82a09465` | `eng-championship` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:eeae56d9db1a036a6450` | `eng-championship` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, football-data-co-uk, openfootball_football_json, pitchapi |
| `goal-api:fixture:119e70a787899b0bdd1c` | `sco-premiership` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:775d96b8bed1d9765f06` | `sco-premiership` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:79b18b8b69aa0fef18cf` | `eng-premier-league` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:7c14e2388f95842ed696` | `sco-premiership` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `goal-api:fixture:bd4a780c06c6008ff36c` | `sco-premiership` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:099f0aecfee1796caf71` | `eng-pl` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json, premier-league-pulselive |
| `openfootball:fixture:0adc152c8626905fd782` | `eng-championship` | LIMITED | `READY` | espn, football-charts-free-api, openfootball_football_json |
| `openfootball:fixture:0ea101bc1941cd1bed2e` | `eng-championship` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json |
| `openfootball:fixture:1bc79d0c6c0f2658585c` | `eng-championship` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, football-data-co-uk, openfootball_football_json |
| `openfootball:fixture:32f5656157625111f1a0` | `eng-championship` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:43cbd9d4026d8317cb62` | `eng-pl` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json, premier-league-pulselive |
| `openfootball:fixture:5a845b79c9bd2a6bdc03` | `eng-championship` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json |
| `openfootball:fixture:776ca3b911625ed1a97d` | `eng-championship` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:aafd9a0aea76ef213adc` | `eng-pl` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:c146120456453b65a3e4` | `eng-championship` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:cb9d02e778a2270f8c87` | `eng-championship` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:d0f5edb7126eb218f483` | `eng-championship` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:d90641f7da9dc6ff49b3` | `eng-championship` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:f0bf9e2da9b3a7880379` | `eng-pl` | LIMITED | `READY` | cornerflick, espn, football-charts-free-api, openfootball_football_json, premier-league-pulselive |

No model prediction exists. No accuracy, Brier score, log loss or calibration is reported.
