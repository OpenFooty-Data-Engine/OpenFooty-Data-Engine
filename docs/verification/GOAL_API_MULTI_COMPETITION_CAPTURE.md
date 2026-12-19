> **Removed 16 December 2026:** the GOAL API workflow and adapter were deleted. This document is retained as historical evidence.

# GOAL API multi-competition fixture capture

## Purpose
A recurring, bounded technical capture of GOAL API fixture observations for the configured 20 target competitions. It extends the one-off French Ligue 2 trial into a repeatable Layer 4 evidence stream.

## Execution
- Workflow: \`.github/workflows/goal-api-multicomp-fixture-capture.yml\`
- Schedule: daily at 03:47 UTC (06:47 EAT).
- Secret: \`GOAL_API_KEY\`.
- Window: current UTC date through seven days after it (eight calendar dates).
- Request cap: 220 per run; baseline is 20 league lookups + 20 × 8 date queries = 180 before pagination.
- A request gap is enforced; there are no automatic retries. HTTP 401, 403, 429, other non-2xx responses, malformed JSON, missing pagination metadata and non-progressing pagination stop the collector.
- Raw response bodies, SHA-256 hashes, retrieval timestamps, status codes and rate-limit headers are retained in the Actions artifact for 90 days.

## Identity and data handling
Competition resolution requires an exact competition name and exact configured region. Ambiguous or region-mismatched league results remain unresolved; no fuzzy matching is used. Provider-native league, fixture, team and season identifiers are preserved. UTC kickoffs must be timezone-aware UTC values; query-date mismatch is reported. Raw lifecycle status is preserved.

## Isolation
This is a quarantine-only evidence collector. It does not write to the canonical repository/database, assign canonical fixture identities, count GOAL as independent corroboration, train the model, create predictions, or change source priority. Unresolved competitions and incomplete date pages are reported as gaps, not proof that no fixtures exist.

This is a technical data-quality workflow. It does not make legal, rights, publication or licensing determinations.
