# Layer 8 — DataSportsAPI Napoli pre-match availability corroboration

**Result: one additional official pre-kickoff team sample is corroborated. Layer 8 remains incomplete.**

## Source and fixture identity

- DataSportsAPI workflow run: [#46109721054](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46109721054)
- Artifact ID: \`15248712565\`
- Archive SHA-256: \`38e4c9434c7335416e74e986b0fad2eeb35435de8c8627f23fe9cd704e5b4790\`
- Raw file: \`raw/squad_Serie A_38209.raw\`
- Raw response SHA-256: \`c4f0d8d6b3644676334a2459010fa0337b407f2c7868c030ac861bb88baad882\`
- Provider response retrieved: \`2026-11-28T04:58:57.230041Z\`
- Provider team ID: \`38209\`; fixture event ID: \`236700\`
- Fixture: Sassuolo v Napoli, scheduled kickoff \`2026-11-29T14:00:00Z\`
- Provider snapshot lead time: 33 hours, 1 minute, 2.77 seconds before kickoff.

The archive and raw squad payload were re-opened locally. The raw file hash matches the artifact manifest.

## Official corroboration

SSC Napoli published its official matchday call-up list on 28 November for the Sassuolo match. The list contains 19 players. The club's official fixture page and Lega Serie A calendar independently identify Sassuolo v Napoli on 29 November.

Against the retained 31-player provider squad:

- 19/19 official call-ups matched a player in the retained provider roster.
- 19/19 called-up players had no injury object in the provider snapshot.
- The provider snapshot contained five positive injury objects, all with status \`out\`; none of those five players appeared in the official matchday call-up.
- Seven additional roster players had no injury object and were also absent from the call-up. Their absence is not evidence of injury or unavailability.
- The provider response contained zero suspension entries. This audit does not claim the official club list independently verifies suspension completeness.

The official call-up list is a stronger availability observation than a missing injury field: it establishes selection in the matchday squad. It does not establish a starting place or guarantee that a called-up player will participate.

## Interpretation and limits

This is a second official pre-kickoff corroboration sample, from Serie A, in addition to the earlier Liverpool / Premier League sample.

The five positive provider injury records are directionally consistent with absence from the official squad list, but squad omission alone does not prove the reason for omission. Conversely, the 19 official call-ups all being free of provider injury objects is useful corroboration for this fixture only. A null injury object elsewhere must remain unknown/not reported, not confirmed fit.

This sample does not establish:
- complete team or competition coverage;
- independent upstream lineage for the provider's injury records;
- the accuracy of every injury status or expected-return date;
- the meaning of an empty suspension list;
- a player-impact score or model-ready availability feature.

No provider requests were made for this audit. No canonical writes, source promotion, feature activation, training, prediction, ledger writes or model-weight changes occurred.

## Evidence references

- [SSC Napoli — official matchday call-up list, 28 November 2026](https://sscnapoli.it/news/i-convocati-per-il-match-contro-il-sassuolo)
- [SSC Napoli — official training report, 28 November 2026](https://sscnapoli.it/news/report-allenamento-28-novembre)
- [SSC Napoli — Sassuolo v Napoli fixture page](https://sscnapoli.it/en/stagione/calendario/serie-a%3A%3AFootball_Match%3A%3A53fffff2c8374499a362c8feee55b4cd)
- [Lega Serie A — official 2026/27 calendar and results](https://en.legaseriea.it/serie-a/fixtures-results)
- Machine-readable audit: \`data/verification/datasportsapi_napoli_prematch_availability_2026-11-28.json\`

**Decision: positive pre-match availability corroboration for this Napoli sample only. Layer 8 remains INCOMPLETE.**
