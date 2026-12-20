# ANDE CSV Exchange — Operator Usage

**Status:** Implemented (Phase 2).
**Date:** 2026-12-19
**Commands:** `openfooty csv-export`, `openfooty csv-import`

This is the manual AI workflow: export empty templates, let an AI research and fill them, import the result as completion candidates, then use the existing promotion commands.

---

## 1. Build the queue and evidence

The exchange consumes the existing queue. No new sourcing path is introduced.

```bash
openfooty completion-queue --output data/processed
openfooty discover-evidence --queue data/processed/completion_queue_<hash>.json \
  --output data/processed
```

Use the enriched queue that contains `evidence[]` per item. Supported datasets:
`fixtures`, `results` and `team_home_venues`. Fixture venue fields
(`venue_id`, `venue_name`, `venue_classification`, `venue_owner_team_id`,
`is_neutral_venue`) and `team_home_venues` rows follow the classification
contract in `ANDE_BATCH_CONTRACT.md`; a venue classification never fills
`kickoff_timezone`.

## 2. Export a batch

```bash
openfooty csv-export \
  --queue data/processed/completion_queue_<hash>.json \
  --output data/processed \
  --competition eng-premier-league \
  --season 2026-27
```

Output:

```json
{
  "status": "EXPORTED",
  "batch_id": "ANDE-eng-premier-league-2026-27-<digest>",
  "package": "data/processed/ANDE-eng-premier-league-2026-27-<digest>.zip",
  "rows": 42,
  "evidence_rows": 87
}
```

Upload the ZIP to the AI provider.

## 3. What the AI does

- Opens `README.txt` and `manifest.json`.
- Fills `proposed_value` and chooses one `evidence_id` from `evidence_bundle.csv` for each row.
- Leaves unsupported values blank and records `abstain_reason`.
- Does not add or change columns, IDs or batch identity.
- Returns the ZIP.

## 4. Import the submission

```bash
openfooty csv-import data/processed/ANDE-...-<digest>.zip --output data/processed
```

Output:

```json
{
  "status": "IMPORTED",
  "batch_id": "ANDE-...",
  "outcomes": {"ACCEPT": 30, "REJECT": 4, "ABSTAIN": 3},
  "unresolved": 5,
  "candidate_rows": 37,
  "canonical_touched": false
}
```

Re-importing the same package returns `ALREADY_IMPORTED` and writes nothing new.

## 5. Promote through the existing gates

```bash
openfooty promotion-decide --candidate <candidate_id> --cutoff <iso8601>
openfooty promotion-apply --decision <decision.json> --data-dir data/processed
```

Only `PROMOTABLE` candidates that pass independent evidence verification and the expected-previous-value check are written to canonical CSV.

---

## Guarantees

| Guarantee | How |
| --- | --- |
| No direct canonical write | Import writes only `completion_candidates` |
| No AI-authored evidence | `evidence_id` resolves to the engine bundle; URLs and quotes come from the engine |
| No self-certification | External submissions are re-validated at the promotion gate |
| Blank is unknown | Blank rows are `UNRESOLVED`, never zero |
| Duplicate-safe | Content-addressed candidates and a per-batch import ledger |
| Conflict-preserving | Conflicting queue items require adjudication; conflicts are not silently resolved |
| Safe input | ZIP caps, path-traversal rejection, forbidden-column rejection, formula-injection rejection |

## Scheduling

Scheduled execution remains **disabled**. These commands are operator-invoked only. Enabling a schedule requires the evidence-reliability, conflict-rate, latency, resource and multi-competition thresholds to be evaluated first.
