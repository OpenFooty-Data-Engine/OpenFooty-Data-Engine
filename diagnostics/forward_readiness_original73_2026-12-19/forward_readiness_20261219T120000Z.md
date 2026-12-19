# Forward readiness classification (PR-06)

- Fixtures in horizon: 73
- Status counts: {"BLOCKED": 31, "LIMITED": 42}
- Recoverable blockers: 54
- Unrecoverable or owner-gated blockers: 19

## By competition

| Competition | FULL | LIMITED | BLOCKED |
|---|---:|---:|---:|
| `de-bundesliga` | 0 | 4 | 4 |
| `eng-championship` | 0 | 6 | 5 |
| `eng-pl` | 0 | 5 | 5 |
| `es-laliga` | 0 | 6 | 4 |
| `it-serie-a` | 0 | 8 | 0 |
| `it-serie-b` | 0 | 5 | 4 |
| `nl-eredivisie` | 0 | 5 | 3 |
| `pt-primeira-liga` | 0 | 3 | 6 |

## Deciding reasons

| Reason | Count | Recovery worker | Recoverable |
|---|---:|---|---|
| `READY` | 42 | none: already ready | True |
| `INSUFFICIENT_HISTORY` | 19 | none: wait for completed matches | False |
| `PACKAGE_READINESS_BLOCKED:away:missing_results` | 7 | complete-football-data; result reconciliation | True |
| `PACKAGE_READINESS_BLOCKED:home:missing_results` | 5 | complete-football-data; result reconciliation | True |

## Fixture decisions

| Fixture | Competition | Status | Deciding reason | Statistics sources |
|---|---|---|---|---|
| `openfootball:fixture:81fb550ad7a324c41897` | `de-bundesliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:cdb2b18bc12d65d70b16` | `pt-primeira-liga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:fbf542a76bc84c4cd1d4` | `es-laliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:0d95bdae3c30a7a22506` | `es-laliga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:64d46d699c37288d2a3b` | `pt-primeira-liga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:9a4738cf3c3de17ab317` | `eng-championship` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:3b9ee71d58caa653318b` | `nl-eredivisie` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json |
| `openfootball:fixture:e1c2f4975bc8770a4e2e` | `pt-primeira-liga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:ffc890b4ff2d3316b5ca` | `pt-primeira-liga` | BLOCKED | `PACKAGE_READINESS_BLOCKED:away:missing_results` | espn, openfootball_football_json |
| `openfootball:fixture:79a2e0071568a2694adf` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `official:fixture:5bd060db14f543983eea` | `it-serie-b` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:a2a93f9b1d5caa468cf2` | `eng-pl` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:e1e4b635caa8a40a5518` | `es-laliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `official:fixture:45043c3845f79bdc6b6d` | `it-serie-b` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:18853377e8b8609f5abf` | `de-bundesliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:aeaa6d57f602888a9b59` | `nl-eredivisie` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `openfootball:fixture:ca8ee4cca8f61c04751b` | `pt-primeira-liga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:362f42572cac35a203cf` | `eng-championship` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:20c194fb8c6197bc8471` | `eng-pl` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:d74073fd17e85f081264` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `openfootball:fixture:9d568a713ef9e8739ab2` | `nl-eredivisie` | BLOCKED | `PACKAGE_READINESS_BLOCKED:away:missing_results` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `official:fixture:6334935cc33a51c5ec99` | `it-serie-b` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:3b92ffbd83acb2f23e2c` | `eng-championship` | LIMITED | `READY` | espn, football-data-co-uk, openfootball_football_json |
| `official:fixture:081c75a9309bde83c71a` | `it-serie-b` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:be377bea78b43548507e` | `nl-eredivisie` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:58ec163a2ba9fa6504f7` | `eng-pl` | LIMITED | `READY` | espn, openfootball_football_json |
| `official:fixture:77c7bf4751c2d273f5fd` | `it-serie-b` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:62cf5ad33ab028b8632e` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `openfootball:fixture:ed6db7c0c25ecf5a7adf` | `es-laliga` | BLOCKED | `PACKAGE_READINESS_BLOCKED:away:missing_results` | espn, openfootball_football_json |
| `openfootball:fixture:120af9c0de897844edf2` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `openfootball:fixture:5216cd17d428734c5c58` | `eng-championship` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json |
| `openfootball:fixture:0aeb1589970c589dd082` | `eng-championship` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:4ba80aae4617a4811db5` | `eng-pl` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:a0786f553282967f5aa0` | `de-bundesliga` | BLOCKED | `PACKAGE_READINESS_BLOCKED:away:missing_results` | espn, openfootball_football_json |
| `openfootball:fixture:364c84e4d38efecbfd33` | `es-laliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:cf68cd5131a41fa07aa8` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `openfootball:fixture:14e7873c7285a0a86299` | `es-laliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:58221cb162cf3b12a991` | `pt-primeira-liga` | BLOCKED | `PACKAGE_READINESS_BLOCKED:away:missing_results` | espn, openfootball_football_json |
| `openfootball:fixture:9eb48d67b88a3818d8dd` | `pt-primeira-liga` | BLOCKED | `PACKAGE_READINESS_BLOCKED:home:missing_results` | espn, openfootball_football_json |
| `openfootball:fixture:349eb6064f036e5d261b` | `eng-pl` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:fa9796f46a7b3b4a5f5b` | `de-bundesliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `official:fixture:61cd271174cc309f8bfe` | `it-serie-b` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:cf54d558033926493963` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `openfootball:fixture:ddcac6c2f6ef8baba057` | `pt-primeira-liga` | BLOCKED | `PACKAGE_READINESS_BLOCKED:away:missing_results` | espn, openfootball_football_json |
| `openfootball:fixture:be35b0b554febf08fbca` | `de-bundesliga` | BLOCKED | `PACKAGE_READINESS_BLOCKED:home:missing_results` | espn, openfootball_football_json |
| `official:fixture:c290383779c1468a3d53` | `it-serie-b` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:085086ceb89d0c340810` | `eng-pl` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:d201b181dbe9336ab929` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json |
| `openfootball:fixture:193feb9f8e03de3a0806` | `es-laliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `official:fixture:d725c1c6c80c97cd4798` | `it-serie-b` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:c462320ab539bab74579` | `eng-championship` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:ba68a5df5dc33be72642` | `es-laliga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:f66287b44bf13e21a23e` | `nl-eredivisie` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:80014d48fbab34f59281` | `pt-primeira-liga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:a398fbdbaa90e5f17f68` | `it-serie-a` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `openfootball:fixture:877e728616257bded214` | `de-bundesliga` | BLOCKED | `PACKAGE_READINESS_BLOCKED:home:missing_results` | espn, openfootball_football_json |
| `openfootball:fixture:6aa1d9fa036d679e12fc` | `eng-championship` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:5567db78e7d117f6931c` | `eng-championship` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:ac3b2ce28045b3a86447` | `eng-pl` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:2edc82e5b79033c71ef9` | `de-bundesliga` | BLOCKED | `PACKAGE_READINESS_BLOCKED:home:missing_results` | espn, openfootball_football_json |
| `openfootball:fixture:533688a1494f5307fe1a` | `es-laliga` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:bcaf54fa515c953bdaf0` | `eng-pl` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:a51877595ede4645b827` | `eng-championship` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:52647cb6ba20c23bef72` | `eng-pl` | BLOCKED | `PACKAGE_READINESS_BLOCKED:away:missing_results` | espn, openfootball_football_json |
| `openfootball:fixture:8980afb167b7ded748da` | `eng-pl` | BLOCKED | `PACKAGE_READINESS_BLOCKED:home:missing_results` | espn, openfootball_football_json |
| `openfootball:fixture:1e4b547d870890788252` | `nl-eredivisie` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:7d102b0eeb2c13126bb0` | `nl-eredivisie` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:c64ca611066db4b9956a` | `eng-championship` | LIMITED | `READY` | cornerflick, espn, football-data-co-uk, openfootball_football_json, pitchapi |
| `openfootball:fixture:85bfa9a842838f778b31` | `nl-eredivisie` | LIMITED | `READY` | espn, openfootball_football_json |
| `official:fixture:647a143675a9e285e195` | `it-serie-b` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:49a6d4055181d00b6ed9` | `es-laliga` | LIMITED | `READY` | espn, openfootball_football_json |
| `openfootball:fixture:f24718792b788669bc6e` | `eng-championship` | BLOCKED | `INSUFFICIENT_HISTORY` | none |
| `openfootball:fixture:1d2940aad11e80a48daf` | `de-bundesliga` | LIMITED | `READY` | espn, openfootball_football_json |

No model prediction exists. No accuracy, Brier score, log loss or calibration is reported.
