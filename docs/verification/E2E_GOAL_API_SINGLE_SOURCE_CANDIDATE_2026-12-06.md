# E2E Goal API Single Source Candidate Review (2026-12-06)

This document tracks the evaluation of the GOAL API as a single source candidate for fixture and result data.

## Identity Authority and Scope

The OpenFooty Data Engine remains the identity authority. The official membership evidence confirms that the canonical team IDs are `9a1b3a22-3f75-4e27-ab05-244db9bcf971` and `afc8affa-f823-454d-baee-826ec761f2d0`. These are distinct from the application's legacy Sportmonks-derived `canonical_entity_id` namespace. The engine must not use app-side logic from `provider_entity_crosswalk.py` or write application-specific IDs.

## Current Status

1. **GOAL API Provider Links:** Unapproved. No source-to-canonical mapping has been approved for this provider.
2. **Canonical Fixture IDs:** Unassigned. No fixture has been assigned a canonical ID based on this source.
3. **Fixture Policy:** The engine maintains a strict one-provider fixture policy, prioritizing verified, canonical sources over unapproved candidates.

## Conclusion

GOAL API is currently not a suitable single source candidate for canonical ingestion due to unapproved links and unassigned fixture identities. Further review requires explicit identity approval from the engine's canonical registry.
