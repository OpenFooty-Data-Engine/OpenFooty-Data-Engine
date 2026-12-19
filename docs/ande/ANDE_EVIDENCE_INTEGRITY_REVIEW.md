# Evidence-Integrity Review — Findings, Reproduction, Fix

**Status:** Fix implemented; regression tests added; full suite green.
**Date:** 2026-12-19
**Scope:** `src/openfooty/completion_promotion.py`, `src/openfooty/completion_promotion_controller.py`

This addresses approval condition 3: identify the exact regression, reproduce it, fix it, and prove unsupported claims cannot reach canonical promotion.

---

## 1. Finding

The D16 promotion gate (`assess_completion_promotion`) decided `validator_accepted` from a **candidate-supplied field**:

```python
"validator_accepted": candidate.get("validator_outcome") == "ACCEPT",
```

The apply path (`apply_completion_promotion`) also trusts a caller-supplied `evidence_verification` object.

For the current internal pipeline this is acceptable, because the only producers are the engine validator and the engine verifier. It becomes a **latent evidence-integrity regression** the moment an untrusted source can populate candidate fields — which is exactly what a manual CSV submission (G1) would do. A submission could set `validator_outcome=ACCEPT` and a `VERIFIED` verification object and bypass re-validation.

This is the "exact regression": the gate trusts an attestation instead of re-deriving it.

---

## 2. Reproduction

A candidate was constructed with a non-allowlisted host and a quote that does not contain the proposed value, but with `validator_outcome="ACCEPT"`.

```
re-validation verdict: REJECT ('evidence host is not allowlisted',)
promotion status: PROMOTABLE | promotable: True | blockers: []
```

The strict validator rejects the claim; the promotion gate accepts it. This was reproduced locally before any change.

---

## 3. Fix (additive, backward compatible)

### 3.1 Re-derive acceptance for external submissions

`completion_promotion.py` now defines `EXTERNAL_SUBMISSION_SOURCE = "external_csv"`. When a candidate declares that source:

- `validate_candidate(candidate)` is re-run, and `validator_accepted` is taken from its outcome, **not** from the declared field.
- A non-empty engine-supplied `evidence_id` is required (`external_evidence_id`).

Internal candidates (no `submission_source`) keep the existing behaviour unchanged.

### 3.2 Require engine-issued verification

`completion_promotion_controller.evaluate_completion_promotion` now adds `EXTERNAL_VERIFICATION_NOT_ENGINE_ISSUED` for external submissions unless `evidence_verification.verified_by == "engine"`. An external submission cannot attest its own verification.

### 3.3 Why this is safe

- The new branch triggers only on `submission_source == "external_csv"`, a field the existing pipeline does not set.
- No existing candidate, test or canonical row changes behaviour.
- The apply path's existing guards (PROMOTABLE, PROMOTION_READY, VERIFIED, candidate hash, expected previous value) are untouched.

---

## 4. Regression tests

New file `tests/test_completion_external_submission_guard.py` (7 tests):

| Test | Proves |
| --- | --- |
| `test_external_self_certified_accept_is_blocked` | Declared ACCEPT is overridden by re-validation |
| `test_external_submission_requires_engine_evidence_id` | No engine evidence id means blocked |
| `test_external_submission_with_supported_evidence_is_promotable` | Supported evidence still promotes |
| `test_internal_candidate_path_is_unchanged` | Internal behaviour preserved |
| `test_external_self_attested_verification_is_blocked_by_controller` | Self-attested verification blocked |
| `test_external_engine_verified_candidate_is_promotable` | Engine-verified external candidate promotes |
| `test_unsupported_external_claim_cannot_reach_canonical` | Unsupported claim never reaches canonical; row stays empty |

---

## 5. Verification

- Targeted: `70 passed` (new guard + existing promotion/controller/evidence tests).
- Full suite: `2196 passed, 2 skipped, 93 subtests passed` at the time of this fix (baseline was 2189 passed; +7 new tests, no failures). The suite is now `2208 passed` after the Phase 2 exchange tests.

This demonstrates the existing evidence and promotion safeguards remain intact.

---

## 6. Residual risks and remediation

| Risk | Remediation |
| --- | --- |
| An importer could forget to set `submission_source` | The G1 importer is required by contract to set it; add an integration test in Phase 2. |
| An importer could pass a forged `evidence_verification` | Controller now requires `verified_by == "engine"` for external submissions; Phase 2 must construct it engine-side only. |
| Evidence bundle could be tampered with | Batch manifest carries `evidence_bundle_sha256`; importer must verify it. |
| External re-validation only supports `fixtures`/`results` completion fields | Intentional: G1 Phase 1 is limited to the completion allowlist. Identity/statistics/availability/tactical need separate evidence contracts. |
| Trusted internal producer could still be wrong | Out of scope for this regression; the existing validator and independent verification remain the controls. |

---

## 7. What this does not fix

This change does not make the AI trustworthy in general. It ensures that an **untrusted external submission cannot certify itself**. Correctness still depends on the evidence bundle, the allowlist, and independent verification.
