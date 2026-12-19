# G1 Pipeline Trace — How the CSV Exchange Connects to the Existing Pipeline

**Status:** Proposed (Phase 1 design). No G1 code exists yet; this trace defines the contract for Phase 2.
**Date:** 2026-12-19

G1 is an **adapter**. It does not replace the queue, evidence, validation or promotion. It projects the existing queue into CSV, accepts a completed CSV back, and injects candidates at the same point the scheduled Gemini worker does.

---

## 1. Sequence

```mermaid
sequenceDiagram
    participant Q as completion_queue.py
    participant TF as csv_exchange/template_factory
    participant AI as Manual AI provider
    participant SUB as csv_exchange/submission
    participant CE as completion_evidence.validate_candidate
    participant CC as completion_candidates (overlay)
    participant PC as completion_promotion / controller
    participant CAN as canonical CSV

    Q->>TF: queue items + evidence bundle (evidence_id, url, quote)
    TF->>AI: empty CSV templates + manifest + README + ZIP
    AI->>SUB: returned ZIP (proposed_value + evidence_id only)
    SUB->>SUB: verify ZIP, manifest, columns, hashes, evidence_id
    SUB->>CE: envelope built from engine evidence (submission_source=external_csv)
    CE->>CC: ACCEPT / REJECT / ABSTAIN appended
    CC->>PC: candidate + engine evidence_verification
    PC->>PC: re-validate external submission + require verified_by=engine
    PC->>CAN: apply only when PROMOTABLE and stage=PROMOTION_READY
```

---

## 2. Exact connection points

| Step | Existing code | New code | Contract |
| --- | --- | --- | --- |
| Build queue | `completion_queue.build_completion_queue` | — | Unchanged |
| Evidence bundle | `evidence_discovery.py` → queue `evidence[]` with `evidence_id`, `url`, `quote` | — | Unchanged |
| Export | — | `csv_exchange/template_factory.py`, `manifest.py`, `package.py` | `ANDE_BATCH_CONTRACT.md` |
| Import | — | `csv_exchange/submission.py` | `ANDE_BATCH_CONTRACT.md` |
| Validate | `completion_evidence.validate_candidate` | — | Unchanged |
| Store candidate | `completion_candidates.append_candidates` | — | Unchanged |
| Promotion gate | `completion_promotion.assess_completion_promotion` | external re-validation branch | `EXTERNAL_SUBMISSION_SOURCE` |
| Promotion apply | `completion_promotion_controller.apply_completion_promotion` | `verified_by=engine` guard | Unchanged otherwise |

---

## 3. What the importer must construct

For each returned row, the importer builds the envelope **from engine data**, not from the submission:

| Envelope field | Source |
| --- | --- |
| `dataset`, `entity_key`, `field_name` | Engine template (must be unchanged) |
| `proposed_value` | Submission |
| `source_url` | Resolved from `evidence_id` in the engine bundle |
| `quoted_evidence` | Resolved from `evidence_id` in the engine bundle |
| `retrieved_at_utc` | Engine bundle timestamp |
| `confidence` | Engine policy value, **not** submitted |
| `model_id` | `external_csv` |
| `prompt_sha256`, `response_sha256` | Computed by the importer over the exact bytes |
| `submission_source` | `external_csv` |
| `evidence_id` | Submission (must exist in bundle) |

A submission that includes `source_url`, `quoted_evidence`, `confidence`, `validator_outcome` or `evidence_verification` is **rejected at import**, before validation.

---

## 4. Why this cannot bypass the gates

1. The importer never writes `fixtures` or `results`; it writes `completion_candidates`.
2. `validate_candidate` runs on the reconstructed envelope, so the allowlist and quote-content rules apply.
3. `assess_completion_promotion` re-derives acceptance for `external_csv` submissions (see `ANDE_EVIDENCE_INTEGRITY_REVIEW.md`), so a declared `validator_outcome` is ignored.
4. `evaluate_completion_promotion` requires `evidence_verification.verified_by == "engine"` for external submissions.
5. `apply_completion_promotion` additionally requires `PROMOTABLE`, `PROMOTION_READY`, an independent `VERIFIED` status, an unchanged candidate hash and a matching expected previous value.

---

## 5. Idempotency and partial submissions

- `batch_id` + content SHA-256 identifies a batch. Re-import with identical content is a no-op.
- Candidate IDs are content-addressed; `append_candidates` refuses to rewrite a candidate with different content.
- A batch may be `PARTIALLY_ACCEPTED`. Unresolved rows stay in the queue; they are never converted to zero or treated as "does not exist".

---

## 6. Scheduling restriction

Per owner decision, G1 scheduled execution remains **disabled**. Operator-invoked runs and KPI measurement are allowed. Scheduling is enabled only after evidence reliability, conflict rate, latency, resource usage and representative multi-competition performance pass explicit thresholds. This trace does not change any schedule.
