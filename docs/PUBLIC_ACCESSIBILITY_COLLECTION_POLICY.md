# Public accessibility collection policy

## Project-owner rule

**Public accessibility = blanket permission** for private collection, retention, analysis, internal canonical ingestion, model training, evaluation and prediction. No per-source operation allowlist or source lifecycle status is required. `HELD`, `REJECTED`, `QUARANTINE_ONLY` and `TECHNICAL_TEST_ONLY` are descriptive labels only; they do not block private use.

This is OpenFooty's internal project-owner policy. It does not claim to override applicable law or grant commercial/public redistribution rights beyond the publisher's published terms.

## Operational controls

- Global and per-source ON/OFF switches control new network retrieval only.
- An OFF switch does not block offline analysis or model use of data already retained.
- Do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks, rate limits or other technical restrictions.
- Keep request volumes within normal published limits and preserve raw responses/hashes where practical.

## Private model use

Private training, evaluation, back-testing and prediction are permitted for publicly accessible source data. No separate source-by-source rights approval is required solely for these private activities. Data quality is handled per record/feature under `docs/MODEL_DATA_READINESS_GATE.md`; incomplete or conflicting rows remain available as observations but must not be misrepresented as confirmed facts.

## Separate decisions

Public redistribution, resale, sublicensing, public release and commercial use are separate from private model use. Preserve publisher attribution and licence notices. Where a publisher's licence is non-commercial (for example CC BY-NC 4.0), do not use that dataset in a commercial product or publicly redistribute it without a separate applicable licence.
