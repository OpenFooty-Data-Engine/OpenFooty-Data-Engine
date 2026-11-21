# Voetbal in België manual-reporting source review — 21 November 2026

## Decision

**Independent manual publisher process: VERIFIED. Fixture sample match: VERIFIED. Automated production collection: NOT YET QUALIFIED. Independence relative to SportsAPI Pro: UNRESOLVED.**

Voetbal in België states that its fixture and result records are maintained manually by volunteer reporters and that it is not linked to the football associations whose competitions it covers. This is a distinct manual reporting process rather than an official association data feed.

Its public site exposes a REST/JSON API for standings, results, fixtures and archives, but the public API page does not document endpoint paths or a machine-readable API contract. The qualification probe therefore checks the publisher's methodology, API description and two club schedule pages. It does not call the undocumented API.

## Exact fixture match

The Layer 9 replicated sample includes:

- SportsAPI Pro fixture ID: `16442505`
- Competition: `Nationale 1 VV` (provider unique tournament ID `23226`)
- Home: KFC Houtvenne
- Away: Sportkring Roeselare
- Kickoff: `2026-11-21T19:00:00Z`
- Snapshot status: `notstarted`

Voetbal in België's 2026/27 club pages list the same fixture on 21 November 2026 at 20:00 local Belgian time:
- [KFC Houtvenne club page](https://www.voetbalinbelgie.be/en/clubs/h/houtvenne-kfc/)
- [SK Roeselare club page](https://www.voetbalinbelgie.be/en/clubs/r/roeselare-sk/)

Both participant pages list the same fixture, providing a same-publisher consistency check. The home club's own schedule independently lists Houtvenne A vs Sportkring Roeselare at 20:00:
- [KFC Houtvenne official fixtures](https://kfchoutvenne.be/wedstrijden)

This supports fixture identity and kickoff for the sampled event. The match was still scheduled at the time of this review; no result was used.

## Source independence evidence

The publisher's own pages state:
- the website is maintained by volunteer reporters;
- it is not linked to the football associations;
- fixtures and results are kept by hand;
- reporters receive logins and can edit fixture and result records;
- the API returns the same data as the public website and is updated when the website is updated.

References:
- [Publisher/competition methodology](https://www.voetbalinbelgie.be/en/competities/)
- [REST/JSON API description](https://www.voetbalinbelgie.be/en/api/)
- [Reporter process](https://www.voetbalinbelgie.be/en/word-reporter/)

This establishes an independent manual reporting operation relative to the association systems. It does **not** establish that SportsAPI Pro does not ingest or republish this publisher's data. Accordingly, the provider-specific independence state remains unresolved and this source is not yet counted as a verified independent family relative to SportsAPI Pro.

## Implemented qualification switch

- Added `voetbalinbelgie` as an independently controlled source switch.
- Added live checks for publisher methodology, API description and both club pages.
- The checks require the manual-reporter and no-association-link statements, plus the exact fixture's participants, date and local kickoff.
- Added the source to the CLI, live-smoke workflow, manual qualification workflow and manual source-switch menu.
- The source is qualification-only. No canonical ingestion, predictions or model training are enabled.

## Production decision

**Do not enable automated production collection yet.** The public API is advertised, but the actual endpoint contract, pagination, update semantics, coverage, and stable match identifiers are not documented on the public API page. A documented API route or an approved and tested page/ICS collector is required before collection can be promoted.

For Layer 9, retain this as a high-value independently maintained manual source and add its event evidence to the next source-lineage review. Its publisher independence from the associations is verified; its independence from SportsAPI Pro remains unknown.
