# E2E Verification: GOAL API Single Source Candidate

**Date:** 2026-12-06
**Target:** GOAL API (provider family: SportsEvents24 anonymous beta sports data API)
**Status:** CANDIDATE (Technical evaluation only; no rights determination)

## 1. Technical Access and Configuration

- **Endpoint:** `https://api.sportsevents24.com/v1/leagues` (catalogue discovery) and `https://api.sportsevents24.com/v1/fixtures` (fixture retrieval).
- **Authentication:** Requires a repository secret `GOAL_API_KEY`. The workflow passes this key from the repository's secrets management system to the collector.
- **Rate Limits:** 100 requests/day/IP, 10 requests/minute/IP, 100 rows/page, 5,000 rows/month/IP. A rolling seven-day window is used once daily.
- **Scope:** Enabled for the Roshn Saudi League 2026/27 tournament ID 5473 only. Duplicate catalogue ID 158003 is excluded due to null timezone-confidence.

## 2. Evidence and Observations

- **Discovery:** Successful catalogue discovery found 98 league records in 44 countries and exactly mapped 15/15 domestic targets, each listing 2025/26 and 2026/27. None of the five cup/international targets is present.
- **Fixture Probe:** The 26 November scheduled fixture probe returned 221 unique scheduled fixtures from 15/15 league calls, with 130 in the next seven calendar dates. Peak single-day volume was 57; the strict 90-per-day threshold is not met.
- **Response Data:** The response returned no explicit `kickoff_utc`; timezone remains unresolved. Provider model probabilities were present on 157 rows and were excluded.
- **Raw Event Payloads:** Retained in tool extraction, not in the repository.

## 3. Data Capture and Storage

- **Fields Captured:** Source URL, retrieval timestamp, parser version, payload SHA-256, stable generated fixture IDs, provider-native source_record_id, per-row record_hash, venue, and timezone (where available).
- **Status:** The API is in `QUARANTINE_ONLY` status. The approved use scope authorizes redistribution, public release, resale, sublicensing and commercial use of data from publicly accessible sources where public_access_evidence is recorded, subject to technical access controls, source switches, explicit excluded_operations, attribution, provenance and record-level quality gates.
- **Notes:** The provider advertises 1,019 leagues across 184 countries, including Saudi Arabia, Japan, China, South Korea, Chile, Uruguay, Brazil, Argentina, USA and Australia. The API free tier is personal/research only, not a public app/site/bot/channel; it has no player data and no free advanced per-match statistics.

## 4. Rights and Legal Determinations

- **Collector Stance:** The OpenFooty Data Engine collector explicitly makes **no legal or rights determination** regarding the GOAL API or its underlying data. The project owner's authorization for redistribution and commercial use applies to the project's intended uses, but this does not override the provider's terms or the technical access controls required to use the API.
- **Provider Terms:** The provider's terms expressly grant no licence to the underlying sports data and put third-party rights clearance on the user. Raw-feed redistribution is prohibited.
- **Conclusion:** The GOAL API is a **discovery-only / rights hold** candidate. It is not a substitute for the separately licensed CC BY static dataset. The project owner's authorization does not imply a license to the provider's data or its redistribution.

## 5. Canonical Ingestion and Provider Promotion

- **Canonical Ingestion:** The GOAL API is not approved for canonical ingestion. It remains a candidate for technical evaluation and discovery only.
- **Provider Promotion:** The project does not promote the GOAL API as a primary data source. The project's primary sources are those that require no paid API key, subscription, or payment, as per the project guidelines.

## 6. Pending Items

- **Timezone Resolution:** The API does not provide `kickoff_utc`. The project must resolve this through other means (e.g., official league schedules) before any fixture can be considered for canonical use.
- **Identity Validation:** The provider's roster and fixture data must be validated against official club/league lists before any canonical team or fixture IDs can be created.
- **Coverage Expansion:** The current scope is limited to the Roshn Saudi League 2026/27. The project must verify coverage for the remaining 19 target competitions before the API can be considered for broader use.

## 7. Test Evidence

- **Evidence:** `config/source_controls.json:1139-1143`
- **Excerpt:** `"status": "QUARANTINE_ONLY", "approved_use_scope": "Project owner authorizes redistribution, public release, resale, sublicensing and commercial use of data from publicly accessible sources where public_access_evidence is recorded. Technical access controls, source switches, explicit excluded_operations, attribution, provenance and record-level quality gates remain enforced.", "notes": "Public anonymous beta API; no signup or API key required, and the provider explicitly documents automated structured access. Enabled for the Roshn Saudi League 2026/27 tournament ID 5473 only; duplicate catalogue ID 158003 is excluded because it duplicates the same fixtures with null timezone-confidence. Quarantine collector requests a rolling seven-day window once daily, respects 100 requests/day/IP, 10 requests/minute/IP, 100 rows/page and 5,000 rows/month/IP, waits at least 6."`