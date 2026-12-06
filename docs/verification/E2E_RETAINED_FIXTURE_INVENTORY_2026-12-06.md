# E2E Retained Fixture Inventory — 2026-12-06

**Purpose:** Human-readable inventory of retained fixture evidence for End-to-End (E2E) verification. This document is a read-only audit artifact and does not imply production readiness or current schedule confirmation.

**Snapshot Staleness Notice:** The primary evidence snapshot referenced in this inventory is from 2026-11-17. This snapshot is **stale as of 2026-12-06**. Consequently, this inventory cannot establish current fixture freshness or readiness. All fixture lifecycle statuses, kickoff times, and result verifications are based on the stale snapshot and must be reconfirmed against current sources before use in production or prediction workflows.

## Inventory Summary

- **Total Retained Rows:** 2,916 (from expanded offline review packet)
- **Source Artifact:** OpenFootball retained artifact (run #46219666784, artifact #15293800014)
- **Snapshot Date:** 2026-11-17
- **Stale Since:** 2026-12-06
- **Status:** Audit only; no canonical approvals or current schedule confirmations.

## Detailed Row Corrections

### Arsenal vs Liverpool (source_record_id=86760)
- **Competition:** Premier League
- **Season:** 2026/27
- **Home Team:** Arsenal
- **Away Team:** Liverpool
- **source_record_id:** 86760
- **record_hash:** 0f3f4183a2fa7745beb23e257c79a413480cffaae93ecf9fbb9aed11901132a2
- **retrieved_at_utc:** 2026-11-17T10:00:51.713198Z
- **parser_version:** 1
- **last_update_utc:** 2026-08-23T05:22:58.433
- **result_verification_status:** unverified

### AZ Alkmaar vs FC Malaga (source_record_id=85341)
- **Competition:** La Liga
- **Season:** 2026/27
- **Home Team:** AZ Alkmaar
- **Away Team:** FC Malaga
- **source_record_id:** 85341
- **record_hash:** acd3d15b51470e45db96a61a6866452656448f442a44515b7b6d705b1a5fccf3
- **retrieved_at_utc:** 2026-11-17T10:00:55.555263Z

## Audit Context

- **Evidence Source:** Expanded offline fixture review packet (artifact #15572103647)
- **Review Status:** All 2,916 rows remain `selection_ready=false` and require current-schedule reconfirmation.
- **Source Timezone:** All 2,916 source timezone fields are blank; no independent timezone evidence is available in the retained snapshot.
- **Review Decisions:** No canonical fixture/team IDs, mappings, or schedule approvals have been created.

## Validation

- **Freshness Check:** FAILED — Snapshot is stale as of 2026-12-06.
- **Readiness Gate:** BLOCKED — Cannot establish current fixture readiness without a fresh source snapshot.
- **Data Integrity:** Retained hashes and timestamps are preserved as evidence; no corrections to raw values are made.

---
*Document generated from offline review packet artifact #15572103647. For current fixture data, a new natural collection run is required.*