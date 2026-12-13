# ADP-04/05/06 implementation

This implementation adds offline, pure governance and diagnostic functions. It is
not a live registry writer and does not activate a source or promote a fixture.

## ADP-04: single authenticated project-owner identity decisions

`openfooty.adapter_governance` stores proposals and final review outcomes as
separate append-only events. Every proposal preserves the exact source namespace,
native ID, SHA-256 source-record hash, canonical target, exact competition/season
scope, evidence references and rationale. Fixture proposals additionally require
distinct home/away canonical team IDs, stable event evidence and prior independent approvals of both team identities. A final review
must come from a different reviewer; only one final review is permitted per
proposal. The functions return new snapshots and leave their inputs untouched.
No event is applied to the production identity registry.

## ADP-05: exact competition/season scope

The versioned crosswalk keys source namespace + source-native competition ID +
source-native season ID. It carries canonical competition/season IDs and
independently reviewed team links and season-membership records. Fixture scope
resolution requires one exact approved competition/season link, one exact
approved link for each source team, and an approved membership for both teams.
Missing, duplicate, ambiguous or unapproved evidence blocks the whole fixture.
Names, date proximity and inferred season labels are not used.

## ADP-06: unmatched-candidate sidecar

The builder consumes only the retained review packet and an explicit app request.
It echoes the request ID, date window and competition/season scope, records the
retained artifact/run/SHA-256 and hashes its canonical payload. Candidate rows
carry source-native IDs, source hashes, evidence references, blockers and
display-only labels; canonical UUID fields are deliberately absent. Counts are
computed over the full request-scoped result before pagination. A stable
`offset:N` cursor and completeness flag make partial pages explicit.

The app consumes this report only through a separate validator. It is not a v2
fixture catalogue and must never be copied into picker rows, prediction inputs,
ledger entries or training examples.

## Boundaries

- No provider/API calls, scraping, natural collection or fixture refresh.
- No database/production writes, registry activation, identity approval or
  schedule approval.
- No predictions, ledger changes, model training or weight changes.
- No data imputation or name-based identity inference.

## Offline command line

The installed `openfooty-governance` command exposes the same pure operations:

- `validate-ledger --ledger ledger.json`
- `append-proposal --ledger ledger.json --proposal proposal.json --output next.json ...`
- `append-review --ledger next.json --output reviewed.json ...`
- `validate-scope --crosswalk crosswalk.json`
- `assess-scope --crosswalk crosswalk.json --candidate candidate.json --output assessment.json`
- `build-unmatched-report --packet packet.json --request request.json --output report.json --generated-at-utc ... --engine-report-ref ...`

Writes are limited to the explicit output path supplied by the operator. The CLI never writes a production registry or database. The verified package-build workflow smoke-tests this entry point in a clean virtual environment.

## Request-correlated sidecar workflow

`.github/workflows/unmatched-candidate-report.yml` accepts the app's request
ID, a unique per-page dispatch ID, and the exact date-window/scope JSON. It
locates the latest successful retained offline review packet for the first
page, then pins later pages to the same retained artifact ID. It invokes the
installed governance CLI and publishes a separate seven-day
`openfooty-unmatched-candidates-<run-id>` artifact.

The workflow has read-only repository/action permissions. It does not call
football providers, run collectors, update canonical registries, or write
production data. Missing retained evidence fails the workflow; it is not
reported as an empty candidate set.
