Based on source evidence review (e.g., OpenFootball documentation in docs/PROGRESS_TRACKER.md:12-14, docs/source_capability_matrix.v1.json:1700), no currently documented provider guarantees both source-native fixture IDs and timezone-aware kickoff instants. OpenFootball explicitly notes that it does not define a timezone for source records, requiring manual interpretation (e.g., Europe/London assumption). 

**Qualifying Providers:** None proven from source evidence.

**Safe Smoke-Test Plan:**
1. Select a single, low-priority, non-canonical fixture candidate from the retained review packet (e.g., one of the 30 audited rows from docs/PROGRESS_TRACKER.md:12-14).
2. Execute a read-only, non-ingestion adapter call against the source endpoint (if one exists and is not explicitly blocked by terms in docs/FULL_SOURCE_UTILISATION_PRIORITIES_2026-11-20.md:26-28).
3. **Crucially:** Retain the *entire* raw HTTP response payload and associated metadata (request time, source URL, adapter version) in a designated, non-canonical, time-stamped quarantine artifact (e.g., `quarantine/raw_response_<timestamp>.json`).
4. **Guardrail:** Absolutely no data transformation, canonical ID assignment, database write, or identity mapping is permitted. The process must terminate after quarantine storage.
5. **Validation:** Offline validation confirms the raw response structure is captured without state mutation (as per docs/FULL_SOURCE_UTILISATION_PRIORITIES_2026-11-20.md:81).