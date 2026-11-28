# Layer 8 — Aberdeen pre-match availability corroboration

**Result: one additional official pre-kickoff team sample is corroborated. Layer 8 remains INCOMPLETE.**

## Fixture and provider evidence

- Competition: Scottish Premiership
- Fixture: Aberdeen v Dundee
- Kick-off: 2026-11-28T15:00:00Z
- Official Aberdeen fixture page: https://www.afc.co.uk/en/matches/mens/fixtures/14
- DataSportsAPI team ID: 130241
- Provider event ID: 657939
- Retained workflow run: 46109721054
- Artifact ID: 15248712565
- Archive SHA-256: 38e4c9434c7335416e74e986b0fad2eeb35435de8c8627f23fe9cd704e5b4790
- Raw file: raw/squad_Premiership_130241.raw
- Provider response retrieved: 2026-11-28T04:58:38.886191Z
- Raw-body SHA-256: c9e3ddd4361e9b02725ec07d8f40a02567809952016b867603caa6224f4617b9
- Snapshot lead time: 10 hours, 1 minute, 21.11 seconds before kick-off.

The existing workflow artifact was re-opened and the raw squad payload hash verified against its manifest. No provider request was made.

## Official club corroboration

Aberdeen FC's official 27 November manager press-conference / team-news article:
https://www.afc.co.uk/en/news/mario-cant-wait-for-his-pittodrie-debut

The official update states:
- One player was unavailable due to sickness.
- Two further defenders were expected to return in approximately two to three weeks.

Compared with the retained provider squad:
- Squad size: 28 players.
- Provider positive injury objects: 7, all status out.
- Three of the seven positive injury records are supported by the official update: one illness-related absence and two longer-term defensive absences with an expected return window.
- The other four positive provider injury objects are not assessed by this official update; they are unverified by this comparison, not contradicted.
- Twenty-one players have no injury object in the provider snapshot. This remains unknown/not reported, not confirmed fit.
- Provider suspension entries: zero. The official source used here does not independently establish suspension-list completeness.

The official club update is a pre-match availability observation. It does not establish starting XI selection or guarantee participation.

## Interpretation and limits

This adds a third official team-level corroboration sample to Layer 8, after Liverpool (Premier League) and Napoli (Serie A), and adds the Scottish Premiership.

It does not establish:
- full squad or competition coverage;
- provider upstream independence;
- accuracy of all seven provider injury records;
- completeness or meaning of the empty suspension list;
- a player-impact score or model-ready availability feature.

No provider requests, canonical writes, source promotion, feature activation, training, prediction, ledger writes or model-weight changes occurred.

**Decision: positive corroboration for three provider injury records in this Aberdeen sample only. Layer 8 remains INCOMPLETE.**
