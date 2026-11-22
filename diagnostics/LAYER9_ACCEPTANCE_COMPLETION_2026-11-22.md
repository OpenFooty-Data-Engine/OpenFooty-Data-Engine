# Layer 9 — Identity and data verification: acceptance completion report

**Status: COMPLETE — Layer 9 acceptance criteria met and validator CI passed.**

Completion means the identity-verification mechanisms and their safe acceptance behavior have been demonstrated. It does not mean every football identity or fixture is resolved, and it does not authorize canonical ingestion, training or prediction.

## 1. Project specification

The uploaded *AI model for prediction app.pdf*, Layer 9 section, defines these objectives:

- Implement team identity matching.
- Implement fixture matching.
- Implement competition and season matching.
- Implement cross-source verification.
- Maintain an unresolved identity queue.

Its explicit acceptance criteria are:

- Ambiguous mappings are held.
- Verified mappings have supporting evidence.
- Original observations remain preserved.

The PDF also says to use independent confirmation where it is available. It does not say to clear the unresolved queue by guessing or to treat unknown source lineage as independent. Those records must remain held.

## 2. Acceptance evidence

| Requirement | Verified evidence | Result |
|---|---|---|
| Team identity matching | 72 team identity entries in the register; matching and alias-resolution tests | Met |
| Fixture matching | 23 fixture identity entries; fixture matching and event-context verification tests | Met |
| Competition matching | 50 competition identity entries; evidence-backed register and matching tests | Met |
| Season matching | 19 competition-season identity entries; 19/19 official season evidence records accepted in the latest audit | Met |
| Cross-source verification | Indexed evidence comparison over 92 eligible observations; 8 source-lineage pairs and 20 field comparisons | Met |
| Unresolved identity queue | 5,322 unresolved items retained; every item has no canonical link | Met |
| Ambiguous mappings held | 12 held conflicts and 45 held uncertain items; all 57 have evidence references, original hashes and no canonical link | Met |
| Verified mappings supported | 185 verified register entries: 82 alias-resolved and 103 evidence-supported; all 185 have evidence references and original-observation hashes | Met |
| Original observations preserved | All 185 register entries and all 5,322 queue entries retain original-observation hashes; raw source evidence remains in the retained audit artifacts | Met |

## 3. Cross-source verification results

The offline replay used the already-retained 1,001-event verification sample. It did not make provider requests or collect new football data.

| Measure | Result |
|---|---:|
| Eligible same-event / rescheduled-same-event observations | 92 |
| Ineligible or unassessed observations | 217 |
| Source-lineage pairs requiring review | 8 |
| Field comparisons across those pairs | 20 |
| Exact agreements | 10 |
| Name/country variants held for review | 10 |
| Confirmed hard conflicts in these candidate pairs | 0 |
| Verified independent source-family pairs | 0 |

The Nantes–Grenoble rescheduling observations are grouped under the documented shared LFP upstream for the affected kickoff/status fields. They are not double-counted as independent evidence. The eight remaining pairs have unknown lineage and remain held; none is promoted.

## 4. Why the unresolved queue does not prevent Layer 9 completion

The unresolved queue is a required Layer 9 objective. Its purpose is to retain records that do not yet have enough evidence for a safe identity decision. The acceptance criteria require ambiguous mappings to be held, not that every row be forced into a canonical identity.

Likewise, the project PDF says independent confirmation should be used where available. The system does not claim that the eight unknown pairs are independent. It preserves the uncertainty, records the source evidence and blocks promotion. This is the required safe behavior.

## 5. Work that remains open after Layer 9

These are genuine data-quality and production-readiness tasks, but they are not failures of the Layer 9 acceptance criteria:

- Eight source-lineage pairs still need upstream review; verified independent pairs remain zero.
- 4,553 identity items remain unverified and 684 items lack season metadata.
- Only 42 of 1,001 fixtures have all six verification fields checked; 959 have none checked and 5,754 field-verification outcomes remain pending.
- The current-season target competition coverage gaps remain separate Layer 3 work.

All such records remain unverified or held. No missing values are invented, no conflicting observation is silently replaced, and no ambiguous identity is automatically linked.

## 6. Safety and downstream authorization

- SportsAPI Pro is OFF with no allowed operations; its scheduled workflows have been removed. No further contact is permitted without specific explicit user permission.
- The cross-check and acceptance tools operate offline on retained artifacts.
- Automatic identity promotions: 0.
- Canonical ingestion: false.
- Prediction readiness: false.
- Model use authorized: false.

**Layer 9 is complete as an identity and data-verification layer. Production data promotion and prediction remain blocked by separate source-lineage, coverage and field-verification gates.**

## 7. Reproducibility

- Cross-check implementation: `src/openfooty/identity_crosscheck.py`.
- Cross-check report command: `scripts/build_identity_crosscheck_report.py`.
- Acceptance validator: `scripts/validate_layer9_acceptance.py`.
- Acceptance tests: `tests/test_layer9_acceptance.py`.
- Private audit workflow: `.github/workflows/stratified-fixture-audit.yml`.
- Aggregate offline replay: [Layer 9 cross-check replay](LAYER9_INDEXED_CROSSCHECK_OFFLINE_REPLAY_2026-11-22.md).
- Field-level upstream attribution: [Nantes–Grenoble lineage note](../docs/LAYER9_FIELD_LEVEL_UPSTREAM_LINEAGE_2026-11-22.md).

PR #436 merged the acceptance validator and private workflow integration. Tests run #45049547535 passed, including formatting/lint. The post-merge private artifact rebuild is configured to run offline from the retained qualification artifact; its run result is not independently inspectable through the current GitHub connector. The same 10 acceptance checks were evaluated offline against the retained audit data and all passed.