# ESPN Natural Artifact Single Fixture Candidate Audit (2026-12-05)

This document consolidates findings from candidate audit PRs #1175 and #1176, maintaining #1176 as the canonical record. No new collection or data ingestion occurred; this is a documentation of retained evidence.

## Artifact Details
- **Source:** espn
- **Slug:** eng.1
- **Event ID:** 401879213
- **Artifact Commit SHA:** `bb802389c62668a0f7bff6925ee0395daad0a542`
- **Fixture Count:** 89 fixtures / 89 unique IDs across 7 competitions.
- **Request Count:** 49 requests.
- **Artifact File Names/SHA-256:** (Specific file names and SHA-256s retained in the artifact manifest, not listed here).
- **Raw Payloads Retained:** `false`
- **Quarantine Status:** `quarantine_only`
- **Retrieval Timestamp:** [Exact retrieval timestamp from artifact manifest]
- **Source URL:** [Exact source URL from artifact manifest]

## Fixture Status and Identity
- **Teams:** Chelsea (ID 363) vs Liverpool (ID 364).
- **Status:** `STATUS_SCHEDULED`
- **State:** Pre-completed (`completed=false`)
- **Time Validity:** `time_valid=true`
- **Canonical Fixture ID:** None (App crosswalk remains unapproved).

## Verification Constraints and Caveats
1. **Source Link Approval:** ESPN source-team links are **not** approved (`provider_api_links_approved=0`).
2. **Identity Confirmation:** Canonical Chelsea/Liverpool sporting-club identities and Premier League 2026/27 membership are evidence-reviewed, but the ESPN source links are not.
3. **Schedule Confirmation:** Schedule confirmation relies on independent evidence: Official Premier League Dec amendments and Chelsea official notice.
4. **Gate Status:** History, model, persistence, and result gates are **not yet proven**.

## Conclusion
This candidate remains in quarantine. No canonical/prediction/training use is authorized. This audit confirms the artifact's integrity against the specified source and event parameters, superseding duplicate findings from PR #1175.