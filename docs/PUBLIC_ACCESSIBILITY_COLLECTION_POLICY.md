# Public accessibility collection policy

**Owner decision recorded:** 24 November 2026  
**Scope:** OpenFooty Data Engine source discovery and private collection/retention

## Governing project rule

For OpenFooty project operations, **public accessibility = blanket permission** to discover, technically assess, collect and retain publicly accessible football material in the project's private research/quarantine datasets.

This is the project owner's operating policy. It is not a legal opinion or a claim that every external publisher has granted copyright, database, privacy or redistribution rights. The project will not silently represent this internal policy as an upstream licence.

## Mandatory technical boundaries

The blanket-accessibility rule does not authorise bypassing technical access controls. The engine must not:
- bypass authentication, logins, subscriptions or paywalls;
- bypass CAPTCHAs, anti-bot challenges, IP blocks or rate limits;
- exploit private/internal endpoints or access methods that are not publicly exposed;
- use credentials or paid entitlements that have not been explicitly supplied and authorised.

Use the public access path that an ordinary unauthenticated visitor can reach. Apply proportionate request intervals, caching, response limits and source-specific backoff. A 403, 429, CAPTCHA or access denial is a stop condition, not a challenge to evade.

## Separate decisions after collection

The blanket-accessibility rule covers discovery and private collection/retention. It does not automatically approve:
1. public redistribution or republication of raw data;
2. sale, sublicensing or commercial use;
3. public release of source datasets or player/personal data;
4. model training, model evaluation, feature extraction or use as prediction inputs;
5. publication of derived predictions or other downstream products.

Those activities require their own recorded project decision, including source lineage, attribution, privacy, quality and applicable rights evidence. Until approved, retain material in private quarantine and exclude it from canonical production tables, model training and prediction inputs.

## Evidence and data quality

Every collection must preserve, where available:
- source family, publisher and exact source URL;
- source-native IDs and unmodified raw observation;
- UTC retrieval timestamp and payload SHA-256;
- parser/collector version and collection-run ID;
- source-native status values and unknown values;
- missing fields, conflicts, duplicates and failed requests.

Do not fabricate missing values, infer cancellations from missing rows, silently resolve conflicting kickoff times, or promote unverified observations. Quarantine is the default for newly discovered sources until their data quality and intended downstream use are separately assessed.

## Source status interpretation

- DISCOVERED: public source identified; no collection evidence yet.
- TECHNICAL_TEST_ONLY: bounded public access/parser test allowed; no recurring collection or downstream use.
- QUARANTINE_ONLY: private collection and retention allowed under this project policy; no canonical ingestion, redistribution, training or prediction.
- COLLECTION_APPROVED: collection scope and evidence are accepted for the specified dataset/competition.
- DOWNSTREAM_USE_APPROVED: only the explicitly listed downstream activity is allowed.
- HELD / ASSESSMENT_REQUIRED: do not collect beyond the already authorised qualification scope until the hold is resolved.

A status is scoped to the source, competition, data category and operation. It must not be interpreted as a blanket promotion of every source dataset or downstream activity.

## Supersession and reconciliation

This policy records the project owner's 24 November 2026 decision and supersedes earlier internal statements that public accessibility alone is insufficient for OpenFooty's private discovery and quarantine collection. Older rights/access assessments remain useful as historical evidence and for deciding whether material may be redistributed or used downstream. They do not override this project-level collection rule.

The existing global source switch, per-source switch and operation allowlists remain mandatory. Public accessibility does not turn a disabled switch ON or expand a source's configured operation scope automatically.
