# Public accessibility collection policy

## Project-owner default

**Public accessibility is the default basis for private research collection and analysis.** It does not override explicit source-specific restrictions, user-requested holds, technical-access boundaries or downstream-readiness gates. It does not by itself promote a source or authorize production ingestion.

## Operational controls

- Global and per-source ON/OFF switches control new network retrieval.
- Do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks, rate limits or other technical restrictions.
- Preserve source-native provenance, timestamps, hashes and conflicts where collection is permitted.
- A public catalogue, accessible endpoint or green technical test is not proof of full fixture coverage, upstream rights or production readiness.
- Explicit user instructions that restrict a source override the general default.

## Private model use

Training and prediction are permitted only when:
1. the source status is `COLLECTION_APPROVED` or `DOWNSTREAM_USE_APPROVED`;
2. the corresponding `model_readiness.training` or `model_readiness.prediction` flag is true; and
3. the record/feature-level Model Data Readiness Gate passes.

Quarantine-only, technical-test-only, held, discovered and assessment-required sources are not model-ready by default. OpenFootAPI and SportsEvents24 are explicitly excluded from training and prediction. Turning a retrieval switch OFF does not erase retained data, but it does not bypass these model-use gates.

## Canonical ingestion and redistribution

Canonical ingestion requires `DOWNSTREAM_USE_APPROVED`; quarantine data are not automatically promoted. Public redistribution, resale, sublicensing, public release and commercial use remain separate decisions and must respect applicable publisher terms and licences.

## Current source-specific restrictions

- Open-matchday is HELD and its source switch is OFF; do not call fixture CSV endpoints.
- SportsEvents24 is technical-test-only and OFF, with no recurring collection or new artifact retention.
- OpenFootAPI is manual-only qualification with a per-run 18+ gate; raw response artifacts are not retained.
- TheSportsDB remains qualification-only while API-Football-linked upstream rights are unresolved.
- SportsAPI Pro and the TopMarx Fantasy SPL mirror remain OFF; no external contact or API calls are authorized.
