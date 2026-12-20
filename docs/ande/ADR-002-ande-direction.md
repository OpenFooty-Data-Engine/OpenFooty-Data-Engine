# ADR-002: Adopt the ANDE direction as an additive extension, not a rewrite

- **Status:** Approved by project owner (2026-12-19)
- **Date:** 2026-12-19
- **Scope:** `OpenFooty-Data-Engine`, `OpenFooty-Autonomous-Agents`, `football-prediction-app`
- **Supersedes:** none
- **Related:** ADR-001 (PostgreSQL operational store)

## Context

A proposal ("OpenFooty AI-Native Data Engine", ANDE) recommended a complete overhaul of data acquisition, completion, evidence and prediction-readiness, with AI as the primary provider and CSV as the exchange interface.

A repository-grounded audit (`ANDE_ARCHITECTURE_AUDIT.md`) found that the core of ANDE already exists and, in the evidence dimension, is stricter than the proposal:

- a provider-neutral observation contract (`observation_contract.py`);
- immutable quarantine and fail-closed promotion (`quarantine.py`, `promotion.py`);
- a field-level completion queue (`completion_queue.py`);
- evidence discovery that constrains the model to engine-supplied `evidence_id`s (`docs/EVIDENCE_FIRST_COMPLETION.md`);
- deterministic ACCEPT/REJECT/ABSTAIN validation (`completion_evidence.py`);
- an append-only candidate overlay and promotion gate (`completion_candidates.py`, `completion_promotion.py`);
- capability-tiered readiness (`prediction_readiness.py`);
- a free-model router with quota control (`gemini_model_router.py`);
- canonical data in versioned CSV (ADR-001).

The genuine gaps are: a manual CSV batch exchange (G1), a per-market readiness registry (G2), a field-level coverage split (G3), and missing player/lineup/injury canonical datasets (G4).

## Decision

1. **Adopt option C (hybrid AI provider).** Autonomous and manual AI both operate, but every factual value must trace to engine-supplied evidence.
2. **Do not perform a complete overhaul.** Implement ANDE as an additive layer over the existing evidence pipeline.
3. **Keep canonical data in CSV** (ADR-001). Do not create `ande_*` canonical tables.
4. **Keep existing providers** as optional, gated sources.
5. **Preserve the evidence rule:** AI may select an `evidence_id`; it may not author its own URL or quote.
6. **Build only G1–G4**, in that order, behind acceptance tests.

## Phase 1 amendment: venue classification (2026-12-20)

A fixture's venue is not the home team's ground by default. The contract now
requires an explicit classification:

| Classification | Meaning |
| --- | --- |
| HOME | The match is at the home team's registered home ground. |
| AWAY | The match is at the away team's registered home ground. |
| SECONDARY | Neither team's registered home ground: neutral, alternative or relocated. |

`fixtures` gains `venue_id`, `venue_name`, `venue_classification`,
`venue_owner_team_id`, `is_neutral_venue`, `venue_source_id` and
`venue_verification_status`. A new `team_home_venues` dataset records each
team's PRIMARY and SECONDARY grounds per season, with validity dates.

Rules:

- `HOME` requires `venue_owner_team_id == home_team_id`.
- `AWAY` requires `venue_owner_team_id == away_team_id`.
- `SECONDARY` requires an owner or `is_neutral_venue = true`; it is never the
  default for an unknown venue.
- `is_neutral_venue = true` requires `SECONDARY`; `SECONDARY` does not imply
  neutral.
- Unknown venue, unknown owner or an ambiguous shared ground stays unresolved.
- Two teams claiming the same PRIMARY ground in one season is flagged as
  `SHARED_PRIMARY_GROUND_REQUIRES_VERIFICATION`; it is not rejected automatically.
- Venue classification and kickoff timezone are independent. A classified venue
  does not establish the venue's timezone.

Schema version is 9. The importer flags owner/classification contradictions in
`venue_conflicts` and shared primary grounds in `team_home_venue_conflicts`; it
does not silently overwrite them.

## Phase 1 amendment: research source registry (2026-12-20)

ANDE now has a versioned research source catalogue. It is a superset of
`config/evidence_sources.json`, not a replacement for the evidence allowlist.

| Deliverable | Purpose |
| --- | --- |
| `ANDE_SOURCE_REGISTRY.csv` | Master source directory. |
| `ANDE_SOURCE_COVERAGE.csv` | Competition × season × perimeter × metric coverage. |
| `ANDE_SOURCE_QUALIFICATION.csv` | Qualification decisions, reviewers and limitations. |
| `ANDE_SOURCE_INDEPENDENCE.csv` | Independence groups and known shared lineage. |
| `ANDE_RESEARCH_POLICIES.md` | Research, evidence, independence and cutoff rules. |
| `ANDE_SOURCE_GAPS.csv` | Fields with insufficient source coverage. |

`src/openfooty/research_source_registry.py` provides the loader, validator and
multi-source planner. `plan_research` selects sources by field, competition,
season and evidence standard, and reports `READY`,
`NEEDS_INDEPENDENT_SOURCE`, `NO_EVIDENCE_ELIGIBLE_SOURCE`,
`COVERAGE_NOT_VERIFIED`, `KNOWN_GAP_UNRESOLVED` or `NO_SOURCE_REGISTERED`.
`discover_candidate_source` can propose a new source only as `CANDIDATE`; it
cannot qualify or promote it.

Rules:

- Existing evidence and approved provider sources are registered first.
- A source is evidence-eligible only when it is `QUALIFIED`, allowlisted,
  non-aggregator and has a `PRIMARY` or `CORROBORATING` evidence role.
- New sources enter as `CANDIDATE`; no candidate is evidence-eligible, whatever its intended role.
- Two sources in one independence group count as one lineage.
- Missing coverage is `NOT_ASSESSED`, never "covered".
- The simulated 2026/27 LaLiga venue and kickoff-timezone gaps remain
  unresolved; the planner reports `KNOWN_GAP_UNRESOLVED` instead of inventing
  a value.

## Consequences

Positive:

- Keeps 2,189 passing tests and the existing evidence guarantees.
- Adds the manual ChatGPT workflow the owner wants without weakening integrity.
- Avoids a data migration and a new canonical store.

Negative / costs:

- The engine keeps more than one exchange format (JSON queue + new CSV package) until the CSV path is proven.
- Per-market readiness requires the prediction app to declare its actual feature requirements.
- Player/lineup/injury datasets are deferred until a market requires them.

## Alternatives considered

- **Full rewrite (blueprint as written).** Rejected: deletes tested safeguards, conflicts with ADR-001, and lets AI author URLs/quotes.
- **Status quo (no change).** Rejected: leaves the manual ChatGPT workflow and per-market readiness unaddressed.

## Approval scope (project owner, 2026-12-19)

This approval authorizes the **audit PR and the incremental direction**. It does **not** authorize bypassing evidence gates, enabling scheduled G1 execution, or merging unreviewed changes.

Approved conditions:

1. Phase 1 batch contract and per-market schema, preserving IDs, provenance, timestamps and source references; supporting partial submissions, duplicate detection and idempotent imports; blanks never treated as zero or as permission to overwrite.
2. G1 is an adapter over the existing queue → evidence → verification → promotion pipeline; AI submissions pass the same gates; AI cannot approve its own claims; conflicts are preserved.
3. The evidence-integrity regression is a blocking issue: identify, reproduce, fix, regression-test, and demonstrate unsupported claims cannot reach canonical promotion.
4. The ADR-001 conflict is documented and ADR-001 is not silently overridden.
5. No deletion of collectors, tables, queue infrastructure or evidence records; no destructive migrations; no prediction-app changes until replacement interfaces are demonstrated.

## Relationship to ADR-001

ADR-001 remains **authoritative for storage**: canonical data stays in versioned CSV and PostgreSQL is an operational store only. ADR-002 does not supersede ADR-001. No `ande_*` canonical tables are built. See `ANDE_ADR001_RELATIONSHIP.md`.

## Implementation status (this PR)

- Phase 0 audit: complete (`ANDE_ARCHITECTURE_AUDIT.md` and supporting deliverables).
- Phase 1 contracts: delivered (`ANDE_BATCH_CONTRACT.md`, `ANDE_MARKET_SCHEMAS.md`, `contracts/`).
- Phase 1 research source registry: delivered (`ANDE_SOURCE_*.csv`, `ANDE_RESEARCH_POLICIES.md`, `research_source_registry.py`).
- Evidence-integrity regression: reproduced, fixed, regression-tested (`ANDE_EVIDENCE_INTEGRITY_REVIEW.md`).
- G1 adapter: implemented (`src/openfooty/csv_exchange/`, `openfooty csv-export` / `csv-import`; see `ANDE_CSV_EXCHANGE_USAGE.md`).
- G1 scheduling: remains **disabled** pending explicit threshold evaluation.
- Full suite: `2287 passed, 2 skipped, 93 subtests passed`.

## Follow-up

Phase 3 (per-market readiness) and any migration work start only after this PR is reviewed and merged. No scheduled execution is enabled by this ADR.
