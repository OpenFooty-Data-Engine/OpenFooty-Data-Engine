# ANDE Dependency Graph

**Status:** Derived from `ANDE_ARCHITECTURE_AUDIT.md` (2026-12-19). Read-only.

Two graphs are shown: the **as-built** system, and the **proposed additive layer**. The proposal adds nodes; it does not rewire or delete existing ones.

---

## 1. As-built data path

```mermaid
flowchart TD
    subgraph Sources
        AD[adapters/ and provider collectors]
        EV[evidence_sources.json<br/>28 registered sources]
    end

    subgraph Engine["OpenFooty-Data-Engine"]
        QZ[quarantine.py<br/>immutable staging]
        OC[observation_contract.py<br/>provider-observation-v1]
        OI[observation_ingestion.py]
        SO[(source_observations)]
        CQ[completion_queue.py<br/>field-level queue JSON]
        ED[evidence_discovery.py<br/>evidence_id bundle]
        CE[completion_evidence.py<br/>ACCEPT / REJECT / ABSTAIN]
        CC[(completion_candidates<br/>append-only overlay)]
        CP[completion_promotion.py<br/>fail-closed gate]
        PR[promotion.py]
        FP[field_provenance.py]
        SL[source_lineage.py]
        CV[(canonical CSV<br/>fixtures, results, teams, ...)]
        DV[derived.py]
        RD[prediction_readiness.py<br/>capability tiers]
        FC[forward_corpus.py]
        BT[backtest_corpus.py / backtest_universe.py]
        CS[csv_store.py + schemas.py]
    end

    subgraph Agents["OpenFooty-Autonomous-Agents"]
        GR[gemini_model_router.py<br/>quota + free-model fallback]
        EW[completion_worker.py]
        EX[evidence_extraction.py]
    end

    AD --> QZ --> OC --> OI --> SO
    SO --> CQ
    CV --> CQ
    EV --> ED --> CQ
    CQ --> EW --> GR
    ED --> EW
    GR --> EX --> CE
    CE --> CC
    CC --> CP --> PR --> CV
    PR --> FP
    SO --> SL
    CV --> DV
    CV --> RD
    CQ --> RD
    CV --> FC --> RD
    CV --> BT
    CS --- CV
    CS --- SO
    CS --- CC
```

Key invariants visible in the graph:

- `completion_candidates` is a **sink overlay**. It has no edge to canonical CSV except through `completion_promotion.py` + `promotion.py`.
- `gemini_model_router` never writes data; it returns candidate values tied to engine-supplied `evidence_id`s.
- `prediction_readiness` reads canonical CSV and the queue; it never fetches or promotes.

---

## 2. Proposed additive layer (gaps G1–G3)

```mermaid
flowchart LR
    CQ[completion_queue.py] --> TF[csv_exchange/template_factory.py]
    TF --> PK[csv_exchange/package.py<br/>manifest + README + ZIP]
    PK --> AI[Manual AI<br/>ChatGPT / other]
    AI --> SUB[csv_exchange/submission.py<br/>validate evidence_id + schema]
    SUB --> CE[completion_evidence.py<br/>UNCHANGED]
    CE --> CC[(completion_candidates)]
    CC --> CP[completion_promotion.py<br/>UNCHANGED]

    RD[prediction_readiness.py<br/>UNCHANGED tiers] --> MR[readiness/model_requirements.py<br/>G2 per-market registry]
    CV[(canonical CSV)] --> COV[coverage_report.py<br/>G3 raw/verified/fresh/model-eligible]

    style TF fill:#eef,stroke:#557
    style PK fill:#eef,stroke:#557
    style SUB fill:#eef,stroke:#557
    style MR fill:#eef,stroke:#557
    style COV fill:#eef,stroke:#557
```

Blue nodes are new. Every arrow out of a new node terminates in an **existing** validation or promotion gate. The new layer cannot bypass `completion_evidence.py` or `completion_promotion.py`.

---

## 3. Module dependency table

| Module | Depends on | Role |
| --- | --- | --- |
| `observation_contract.py` | stdlib only | Normalize provider payloads into one observation shape |
| `observation_ingestion.py` | `observation_contract`, `csv_store` | Write the shared observation ledger |
| `quarantine.py` | `source_control` | Immutable source-specific staging |
| `completion_queue.py` | `csv_store`, `observation_contract` | Build the field-level queue |
| `evidence_discovery.py` | `evidence_sources`, `csv_store` | Discover and bundle `evidence_id`s |
| `completion_evidence.py` | `completion_queue` | Deterministic ACCEPT/REJECT/ABSTAIN |
| `completion_candidates.py` | `completion_evidence`, `completion_queue`, `csv_store`, `schemas` | Append-only overlay |
| `completion_promotion.py` | stdlib only | Fail-closed promotion decision |
| `completion_promotion_controller.py` | `completion_promotion`, `csv_store` | Apply approved promotions |
| `promotion.py` | `quarantine`, `activity_gate` | Canonical promotion boundary |
| `field_provenance.py` | `csv_store`, `schemas` | Field-level provenance |
| `derived.py` | stdlib only | Standings + team performance |
| `prediction_readiness.py` | `csv_store`, `prediction_data_adapter` | Capability-tiered readiness |
| `forward_corpus.py` | canonical CSV, packages | Forward fixture readiness |
| `backtest_corpus.py` | canonical CSV, `availability_reconstruction` | T-7 corpus |
| `availability_reconstruction.py` | stdlib only | Time-aware availability |
| `gemini_model_router.py` (agents) | provider HTTP adapters | Free-model routing + quota |

---

## 4. Two-repository boundary

- `OpenFooty-Data-Engine` owns acquisition, evidence, canonical data and readiness.
- `OpenFooty-Autonomous-Agents` owns model routing, execution, quota and audit.
- `football-prediction-app` consumes versioned contracts (`prediction_contract_v2`/`v3`) read-only.

The proposed CSV exchange belongs in the **engine**, because it produces and validates canonical-adjacent data. It must not be placed in the agents repo, which has no canonical write authority.
