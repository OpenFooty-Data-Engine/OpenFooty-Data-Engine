# Offline fixture human-review export

**Status:** export-only review aid. It does not resolve identities or approve schedules.

## Purpose

This export turns the retained 30-fixture candidate packet into a flat CSV for spreadsheet review without editing the original evidence packet.

## Contents

Each row preserves the exact OpenFootball source fixture ID and row hash, source team IDs and row hashes, competition/season/date, source kickoff clock and timezone, official cross-check references, football-data.org event ID, Football Charts clock comparison, current review states, blockers and evidence references.

The final columns are intentionally blank for a human reviewer: reviewer and timestamp; review decision; reviewed canonical fixture and team IDs; reviewed lifecycle and confirmation status; current schedule source reference; and review notes.

These fields are a worksheet only. Filling them in does not update the canonical registry, fixture catalogue, application, or production data. Any accepted decisions must go through the separately defined controlled identity and schedule approval process.

## Build

After obtaining fixture_candidate_review_packet.json from the Offline Fixture Candidate Review workflow artifact, run:

    python scripts/export_fixture_human_review_csv.py --packet fixture_candidate_review_packet.json --output fixture_human_review.csv

The export validates the packet contract and offline guardrails, then writes a CSV. It performs no network requests or source collection.

## Guardrails

- No provider calls or scraping.
- No fuzzy name matching or identity resolution.
- No canonical ID assignment or registry changes.
- No schedule lifecycle or kickoff approval.
- No prediction, ledger, model, or production writes.
- Reviewer decision columns remain blank.
