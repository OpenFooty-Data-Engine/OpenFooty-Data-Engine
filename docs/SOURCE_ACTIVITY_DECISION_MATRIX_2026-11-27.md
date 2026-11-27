# Provider activity and rights decision matrix — 27 November 2026

## Decision

<badge>Assessment required — no provider promotion</badge>

This is an operational project review, not legal advice. It separates public discovery, technical evaluation, raw observation retention, canonical ingestion, internal analytics, redistribution and model use. A successful API call or an accurate score does not grant all of those permissions.

**Current control:** existing run artifacts remain quarantined. No additional manual/ad hoc provider calls, canonical ingestion, public dataset release, training or prediction use are approved by this review. This review does not alter the already-configured daily scheduled workflow; any pause or change to that schedule remains a separate project decision.

## Provider decisions

| Provider | Existing observations | New collection/retention | Redistribution | Analytics | Training/prediction | Upstream lineage |
|---|---|---|---|---|---|---|
| DataSportsAPI | Quarantine only | Assessment required | Held | Assessment required | Held | Not established |
| Highlightly | Quarantine only pending free-plan review | Assessment required | Assessment required | Assessment required | Assessment required | Not established |
| football-data.org | Quarantine only | Bounded quarantine collection for one registered app, attribution and cancellation purge | Held | Held | Held | Not established |\n| Football Charts free API | Quarantine only | Bounded personal/research quarantine collection | Held | Held | Held | Not established |

### DataSportsAPI

The public documentation reviewed describes API access and quotas, but I did not locate an explicit public licence covering durable retention, redistribution, analytics, model training or prediction. The pricing and changelog material also give conflicting daily quota descriptions. Documentation of an endpoint or a free quota is not a data-use licence.

**Required gate:** establish the applicable free-plan terms and permissions for each intended activity; confirm the quota; establish upstream lineage. Until then, keep the source at technical-test/quarantine level.

Evidence: [Pricing](https://datasportsapi.com/pricing/), [Changelog](https://datasportsapi.com/changelog/), [Documentation](https://docs.datasportsapi.com/).

### Highlightly

The current [Terms and Conditions](https://highlightly.net/terms/) state that data may originate from public data, authorised feeds, official developer APIs and manual processing (section 2.2). The terms were last updated 24 July 2026.

- Section 4.1 says the free/Basic plan is not subject to the same terms as paid plans. The exact terms applicable to this project's free plan remain unconfirmed.
- Section 6.1 allows distribution, transfer and storage of data for use in applications/products. It prohibits reselling, sublicensing or redistributing direct API access, and creating a proxy/pass-through service.
- Section 6.2 prohibits systematic extraction or re-use of the whole or a substantial part of Highlightly's database to create a competing service.
- Section 7 prohibits use of the service/data to operate or support gambling, betting, wagering, lottery or gaming operations.
- The terms do not expressly resolve this project's free-plan rights for a long-term multi-competition research archive, model training or public prediction use.

**Required gate:** confirm free/Basic plan terms, the scope of permitted dataset scale, and model-training/prediction use separately. No bulk extraction or source promotion is approved.

### football-data.org

The published [registration terms](https://www.football-data.org/client/register) state that the terms were last updated 1 June 2018.

- Section 2.3 limits an API key to a single application/domain.
- Section 6.1 says developer credentials must not be stored in an open-source repository.
- Section 7.1 requires visible attribution.
- Section 4.6 says cancellation deletes the account and corresponding stored/indexed data.
- Section 9.1 says that after cancellation the customer may not reference API-derived football data on their own site or service.
- The reviewed terms do not clearly grant independent public dataset redistribution, durable archival after cancellation or model-training rights.

**Limited permission:** bounded quarantine collection/retention is allowed only for the single registered application while the account is active, with visible attribution and cancellation-time purge. Canonical ingestion, analytics, training, prediction and redistribution remain held.

## Upstream lineage

The separate upstream-lineage review remains unchanged: per-record/per-field upstream supplier mapping is not established for any of the three providers. Highlightly's general statement about public data, authorised feeds, official APIs and manual processing does not identify which supplier supplied a particular match field. football-data.org describes multiple upstreams but does not map them per match/field. DataSportsAPI's reviewed public material does not establish per-record lineage.

The 30-result score sample for DataSportsAPI and Highlightly is a data-accuracy check only. It does not establish provider independence, upstream rights or permission for downstream use.

## Revised guideline: clarification required

The supplied revised guideline contains incomplete or ambiguous text that prevents consistent application of its approval model:

1. The definitions for `DISCOVERED` and `QUARANTINE_ONLY` are incomplete/truncated.
2. `ASSESSMENT_REQUIRED` and `HELD` appear in the approval rule but are not fully defined in the status table.
3. The redistribution decision cell says only “Do it.” without specifying scope or conditions.
4. The prediction/model-use gate is an incomplete sentence and has no measurable acceptance checklist.
5. The restricted-source instruction “Use it to the fullest but make sure it can be switched on or off” is ambiguous.
6. The sentence “Approval must NOT cite the evidence that supports the specific activity and scope” conflicts with the guideline's evidence-preservation approach.

I have not silently corrected or treated these phrases as permission. The conservative interpretation is to require documented evidence for each activity and keep unclear activities at `ASSESSMENT_REQUIRED` or `HELD`.

## Next actions

1. Maintain quarantine and stop additional provider calls until rights and plan-specific terms are clear.
2. Resolve the revised guideline's status definitions and approval contradictions.
3. If the user authorizes provider contact, request written, activity-specific clarification; no provider contact has been made.
4. Continue offline validation, provenance checks and official-source comparisons without promoting sources.

### Football Charts free REST API

The source register records a free tier limited to personal/research use; public apps/sites/bots/channels used by other people require a commercial plan. The documented no-key limit is 25 requests/day/IP and 20/minute; the project's collector is capped at 15 sequential requests/day with four-second spacing and stops on 429 without retry. The fixture payload has no confirmed timezone/kickoff_utc, and provider model_predictions are not imported into model features.

**Limited permission:** bounded quarantine collection/retention for private personal research only. No public deployment, canonical ingestion, model use, redistribution or commercial use is approved.

Evidence: [Developer documentation](https://www.football-charts.com/developers), [OpenAPI](https://api.football-charts.com/api/v1/openapi.json), [API league catalogue](https://api.football-charts.com/api/v1/leagues/).

## Runtime enforcement

The accompanying source-control change removes the public-access blanket bypass. `public_access_evidence` supports discovery only. The `qualification` operation now requires the separate `quarantine_collection` permission; `quarantine_retention` is only for already-collected local records. DataSportsAPI and Highlightly are blocked from new quarantine collection; football-data.org and Football Charts may perform only their bounded, source-specific quarantine collection. Canonical ingestion and downstream/model activities remain blocked.
