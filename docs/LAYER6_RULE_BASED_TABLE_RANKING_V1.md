# Layer 6 — rule-based table ranking v1

The ranking evaluator is a separate, offline artifact. It does not rewrite the team-performance reconstruction or copy positions from an upstream provider.

## Supported, explicit rule scopes

- DFL 2026/27: Bundesliga and 2. Bundesliga. Two-club ties use the existing DFL evaluator: overall goal difference and goals scored, then (when both direct fixtures are complete) head-to-head goal difference, head-to-head away goals and total away goals. A live tie before both direct fixtures are complete can retain a shared position. Multi-club DFL ties remain unresolved.
- RFEF Primera División 2026/27: final-classification two-club criteria and multi-club mini-table points when the mini-table points are unique.
- RFEF Segunda División 2026/27: final-classification two-club criteria and multi-club mini-table points when unique.

Other competitions/seasons are blocked until their own official rule evidence is adjudicated. RFEF final-classification rules are not reused for a live table.

## Evidence gates

Ranking requires:
- A fully reconciled result and points artifact, with official points rules and complete official result/deduction registers.
- Match rows exactly matching the reconstruction fixture set, with final lifecycle, exact teams/scope, as-of timestamps, verified source provenance and scores.
- Primary-publisher rule evidence for the exact competition/season, with official publication/effective dates, retrieval/review timestamps, SHA-256, retained artifact and approved review.
- Complete direct fixtures where the selected tie-break rule requires them.

If the evidence does not decide an order, the output records a null position and a position range with a machine-readable tie status. No arbitrary fallback sort is applied.

## Contract and implementation

- Schema: `contracts/table-ranking.v1.schema.json`
- Evaluator: `src/openfooty/layer6_table_ranking.py`
- Tests: `tests/test_layer6_table_ranking.py`

Ranking artifacts remain non-canonical and ineligible as model features. This is not a change to prediction weights or prediction readiness.
