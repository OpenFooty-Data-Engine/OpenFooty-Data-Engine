# Provider upstream-lineage disclosure review — 26 November 2026

## Decision

**Per-record upstream lineage is not established for any of the three reviewed providers.** Their public materials disclose different levels of information about data sourcing, but none of the reviewed match/fixture API contracts identifies the upstream feed supplier for an individual match or field.

Provider-level request provenance remains available in OpenFooty: request URL, retrieval timestamp, response hash and provider-native IDs. That proves which API response OpenFooty received; it does not prove where the API provider obtained the underlying fact.

## Provider findings

### DataSportsAPI

- Its About page identifies DataSportsAPI as a product of Noventra Software Ltd and says the API issues its own stable IDs.
- The fixture model describes fixture fields and refers generically to “the source” for some supplied facts, but the public materials reviewed do not identify the upstream supplier(s).
- No per-fixture upstream provider identifier is documented in the reviewed fixture schema and endpoint references.

**Assessment:** `NOT_DISCLOSED_PER_RECORD`.

Sources: [DataSportsAPI About](https://datasportsapi.com/about/), [fixture data model](https://datasportsapi.com/docs/reference/), [fixture endpoints](https://datasportsapi.com/docs/fixtures/).

### Highlightly

- Its Terms, section 2.2, state that service data comes from publicly available data, authorised data feeds and official developer APIs.
- The Terms also say data is automatically fed from different feeds and may involve manual processing.
- The API documentation describes a `source` field for highlight/video records (the origin of the clip, such as YouTube, Twitter, Reddit or ESPN). That is not a per-match source field for fixture or score data.

**Assessment:** `MIXED_INPUTS_DISCLOSED_NO_PER_MATCH_LINEAGE`.

Sources: [Highlightly Terms](https://highlightly.net/terms/), [Highlightly Football API documentation](https://highlightly.net/football-api/documentation/).

### football-data.org

- Its About page explicitly says the service has “different upstreams”, performs manual data checking each day and uses automatic QA services.
- Its public API resource documentation describes match, team and competition data but does not document the upstream supplier for each match or field.
- Its FAQ requires provider-wide attribution (“Data provided by football-data.org”). This identifies the API provider, not the upstream origin of an individual result.

**Assessment:** `MULTIPLE_UPSTREAMS_DISCLOSED_NO_PER_MATCH_MAPPING`.

Sources: [football-data.org About](https://www.football-data.org/about), [API resource documentation](https://docs.football-data.org/general/v4/resources.html), [attribution FAQ](https://www.football-data.org/documentation/faq).

## Consequence for qualification

| Question | Finding |
|---|---|
| Can we identify which API returned a row? | Yes — provider-level request provenance is captured |
| Can we identify the provider-native fixture/team IDs? | Yes |
| Can we identify the upstream feed behind each match or score? | Not from the public materials reviewed |
| Can we assume vendors are independent because their API names differ? | No |
| Can cross-provider agreement alone prove independent corroboration? | No |
| Can any provider be promoted on lineage grounds? | No |

The 30 upcoming fixture sample and 30 completed-result sample remain useful for event/score agreement against official sources. They do not establish that the providers' underlying data pipelines are independent.

## Required next step

Seek written descriptions of upstream feed sources and per-record/per-field lineage capabilities from the providers before making independence claims. Do not contact providers or share credentials without explicit authorization. If providers cannot or will not disclose record-level lineage, retain that uncertainty in the qualification matrix and use official competition/club sources as independent validation where possible.

## Project safeguards

- Preserve raw observations and their hashes; never replace provider values silently.
- Keep provider-native IDs distinct from any upstream IDs.
- Add upstream-source identifiers only when the provider actually supplies them and the value can be verified.
- Keep all observations quarantined until rights, integrity, coverage and lineage acceptance gates pass.
- Do not activate prediction or change model weights based on this review.

Machine-readable findings: [`provider_upstream_lineage_review.v1.json`](provider_upstream_lineage_review.v1.json).
