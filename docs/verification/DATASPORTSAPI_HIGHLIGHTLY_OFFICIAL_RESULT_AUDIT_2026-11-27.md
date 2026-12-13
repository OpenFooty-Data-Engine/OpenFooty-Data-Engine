# DataSportsAPI and Highlightly official completed-result validation — 27 November 2026

## Result

**Both providers match 30/30 official results** across five competitions. The same 30 official fixtures were checked independently against both provider observations.

| Provider | Score pairs checked | Exact official score matches | Conflicts |
|---|---:|---:|---:|
| DataSportsAPI | 30 | 30 | 0 |
| Highlightly | 30 | 30 | 0 |
| **Total** | **60** | **60** | **0** |

The 30 fixtures span:
- Premier League: 7
- Bundesliga: 7
- Serie B: 8
- La Liga: 3
- Scottish Premiership: 5

All provider rows have explicit final lifecycle states and score pairs. The machine-readable audit lists both provider-native event IDs, scores, raw response page hashes, retrieval timestamps and official source pages for every fixture.

## Official sources

- [Premier League matchweek results](https://www.premierleague.com/en/matchweek/2026_11/blog/saturday?tab=reporting)
- [Bundesliga Matchday 10](https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/10)
- [Lega B — Serie B Round 12](https://www.legab.it/seriebkt/calendario/2026-2027/stagione-regolare/12)
- [LALIGA — Matchday 13 results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-13)
- [SPFL results page 1](https://spfl.co.uk/league/premiership/results/754721) and [SPFL results page 2](https://spfl.co.uk/league/premiership/results/1065950)

## Provenance

- Provider source artifact: [qualification run #45939359065](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45939359065), artifact 15172465291.
- Raw provider response hashes are included per event and page in the machine-readable audit.
- The previous 30/30 official result sample for football-data.org is separate; this audit supplies the first independent official score samples for DataSportsAPI and Highlightly.

## Limits

This is a stratified 30-fixture score-validation sample, not complete season accuracy or source-independence proof. It verifies teams, competition, date and score; it does not certify exact UTC kickoff against every official source. Provider-native IDs remain separate, no canonical links are created, and no source is promoted from this sample alone.

No canonical ingestion, training, prediction or model-weight changes are authorized.
