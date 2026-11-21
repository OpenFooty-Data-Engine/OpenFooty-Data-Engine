# SportsAPI Pro — upstream and legal-entity disclosure request (draft)

**Status:** Internal draft only — not sent  
**Prepared:** 21 November 2026  
**Purpose:** Obtain the minimum first-party evidence needed to qualify SportsAPI Pro V2 football fixture/match data for Layer 9 of OpenFooty-Data-Engine.

## Draft email

**To:** legal@sportsapipro.com  
**Cc:** support@sportsapipro.com  
**Subject:** Request for written upstream data-source and contracting-entity disclosure — Football V2

Hello SportsAPI Pro team,

We are evaluating SportsAPI Pro's Football V2 API for a private football-data research and prediction project. Your public Terms and Privacy Policy describe the service as aggregating publicly available sources, original processing and licensed third-party providers. Your changelog also says V1, V2 and V3 are independently sourced versions.

To document the provenance of our V2 observations accurately, could you please provide written clarification on the following:

1. **Contracting entity:** What is the full registered legal name, jurisdiction, registration/company number and registered address of the entity that provides the SportsAPI Pro service and is party to the Terms of Service?
2. **V2 football upstreams:** Which upstream data providers, licensors, leagues/federations, or other source classes supply V2 football data for fixtures, match results, kickoff times and match status? Please identify providers by legal/commercial name where disclosure is permitted.
3. **Field-level scope:** For each named upstream, which fields does it supply (for example fixture identity, home/away teams, competition/season, kickoff, status, scores, statistics, lineups and events)?
4. **Competition coverage:** Does the upstream vary by competition, country, season, data field or event? If yes, can you provide a coverage/source matrix or an example for a small set of competitions?
5. **Version isolation:** Please confirm whether V2 fixture/match data has any upstream in common with V1, V3 or V6, and whether any source changes are versioned or announced.
6. **First-party processing:** Which fields are created, corrected, normalized or enriched by SportsAPI Pro itself, and what is the distinction between an original processing step and an upstream observation?
7. **Event-level attribution:** Does the V2 match-detail response expose a documented field that identifies the upstream publisher for an individual event? If so, please provide its exact field path, semantics and example. We will not treat bookmaker/odds identifiers or generic response-level source labels as fixture-source attribution.
8. **Independent verification:** Are there any restrictions on retaining provider/source identity in a private audit record and comparing it with public federation/league/club schedules for research? We understand the current Terms' restrictions on public third-party attribution and raw-response redistribution; please confirm whether an internal, non-public audit may record named licensors and source relationships.
9. **Written rights confirmation:** Please confirm that our intended private research, internal model development, backtesting and retention of derived model outputs are within the current Terms, and clarify any restrictions that apply if we later publish aggregate predictions or model outputs without raw feed data.

We are not requesting confidential payloads, credentials, or commercially sensitive documents. A concise written statement or a public source/rights schedule would be sufficient if it answers the questions above.

Until the upstream chain is documented, we will classify V2 fixture-data provenance as unknown and will not treat separately branded websites as independent corroboration solely on that basis.

Thank you.

Regards,  
OpenFooty-Data-Engine research team

## Evidence required to close the request

- Full contracting legal entity and jurisdiction confirmed from a first-party written response or authoritative corporate record.
- Named V2 football upstream provider(s), or an explicit written statement that provider identities cannot be disclosed.
- Field-level and competition-level source scope, including whether source choice varies over time.
- Explicit distinction between fixture-data upstreams and odds/bookmaker providers.
- Confirmation of the intended private audit and derived-output rights.
- Response date, sender role, source URL/email evidence and a retained hash recorded in the private repository.

## Qualification handling

- A response naming an upstream is a lead, not automatic proof that every sampled event came from that source.
- Preserve provider, API version, endpoint, event ID, competition, season, observation timestamp and field-level provenance separately.
- If provider names are withheld, keep the source-family independence status `unknown`; do not infer a vendor from response shape, website similarity, odds provider IDs or undocumented fields.
- Do not make any provider request beyond the existing daily probe budget while waiting for the response.
- Do not publish raw API payloads or publicly attribute the feed to a third party contrary to the provider's current Terms.
