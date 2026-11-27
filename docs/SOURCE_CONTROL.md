# Source controls

## Current rule

**Public accessibility is discovery evidence only. It is not permission for collection, retention, canonical ingestion, analytics, training, evaluation, prediction, redistribution or commercial use.** Each activity requires an explicit source-specific `activity_permissions` flag and a compatible lifecycle status in `config/source_controls.json`.

The revised Data Access & Rights Guideline supersedes the former blanket-private-use rule. A provider's public endpoint, a successful request, or an accurate fixture/score does not grant all downstream rights. Provider rights, upstream lineage, technical access and record quality are separate gates.

## Activity permissions

The registry requires an explicit boolean for each activity:

- `discovery`: inspect public documentation and source evidence.
- `technical_evaluation`: bounded technical checks that do not collect a dataset.
- `quarantine_collection`: make a bounded network request that retrieves new raw observations into quarantine.
- `quarantine_retention`: retain already-collected raw observations locally for audit; this is not permission to make new requests.
- `collection_retention`: production collection and durable retention.
- `canonical_ingestion`: write observations into canonical entities/tables.
- `analytics`: use source data for internal analytics/research.
- `training`, `evaluation`, `prediction`: each is separately gated.
- `redistribution`: provide source data to third parties or publish datasets.
- `commercial_use`: commercial deployment/use.

A permission for one activity never implies another. `model_readiness` is a separate feature-readiness signal and cannot grant data-use permission.

## Lifecycle states

- `DISCOVERED`: source identified; discovery only.
- `ASSESSMENT_REQUIRED`: source/activity assessment is incomplete; no collection or downstream use.
- `TECHNICAL_TEST_ONLY`: bounded technical evaluation; new raw capture is allowed only if `quarantine_collection=true`.
- `QUARANTINE_ONLY`: existing raw observations may be retained if `quarantine_retention=true`; new quarantine collection requires its own explicit permission. Canonical and downstream use are blocked.
- `COLLECTION_APPROVED`: production collection/retention is allowed only when `collection_retention=true`; downstream use remains blocked.
- `DOWNSTREAM_USE_APPROVED`: each downstream operation still requires its own explicit permission.
- `HELD` and `REJECTED`: collection and downstream use are blocked; discovery may continue for reassessment.

Lifecycle status and activity permissions are both required. Neither can override the other.

## Runtime operation mapping

`src/openfooty/source_control.py` applies these controls:

| Operation | Required permission | Lifecycle requirement |
|---|---|---|
| discovery | `discovery` | no collection status implied |
| technical_evaluation / local_audit / live_probe / reconciliation | `technical_evaluation` | TECHNICAL_TEST_ONLY or later eligible state |
| qualification | `quarantine_collection` | TECHNICAL_TEST_ONLY, QUARANTINE_ONLY or approved later state |
| quarantine_collection | `quarantine_collection` | TECHNICAL_TEST_ONLY, QUARANTINE_ONLY or approved later state |
| quarantine_retention | `quarantine_retention` | TECHNICAL_TEST_ONLY, QUARANTINE_ONLY or approved later state |
| collection / refresh / download | `collection_retention` | COLLECTION_APPROVED or DOWNSTREAM_USE_APPROVED |
| canonical_ingestion / analytics / training / evaluation / prediction | matching permission | DOWNSTREAM_USE_APPROVED |
| redistribution / public_release / resale / sublicensing | `redistribution` | DOWNSTREAM_USE_APPROVED |
| commercial_use | `commercial_use` | DOWNSTREAM_USE_APPROVED |

The global and per-source switches gate network operations. Turning a switch ON does not grant rights. Turning it OFF does not erase existing records; offline use still requires explicit activity permission and compatible lifecycle status.

## Current bounded source decisions

- **DataSportsAPI and Highlightly:** existing observations may remain quarantined; new quarantine collection is blocked pending free-plan/data-use clarification.
- **football-data.org:** bounded quarantine collection is allowed only for the single registered application while the account is active, with visible attribution and cancellation-time purge. Canonical ingestion, analytics, model use and redistribution remain blocked.
- **Football Charts free API:** bounded quarantine collection is allowed for personal/research use within the documented free-tier limits. Public apps/sites/bots/channels and downstream/model use require separate permission.
- **OpenFootball CC0 sources:** explicit CC0 evidence is recorded, but lifecycle and record-quality gates still apply.
- **OpenLigaDB:** ODbL rights are recorded, but new network collection is retired by project decision; offline use still requires explicit permissions and a compatible status.
- Other sources remain governed by their individual registry permissions; public access alone does not enable collection or downstream use.

## Provenance and quality

Preserve raw provider observations, provider-native IDs, source URLs, retrieval timestamps, raw response hashes and raw-record hashes. Keep official corrections as separate overlays. Exclude records/features when identity, result, kickoff, lifecycle, freshness, completeness, source rights or upstream lineage cannot be established. Preserve NULL/unknown; do not impute missing values as zero. Do not globally remap a provider entity to fix an isolated conflict.

## Technical safeguards

Use proportionate request budgets, caching, jitter, backoff and response limits. Do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks or rate limits. Do not retry after a 429 or access denial unless the source's documented policy explicitly permits it. Public redistribution and commercial use require separate approvals and must preserve applicable attribution/share-alike notices.
