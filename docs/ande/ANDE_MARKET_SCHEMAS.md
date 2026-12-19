# ANDE Per-Market Schemas (Implemented)

**Status:** Implemented (Phases 1 and 3). Requirements marked PROPOSED must be confirmed against the prediction app's implemented feature contract before use.
**Date:** 2026-12-19
**Machine-readable:** `contracts/ande_market_requirements.v1.schema.json`, `contracts/ande_market_requirements.v1.example.json`

Readiness is currently evaluated per **capability tier** (`prediction_readiness.py`) and per **evidence block** (`prediction_contract_v3.py`: `recent_matches`, `venue_matches`, `rated_opponents`, `availability`, `tactics`, each `full` / `limited` / `insufficient`). This document adds a per-**market** declaration on top; it does not replace the tiers.

---

## 1. Grounded market inventory

Only markets that the prediction app actually computes are treated as implemented.

| Market | Status | Evidence in `football-prediction-app` |
| --- | --- | --- |
| `match_outcome` (home/draw/away) | IMPLEMENTED | `engine.py` computes `home_win`, `draw`, `away_win` |
| `over_1_5` | IMPLEMENTED | `engine.py` computes `over_1_5`; `prediction_evaluation.py` `BINARY_MARKET_FIELDS` |
| `over_2_5` | IMPLEMENTED | `engine.py` computes `over_2_5` |
| `btts_yes` | IMPLEMENTED | `engine.py` computes `btts_yes` |
| `corners` | NOT_IMPLEMENTED | no corners market found |
| `cards` | NOT_IMPLEMENTED | no cards market found |

The blueprint lists corners and cards as target markets. They are recorded here as `NOT_IMPLEMENTED` so that data collection is not justified by a market that does not exist yet.

---

## 2. Requirement levels

Each market declares:

- `mandatory_fields`: if any is missing, the market is not ready.
- `optional_fields`: improve coverage but never block.
- `min_history_matches`: minimum prior completed matches per team.
- `prediction_cutoff_hours`: the as-of cutoff for features.
- `evidence_requirement`: what evidence the field needs.

A market is **ready** only when every mandatory field is present, verified, and inside the cutoff. Missing optional data never blocks. Missing mandatory data is never substituted.

---

## 3. Proposed requirements (to confirm)

### match_outcome

Mandatory: fixture identity and schedule (`fixture_id`, `home_team_id`, `away_team_id`, `kickoff_date`, `status`), and `team_performance.matches_played`.
Minimum history: 10 completed matches per team (matches `DEFAULT_MIN_HISTORICAL_MATCHES`).
Cutoff: 168 hours (7 days), matching the T-7 backtest corpus.

### over_1_5, over_2_5, btts_yes

Mandatory: fixture identity plus the goal/clean-sheet aggregates in `team_performance`.
Minimum history: 10.
Cutoff: 168 hours.

These field sets are **proposed**. They must be reconciled with the app's feature adapter before they are enforced.

---

## 4. Readiness output

For each fixture and market, emit:

```json
{
  "fixture_id": "...",
  "market_id": "match_outcome",
  "status": "CORE_READY | ENHANCED_READY | FULL_READY | NOT_READY",
  "mandatory_present": ["fixture_id", "..."],
  "mandatory_missing": ["team_performance.matches_played"],
  "optional_present": [],
  "cutoff_utc": "...",
  "blockers": ["MANDATORY_FIELD_MISSING:team_performance.matches_played"]
}
```

`CORE_READY` never implies predictive skill. It only means the mandatory inputs exist and are eligible.

---

## 5. Non-goals

- Do not declare corners/cards requirements mandatory until a model exists.
- Do not lower `min_history_matches` to make a fixture pass.
- Do not treat optional tactical or availability data as a blocker for `match_outcome`.

---

## 6. Implementation

`src/openfooty/readiness/model_requirements.py` implements this contract.

- `load_market_requirements(path)` validates the contract against the v1 schema and rejects duplicate market IDs.
- `evaluate_market_readiness(fixture, market, tier_assessment=...)` returns the per-market row from section 4, plus `optional_missing`, `history_matches`, `tier_blockers` and `fixture_readiness_level`.
- `build_market_readiness_report(store, requirements, ...)` evaluates every current-season fixture against every market and returns per-market counts.

Status semantics:

| Status | Meaning |
| --- | --- |
| `CORE_READY` | Every mandatory field present, history at or above the market minimum, no optional fields configured |
| `ENHANCED_READY` | Core ready, some optional fields present |
| `FULL_READY` | Core ready, every configured optional field present |
| `NOT_READY` | At least one blocker: missing mandatory field, short history, unresolved cutoff, tier failure, or market not implemented |

A market whose `implementation_status` is not `IMPLEMENTED` is always `NOT_READY`, even when its optional data exists. History is counted only from completed matches whose kickoff is before the market's cutoff.

Tests: `tests/test_market_readiness.py`.
