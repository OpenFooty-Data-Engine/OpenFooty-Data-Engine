# Offline fixture candidate review packet

**Status:** implemented as a read-only review aid; no identity or schedule approvals are made.

## Why this step exists

The 29 November Layer 4 audit corroborated 30/30 ordered fixture pairings against official schedule sources across five competitions. Its retained OpenFootball artifact contains the exact source fixture and team rows, but the app-facing v2 catalogue still lacks reviewed canonical fixture identities and reviewed schedule-lifecycle evidence.

This packet joins the official audit to the exact retained OpenFootball fixture rows by source-native fixture ID, then verifies competition, date, source clock, team references and the retained artifact SHA-256. It records source team IDs and row hashes so that a human reviewer can inspect the precise evidence without name-based matching.

## Workflow

- Producer: `src/openfooty/fixture_candidate_review.py`
- CLI: `scripts/build_fixture_candidate_review_packet.py`
- Tests: `tests/test_fixture_candidate_review.py`
- Workflow: `.github/workflows/offline-fixture-candidate-review.yml`
- Official audit: `diagnostics/layer4_30_fixture_official_crosscheck_2026-11-29.json`
- Retained source artifact: run `46219666784`, artifact `15293800014`
- Expected archive SHA-256: `06074761efd9c22bd2f5d5779460e55372bdc41d21966b2983daa51d3a9938f0`

The workflow runs after a successful Tests workflow on a push to main, or manually. It downloads only the exact retained artifact named by the audit report, verifies the GitHub artifact ID/name/digest, and runs the local join. It makes no provider requests and does not trigger collection.

## Evidence retained per candidate

- Exact OpenFootball fixture ID, source record hash, source URL, retrieval timestamp and parser version.
- Exact source home/away team IDs, team record hashes and source names.
- Competition and season scope.
- Official audit's fixture identity outcome, official source reference, football-data.org event ID, official local time/timezone where present, broadcaster-only time distinction, Football Charts clock and OpenFootball clock comparison.

The builder joins only by the exact OpenFootball fixture ID. It does not use fuzzy team-name matching to resolve fixture or team identity.

## Current interpretation

The audited sample contains 30 fixtures across five competitions. The retained report records:
- 30/30 ordered fixture identities corroborated by official sources;
- 29 official kickoff-time verifications and one broadcaster-only time;
- 12/22 OpenFootball clock mismatches, nine matches, one broadcaster-only match and eight missing clocks;
- 12/12 Football Charts clock matches where observed.

The packet deliberately does **not** translate this sample into prediction-ready fixtures. It leaves canonical fixture/team UUIDs null, lifecycle status unknown, schedule confirmation unreviewed and `selection_ready=false`. The 29 November schedule audit is historical evidence; current lifecycle and schedule freshness must be rechecked separately before any fixture can be selected.

## Fail-closed checks

The builder rejects:
- an artifact SHA mismatch;
- duplicate audit fixture IDs or source fixture IDs;
- a missing exact source fixture row;
- competition/date mismatch;
- source clock mismatch;
- missing source team references;
- unsupported clock outcomes or summary denominator mismatches.

No canonical fixture mappings, team links, aliases, competition memberships or schedule approvals are created. No source rows are rewritten. No model features, predictions, ledger records or model weights are changed.
