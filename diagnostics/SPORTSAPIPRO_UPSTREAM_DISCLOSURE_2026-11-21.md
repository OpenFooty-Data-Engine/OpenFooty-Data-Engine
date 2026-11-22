# SportsAPI Pro upstream disclosure review — 2026-11-21

## Executive finding

SportsAPI Pro's own public terms describe its service as an **aggregated sports-data service**. It says its data is compiled and normalized from publicly available sources, original data processing and licensed third-party providers. Its public documentation does not name those upstream providers.

The provider's changelog states that V1, V2 and V3 are independent API versions, each sourced from different providers. The probe scheduled for 14:30 EAT uses **V2 only**. V2 and V6 documentation also describes those feeds as coming from different upstream providers. API versions must therefore be tracked separately; they must not be assumed to share a common upstream.

This evidence confirms upstream heterogeneity but does **not** identify any named upstream provider. It does not justify promoting any of the 50 candidate source families to `verified_independent`.

## First-party provider disclosures

### 1. Terms of Service

[SportsAPI Pro Terms of Service](https://sportsapipro.com/terms) (last updated 1 September 2026) state that the service aggregates and normalizes data from:
- publicly available sources;
- original data processing; and
- licensed third-party providers.

The terms do not identify those providers by name. They also state that customers should not publicly attribute the service's data to third-party providers unless explicitly agreed in writing.

### 2. Version-specific upstreams

The [official changelog](https://docs.sportsapipro.com/changelog) states:

> SportsAPI Pro maintains three independent API versions — V1, V2, and V3 — each sourced from different providers.

The [V6 match-statistics documentation](https://docs.sportsapipro.com/api-reference/v6-aiscore/match-stats) separately says V2 and V6 come from different upstream providers.

**Qualification implication:** the current match-detail probe must identify its version as V2. Any future use of V1, V3 or V6 requires separate source/version qualification and must not inherit V2's evidence or independence status.

### 3. Documented V2 match-detail endpoint

The [V2 match endpoint documentation](https://docs.sportsapipro.com/api-reference/football-v2/match) gives the base URL as:

`https://api.sportsapipro.com/v2/football`

and documents the match-detail route as:

`GET /api/match/{matchId}`

The resulting canonical request URL is:

`https://api.sportsapipro.com/v2/football/api/match/{matchId}`

The probe previously tried undocumented route alternatives before reaching this route. The qualification script has now been aligned to the documented V2 endpoint so that the 40-request budget is spent on match-detail requests rather than endpoint discovery.

The endpoint documentation describes match details such as teams, venue, status, timestamps and entity IDs. It does not publish a named upstream data-provider attribution for the match record.

### 4. Retention and provenance restrictions

The [Data Rights & Retention documentation](https://docs.sportsapipro.com/data-rights) and Terms state that:
- raw API responses may be retained for internal audit, provenance and reproducibility;
- source/API version identifiers, receipt timestamps, hashes and internal identifiers may be retained for an internal provenance chain;
- raw response payloads must not be publicly republished, shared in bulk or made accessible to third parties; and
- provenance metadata must not be used to publicly attribute the service's data to a third-party provider without written agreement.

The repository's current GitHub visibility is **private**. Raw match-detail responses remain confined to private qualification artifacts; this report contains only the provider's public policy statements and endpoint metadata, not raw API payloads.

## Additional first-party publisher and legal-identity review (21 November 2026)

A fresh live review of the provider's public homepage, About, Privacy, Contact and Terms pages found:

- The About page says SportsAPI Pro sources from "professional sports data providers" (plural), but does not name any provider, identify which competitions/fields each provider supplies, or distinguish direct feeds from sublicensed/aggregated feeds.
- The Privacy Policy (last updated 6 January 2026) repeats that sports data is aggregated from publicly available information, original data processing and licensed third-party providers. It does not name the data providers.
- The Contact page publishes `support@sportsapipro.com`; the Terms publish `legal@sportsapipro.com`. The inspected first-party pages identify the service as "SportsAPI Pro" but do not state a registered legal company name, jurisdiction, company number or registered address. Treat the legal contracting entity as unresolved; do not infer it from the brand, email domain or site design.
- The homepage markets five APIs (V1, V2, V3, V4 and V6), while the changelog's statement about three independently sourced versions specifically concerns the sports-data V1/V2/V3 family. V4 is identified as the odds API; V6 has separate per-sport documentation. Do not collapse these products or transfer one version's upstream attribution to another.

### More precise rights boundary

The live Terms (last updated 1 September 2026) and Data Rights summary (last modified 24 October 2026) expressly permit private internal statistical analysis, modeling, machine learning, backtesting and permanent retention of lawfully retrieved normalized/derived data. Raw responses may also be retained indefinitely for internal audit/provenance/reproducibility, but must not be publicly republished, shared in bulk or made available to third parties. Source/API version identifiers, receipt timestamps and internal hashes may be retained for an internal provenance chain; the terms prohibit using that metadata to publicly attribute data to third-party providers without written agreement.

This makes private research/model use and public redistribution separate questions. The terms state that commercial use of API data is permitted within their restrictions, but that does not make the raw feed redistributable or identify the underlying licensors. Keep raw provider payloads in private artifacts and publish only aggregate/derived results where permitted. This is a technical source qualification note, not legal advice.

### Outstanding written disclosure request (not sent)

The public pages do not settle the identity of the contracting entity or V2 football match-data upstream. A written response from the provider is required before any candidate source family can be compared against a named upstream. The request checklist is recorded in [SPORTSAPIPRO_VENDOR_DISCLOSURE_REQUEST_DRAFT_2026-11-21.md](SPORTSAPIPRO_VENDOR_DISCLOSURE_REQUEST_DRAFT_2026-11-21.md). No email has been sent.

## Probe changes made

The qualification probe now:
- records `api_version=v2` and the documented V2 endpoint template;
- uses only the documented V2 match-detail route;
- records candidate provenance fields found in the match object separately from response-level fields;
- excludes bookmaker, odds, market, betting and price-provider identifiers from event-level lineage candidates;
- treats candidate field names as leads for manual review, not proof of an upstream provider; and
- leaves `explicit_upstream_provider_identified=false` unless a separate, documented adjudication establishes the provider identity.

The 40-request maximum, one-second minimum request interval, source-control checks, credential gate and private-artifact-only raw response handling remain in place.

## Consequences for Layer 9

1. Keep all 50 candidate source families at `independence_status=unknown`; provider aggregation alone does not identify the upstream source of any specific fixture.
2. Do not treat a response-level `provider` or `sourceDescriptor` field as event-level upstream attribution.
3. Do not treat bookmaker/odds provider IDs as the upstream provider of fixture, kickoff, team or status data.
4. Record API version with every SportsAPI Pro observation. V1, V2, V3 and V6 must not be silently merged into one presumed upstream.
5. If the V2 response contains no semantically clear event-level source attribution, the probe result must remain “upstream provider not identified”.
6. Keep the probe qualification-only. No canonical ingestion, predictions or model training are authorized by this review.

## Sources

- [SportsAPI Pro Terms of Service](https://sportsapipro.com/terms)
- [SportsAPI Pro Changelog](https://docs.sportsapipro.com/changelog)
- [V2 Football Match Endpoints](https://docs.sportsapipro.com/api-reference/football-v2/match)
- [V2/V6 upstream distinction in Match Stats & Lineups](https://docs.sportsapipro.com/api-reference/v6-aiscore/match-stats)
- [Data Rights & Retention](https://docs.sportsapipro.com/data-rights)

## Authorization boundary

This is a documentation and qualification-tooling change only. No provider request was made while preparing this review. The scheduled probe remains gated by the global and provider-specific source switches. No production source is activated; no prediction or model-training use is authorized.
