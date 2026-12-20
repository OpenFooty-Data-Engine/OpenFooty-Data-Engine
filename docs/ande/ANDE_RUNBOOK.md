# ANDE operator runbook

The AI-Native Data Engine exchanges data with an AI provider through versioned CSV
packages. The engine decides what is missing, exports empty templates, validates
what comes back, and stages accepted values as completion candidates. It never
writes canonical data from a submission.

This runbook is the zero-cost, manual-provider path. It needs no paid API and no
network access from the engine.

## Prerequisites

```bash
python3 -m pip install -e ".[dev]"
export PYTHONPATH=src:.
```

Canonical CSVs live in `data/processed`. The queue, reports and import ledgers are
written there too.

## The cycle

### 1. Build the completion queue

```bash
openfooty completion-queue \
  --data-dir data/processed \
  --season 2026-27 \
  --output data/processed
```

The queue lists every missing or conflicting field the engine knows about. It does
not call a provider. It is written as `data/processed/completion_queue_<digest>.json`.

### 2. Export an empty research batch

```bash
QUEUE=$(ls -t data/processed/completion_queue_*.json | head -1)
openfooty csv-export \
  --queue "$QUEUE" \
  --output data/processed \
  --competition eng-premier-league \
  --season 2026-27
```

This writes `data/processed/<batch_id>.zip` containing `manifest.json`,
`README.txt`, `submission_manifest.csv`, `evidence_bundle.csv` and one empty CSV
per requested dataset. Keep the batch ID; the AI must not change it.

### 3. Research and fill the package

Upload the ZIP to the AI provider. The README restates the protocol:

- fill only the requested rows; keep every supplied ID and column;
- attach one `evidence_id` per factual value from `evidence_bundle.csv`;
- never invent a value; leave unsupported values blank;
- flag contradictions instead of choosing a winner;
- return every original file, including empty ones.

Small batches are easier to verify. Start with 50-100 fixtures or 20-50 matches.

### 4. Import the returned package

```bash
openfooty csv-import data/processed/<batch_id>.zip --output data/processed
```

The report shows `outcomes` (`ACCEPT`, `REJECT`, `ABSTAIN`), `unresolved`, and
`canonical_touched: false`. Re-importing the same package returns
`ALREADY_IMPORTED` and writes nothing new. Accepted rows land in
`completion_candidates.csv` with the engine-supplied `evidence_id`, source URL,
quoted evidence and SHA-256 digests.

### 5. Validate candidates

```bash
openfooty completion-validate \
  data/processed/completion_candidates.csv \
  --queue "$QUEUE" \
  --output data/processed
```

### 6. Write readiness and coverage reports

```bash
openfooty ande-market-readiness \
  --data-dir data/processed \
  --season 2026-27 \
  --freshness-hours 168 \
  --output data/processed/ande_market_readiness.json

openfooty ande-field-coverage \
  --data-dir data/processed \
  --season 2026-27 \
  --cutoff-hours 168 \
  --output data/processed/ande_field_coverage.json
```

`ande-market-readiness` reports each configured market as `CORE_READY`,
`ENHANCED_READY`, `FULL_READY` or `NOT_READY`, with the missing inputs listed.
`ande-field-coverage` reports `raw`, `verified`, `fresh` and `model_eligible` per
field. `team_performance` and `standings` report
`verification_supported: false` because no verification path exists for them.

### 7. Promote through the controlled path

Candidates are not canonical data. Promotion stays a separate, reviewed step
(`promotion-*` commands). An AI submission never promotes itself.

## Submission records

Keep each completed exchange under `data/ande_submissions/<batch_id>/`:

- `queue.json` — the engine request;
- `export/<batch_id>.zip` — the empty template package;
- `returned/<batch_id>.zip` — the filled package;
- `package/` — extracted filled CSVs, manifest, README, evidence bundle and submission manifest;
- `completion_candidates.csv` — the staged candidates produced by this batch only;
- `identity_report.json` — the six-of-six MD1 gate and the per-batch identity checks;
- `import_report.json` — the import ledger entry;
- `reimport_report.json` — the idempotency check;
- `validation_report.json` — re-validation of the staged candidates;
- `promotion_decisions.json` — decision-only promotion gate results;
- `SUBMISSION.md` — source, exact quotes, filled values and explicit unknowns.

The first example is `data/ande_submissions/ANDE-ES-LALIGA-2026-27-MD1`.
The offline builder for the next batches is `scripts/build_ande_batch.py`; it
refuses to mint a fixture key unless the six known MD1 keys reproduce six-of-six.
MD1B and MD2 records are `ANDE-ES-LALIGA-2026-27-MD1B` and
`ANDE-ES-LALIGA-2026-27-MD2`. Matchdays 3-7 follow the same layout under
`ANDE-ES-LALIGA-2026-27-MD3` through `MD7`. No `promotion-apply` is run for
these records.

## Research source selection

Before assigning a missing field, call `research_source_registry.plan_research`
with the field, competition, season and evidence standard. Treat
`KNOWN_GAP_UNRESOLVED`, `NO_EVIDENCE_ELIGIBLE_SOURCE`,
`COVERAGE_NOT_VERIFIED` and `NEEDS_INDEPENDENT_SOURCE` as research warnings, not
permission to guess. New sources remain `CANDIDATE` until an operator qualifies
them and the host is allowlisted.

Two sources in the same `independence_group` count as one lineage. A
`RESEARCH_ONLY` source can inform a research note but cannot supply the evidence
row for a factual observation.

```bash
openfooty ande-source-plan --field venue_classification \
  --competition esp-laliga --season 2026-27
```

## Venue classification

A fixture venue is not assumed to be the home team's ground. The batch asks for
`venue_id`, `venue_name`, `venue_classification`, `venue_owner_team_id` and
`is_neutral_venue`; `team_home_venues` records each team's PRIMARY and SECONDARY
grounds per season.

- `HOME`: the owner equals the home team.
- `AWAY`: the owner equals the away team.
- `SECONDARY`: neither team's registered ground; requires an owner or `neutral=true`.
- An unknown venue stays blank. `SECONDARY` is never the default.
- `is_neutral_venue` is independent; `SECONDARY` does not imply neutral.
- A venue classification never sets `kickoff_timezone`.

Two teams claiming the same PRIMARY ground in one season are reported in
`team_home_venue_conflicts` for verification.

The importer reports contradictions in `venue_conflicts`; it does not rewrite them.

## What the engine will refuse

| Situation | Result |
| --- | --- |
| Value without `evidence_id` | `REJECT` |
| `evidence_id` not in the batch bundle | `REJECT` |
| Value starting with `=`, `+`, `-`, `@` | `REJECT` |
| Conflicting observation without adjudication | `REJECT` with `CONTRADICTION_REQUIRES_ADJUDICATION` |
| Blank value | left unresolved, never stored as zero |
| Tampered evidence bundle or submission manifest | package rejected before import |
| Same package imported twice | `ALREADY_IMPORTED`, no duplicate rows |
| `venue_classification` outside `HOME`/`AWAY`/`SECONDARY` | `REJECT` with `UNKNOWN_VENUE_CLASSIFICATION` |
| `HOME`/`AWAY` owner contradicts the home/away team | value accepted, entity listed in `venue_conflicts` |
| `SECONDARY` with no owner and no neutral flag | entity listed in `venue_conflicts` with `SECONDARY_REQUIRES_OWNER_OR_NEUTRAL` |
| `is_neutral_venue` not `true`/`false` | `REJECT` with `INVALID_NEUTRAL_VENUE_FLAG` |
| `ground_type` not `PRIMARY`/`SECONDARY` | `REJECT` with `UNKNOWN_GROUND_TYPE` |
| Two teams claim the same PRIMARY venue in one season | entities listed in `team_home_venue_conflicts` |

## Evidence rules

- The source URL must be HTTPS and on the allowlist in
  `completion_evidence.py` / `config/completion_evidence_hosts.json`.
- The quoted text must contain the proposed value.
- A conflict needs adjudication with at least two HTTPS sources, one of them
  official.
- A kickoff time without an explicit timezone is not treated as UTC.

## Offline guarantee

The whole cycle is local. `tests/test_ande_acceptance.py::test_at14...` blocks
`socket.connect` and `socket.create_connection` and still runs export, import,
coverage and readiness, so a hidden provider dependency fails CI.

## Limits

- The engine does not search the web for you; the AI provider does.
- A filled CSV is a submission, not a verified fact.
- Missing optional data does not block a prediction; missing mandatory model
  inputs do.
- Historical backtests must use only information available at the prediction
  cutoff.
