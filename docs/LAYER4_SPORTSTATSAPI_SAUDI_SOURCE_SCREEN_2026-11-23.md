# Layer 4 — SportStatsAPI Saudi Pro League discovery screen

**Review date:** 23 November 2026  
**Decision:** add a discovery-only candidate; do not activate collection.

## Source evidence

SportStatsAPI's Saudi Professional League coverage page advertises the current 2026/27 season, 18 clubs and fixture coverage, alongside results, live scores, goals/cards/key events, line-ups, match statistics, standings and top scorers. This is provider-advertised capability, not an inspected API response or proof of fixture completeness.

Official source pages:

- Coverage: https://sportstatsapi.com/coverage/soccer/saudi-arabia/saudi-professional-league/
- Terms: https://sportstatsapi.com/legal/terms/
- FAQ: https://sportstatsapi.com/faq/
- API quickstart: https://sportstatsapi.com/docs/quickstart/

## Access and permitted-use evidence

The provider documents a Free API plan requiring a free account and API key. The stated limit is 100 requests per day and five per minute, with data delayed by up to 15 minutes. The Free plan is non-commercial, requires visible attribution where data is shown, and supports private research, storage and private prediction modelling. Raw-data redistribution, public reusable data files/feeds and commercial use are not included.

The provider also states that it can grant only the rights it holds and that third-party data remains subject to its own licence/attribution terms. The upstream lineage and exact rights chain for Saudi league fixtures have not been independently established. Therefore the provider's general permission is not treated as proof that all underlying fixture material is cleared for every intended use.

## Decision and controls

- Source ID: `sportstatsapi-saudi`
- Status: `DISCOVERED`
- Allowed operation: `discovery` only
- Switch: enabled as a registry entry; no collection operation is enabled
- No adapter implemented
- No account created and no API key requested or supplied
- No API endpoint called and no data downloaded
- No canonical ingestion, redistribution, analytics, training or prediction enabled

## Next evidence required

1. User-authorized free API access must be available without sharing the key in chat.
2. Test the documented fixtures endpoint for Saudi Pro League 2026/27.
3. Inspect actual response rows, native IDs, status semantics, kickoff/timezone fields, timestamps and quota headers.
4. Preserve raw payload and response metadata with SHA-256.
5. Establish upstream source lineage and assess whether collection, retention and the intended non-commercial research/prediction use are covered.
6. Reconcile a stratified fixture sample against the official SPL calendar, including postponed matches and kickoff changes.

## Layer 4 impact

This discovery raises candidate coverage to 19/20. It does not increase automated/collection-approved coverage, which remains 15/20. AFCON 2027 finals remain a genuine schedule-publication blocker: CAF's reviewed material identifies tournament dates and qualifying fixtures, not the finals draw or match schedule. Layer 4 remains in progress.
