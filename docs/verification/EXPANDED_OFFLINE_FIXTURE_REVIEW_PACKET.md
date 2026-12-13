# Expanded offline fixture review packet

**Status:** additive, offline-only expansion; no fixture approvals or selection readiness are created.

The existing official Layer 4 cross-check remains a 30-fixture sample. This workflow now preserves those 30 audited records unchanged and appends every other fixture row in the exact retained OpenFootball CSV snapshot as an explicitly unaudited review candidate.

## Evidence boundary

- Audited rows retain the existing exact-ID official cross-check and its evidence references.
- Additional rows are joined only to exact source team IDs in the same retained CSV snapshot.
- Additional rows carry `official_crosscheck.audit_status=not_audited`, no official event/source/time fields, and the blocker `official_schedule_crosscheck_not_available`.
- Missing team references, hashes, or timezone values are surfaced as blockers rather than inferred.
- All added rows keep canonical fixture/team IDs null, lifecycle unknown, confirmation unconfirmed, and `selection_ready=false`.

The expanded packet is a review queue, not a verified fixture schedule and not an app picker catalogue. It does not establish current schedule freshness, and no source row becomes prediction-ready merely by appearing in the worksheet.

## Workflow outputs

- `fixture_candidate_review_packet.json`: original 30-row audited packet, retained for backwards auditability.
- `fixture_candidate_review_packet_expanded.json`: original audited items plus every additional retained source fixture row.
- `fixture_human_review.csv`: worksheet exported from the expanded packet; reviewer decisions remain blank.

The workflow verifies and downloads only the already-retained source artifact. It makes no provider calls or scraping requests.

## Guardrails

No canonical IDs, identity links, aliases, memberships, lifecycle approvals, fixture approvals, predictions, ledger records, model settings, provider requests, or production writes are created or changed.
