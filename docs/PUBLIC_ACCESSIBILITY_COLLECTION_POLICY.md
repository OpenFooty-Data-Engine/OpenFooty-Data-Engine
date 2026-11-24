# Public access and data rights policy

**Current policy:** OpenFooty Data Access & Rights Handling Guideline v1.0, 23 November 2026. This document supersedes the former blanket-private-use rule.

## Governing principle

**Public accessibility is not, by itself, permission.** A public webpage, API endpoint, GitHub release, downloadable file or public repository does not automatically authorize collection, retention, canonical ingestion, analytics, training, evaluation, prediction, redistribution or commercial use.

The exact upstream licence, terms of use, access conditions, data lineage and intended activity must support each permission. A downstream compilation cannot grant rights it does not own or override upstream restrictions.

## Separate decisions

1. **Discovery:** identify a source and inspect public documentation, licence notices and access conditions. Discovery does not authorize data collection.
2. **Technical evaluation:** conduct only bounded tests permitted by the source's access conditions. Do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks, robots rules or rate limits. Material captured for a technical test is not automatically approved for production.
3. **Collection and retention:** collect or retain data only when the source terms support the exact collection method, fields, frequency, retention period and purpose. Raw quarantine retention is separate from production collection.
4. **Redistribution:** public release, raw-data redistribution, resale, sublicensing and publication are separate permissions. Preserve attribution, licence notices and share-alike obligations.
5. **Prediction and model use:** canonical ingestion, analytics, training, evaluation and prediction each require an explicit source permission and the appropriate lifecycle status. Model readiness and record-level quality are additional gates, not substitutes for rights permission.

## Source lifecycle states

| State | Meaning |
|---|---|
| DISCOVERED | Public information identified; no collection or model use implied |
| TECHNICAL_TEST_ONLY | Bounded technical evaluation only; no production use implied |
| QUARANTINE_ONLY | Only the explicitly approved raw-observation quarantine scope may be retained; canonical ingestion and model use are blocked |
| COLLECTION_APPROVED | Collection and retention are approved for the documented scope; downstream model use is not implied |
| DOWNSTREAM_USE_APPROVED | Only activities explicitly enabled in the source's activity permission map are approved |
| HELD | Relevant activities remain blocked pending documented review |
| REJECTED | Source is not approved for the relevant activity |

A status never overrides a more restrictive source term. Missing or false permissions fail closed.

## Machine-enforced controls

The authoritative registry is `config/source_controls.json` (schema v2). Every source declares explicit booleans for:

- discovery;
- technical evaluation;
- quarantine retention;
- collection/retention;
- canonical ingestion;
- analytics;
- training;
- evaluation;
- prediction;
- redistribution; and
- commercial use.

The global and per-source ON/OFF switches control new network retrieval only. They do not grant rights. Offline model use is allowed only when the matching activity permission is true, the source status is DOWNSTREAM_USE_APPROVED, and model_readiness is true for training/prediction.

## Current narrowly approved scopes

- **OpenLigaDB:** private internal collection, retention, canonical ingestion, analytics, training, evaluation and prediction are approved under ODbL 1.0 for the data, subject to attribution and share-alike conditions if a modified database is publicly distributed. API access is separately subject to fair-use polling, caching, staggered requests, a meaningful User-Agent and backoff. Public raw-database redistribution and commercial deployment are not approved by this project. See [ODbL licence](https://openligadb.de/en/license) and [API terms](https://openleaguedb.net/en/terms-of-use).
- **OpenFootball football.json (`openfootball`):** private collection, retention, canonical ingestion, analytics, training, evaluation and prediction are approved under its published CC0 1.0 dedication. Public release and commercial deployment remain separate project decisions. See [licence](https://github.com/openfootball/football.json/blob/master/LICENSE.md).
- **OpenFootball Football.TXT (`openfootball_football_txt`):** CC0-1.0 is verified for the currently configured `openfootball/europe` repository and rechecked per catalogue entry; `openfootball/world` is not currently configured. Permission is limited to candidate collection/retention in quarantine; freshness and quality remain unqualified. No canonical ingestion, analytics, training, evaluation, prediction, redistribution or commercial use is approved.
- **SportsAPI Pro:** bounded private audit/quarantine retention is approved within the documented request limits; upstream provider identity and row-level lineage remain unresolved. Canonical ingestion, analytics, training, evaluation, prediction, redistribution and commercial use are not approved.
- **Open-matchday and 11footy:** bounded technical evaluation only; their source switches are OFF and no new collection or durable retention is approved while upstream rights/lineage remain unresolved.
- **Other sources:** no collection, retention, canonical ingestion or model use is approved unless their exact source terms and upstream lineage support the relevant activity. TheSportsDB is rejected under the strict no-key project constraint. A public release notice or source switch is not enough.

## Data quality remains a separate gate

Rights approval does not make a record accurate. Preserve source-native observations and provenance; keep corrections in separate overlays; quarantine identity conflicts; retain missing values as NULL/unknown; never impute missing statistics or kickoff times as zero; and apply freshness, lifecycle, duplicate, score and fixture-identity checks at record/feature level.

Historical reports and dated source reviews may contain the superseded blanket-permission language. They remain historical evidence and must not be treated as current authorization. The current registry and v2 capability matrix are authoritative.
