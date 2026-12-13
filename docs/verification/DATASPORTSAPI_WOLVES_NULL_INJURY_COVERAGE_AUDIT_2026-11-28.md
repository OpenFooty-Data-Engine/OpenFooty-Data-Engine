# Layer 8 — Wolves squad snapshot: official long-term absence missing from provider injury objects

**Result: one positive provider injury record is corroborated, and one provider null-injury record conflicts with official club availability information. Layer 8 remains INCOMPLETE.**

## Fixture and provider evidence

- Competition: EFL Championship
- Fixture: Lincoln City v Wolverhampton Wanderers
- Kick-off: 2026-11-28T12:30:00Z
- Official Wolves fixture page: https://www.wolves.co.uk/fixtures/mens-first-team/
- DataSportsAPI team ID: 201967
- Provider event ID: 1221667
- Retained workflow run: 46109721054
- Artifact ID: 15248712565
- Archive SHA-256: 38e4c9434c7335416e74e986b0fad2eeb35435de8c8627f23fe9cd704e5b4790
- Raw file: raw/squad_Championship_201967.raw
- Provider response retrieved: 2026-11-28T04:58:14.626296Z
- Raw-body SHA-256: c50769a20bf4933b8eeb79549796ecf5c1e13a4e108d347937bfe0ea2f778b8f
- Snapshot lead time: 7 hours, 31 minutes, 45.37 seconds before kick-off.

The retained archive was reopened offline and the raw squad hash verified against the manifest. No provider request was made.

## Official club evidence

Wolves' official 24 November pre-match preview for Derby states that the two long-term absentees remained out of action:
https://www.wolves.co.uk/news/features/20261124-the-preview-wolves-vs-derby/

The official 27 November Lincoln preview again identifies those same two long-term absentees:
https://www.wolves.co.uk/news/features/20261127-the-preview-lincoln-vs-wolves/

The club's 14 October injury update separately confirms that one of the two had a knee ligament injury, underwent surgery and was expected to be absent until January:
https://www.wolves.co.uk/news/mens-first-team/20261014-injury-update-jimenez-set-for-surgery/

## Comparison

- Provider squad size: 28 players.
- Provider positive injury objects: 1, status out.
- Provider players without injury objects: 27.
- The provider's one positive injury object corresponds to a player the club independently described as a long-term absentee; the official injury update also identifies the knee injury and January return window. The provider's exact expected-return date is not independently confirmed.
- One of the 27 provider records with a null injury object belongs to the other player the club explicitly described as a long-term absentee in its 24 November pre-match preview. This is a concrete availability-coverage mismatch in the retained provider snapshot.
- The remaining 26 null-injury records are not assessed by these official reports; they remain unknown/not reported.
- Provider suspension entries: zero. The cited official pages do not independently establish suspension-list completeness.

The official match report later confirms the player was not in the matchday squad, but the pre-match 24 November team-news page is the time-compatible corroboration used for this audit:
https://www.wolves.co.uk/news/mens-first-team/20261128-report-lincoln-0-0-wolves/

## Interpretation and limits

This is a useful negative test of the provider's injury-object coverage: a null injury object can coexist with an official, pre-match long-term absence. It reinforces the rule that null means unknown/not reported, never confirmed fit.

This single sample does not establish the provider's overall false-negative rate, full squad coverage, upstream independence, suspension completeness or a player-impact score. It does not justify imputing the missing record or changing any model weight.

No provider requests, canonical writes, source promotion, feature activation, training, prediction, ledger writes or model-weight changes occurred.

**Decision: one positive record corroborated and one null-injury availability mismatch identified in this Wolves sample. Layer 8 remains INCOMPLETE.**
