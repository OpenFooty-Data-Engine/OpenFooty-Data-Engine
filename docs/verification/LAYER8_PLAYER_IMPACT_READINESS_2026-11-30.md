# Layer 8 player-impact readiness contract — 30 November 2026

## Decision

**Layer 8 remains PARTIAL.** The retained evidence supports an availability-data audit, but does not validate a calibrated player-role importance or player-to-team impact score. The 5% player-availability model component remains inactive.

## Evidence available without new collection

- Five name-free timeline snapshots, 675 unique players and 3,371 player records.
- Latest snapshot: 675 players, 275 missing news timestamps, zero future news timestamps, zero missing minutes and starts.
- Four retained DataSportsAPI team/fixture audits: 118 squad records, 17 with injury objects, 101 without injury objects, and zero suspension entries.
- Official comparisons are partial and source-specific: Aberdeen, Liverpool, Napoli and Wolves each provide different forms of evidence, not a single interchangeable injury truth label.
- Across adjacent snapshots, raw status, chance, timestamp, minutes, starts, team-ID and position-code changes are counted without assigning medical truth or player quality.

## Required evidence contract

1. **Availability:** retain provider status as a raw code, source, retrieval timestamp and news timestamp. Require a pre-kickoff freshness check. Null injury objects remain unknown, not fit. A call-up is not a confirmed starting XI; absence from a call-up is not proof of injury.
2. **Role:** preserve the provider position code and exact team/player identity. An element-type code is not an independently validated tactical role. Role and tactical usage need source-backed evidence.
3. **Importance:** minutes and starts are historical participation context only. They do not by themselves measure player quality, role importance, replacement quality or team impact.
4. **Team impact:** require prospective player-available/player-unavailable outcome comparisons with team strength, opponent, venue, role, replacement and match context controlled. No impact score is produced until this is validated across multiple rounds.
5. **Leakage control:** every availability record must be available before the prediction cutoff. Post-kickoff lineups, outcomes and retrospective injury edits cannot be used as pre-match inputs.
6. **Evaluation:** use a prospective multi-round evaluation with explicit coverage, missingness, calibration and uncertainty reporting. Preserve the existing ten-match window and latest-five 60% / previous-five 40% history contract; do not add player-specific weights.

## Current blockers

- 275 latest player records have no news timestamp, so complete pre-kickoff freshness cannot be established.
- The retained timeline does not report a count of missing chance values; this remains unknown.
- No official starting-XI and tactical-role evidence is joined to the name-free timeline.
- Player importance and replacement-adjusted impact have not been validated against team outcomes.
- Suspension completeness and provider upstream independence are not established.
- The four injury audits are selected examples, not a representative league-wide sample.

## Safeguards

No player names or free-text injury descriptions are exported. No null injury object is marked fit, no absence is marked injured, no missing value is imputed, and no score, feature activation, training, prediction or model-weight change occurs. No network requests or natural collection were performed.

## Reproducibility

- Builder: `src/openfooty/layer8_player_impact_readiness.py`.
- Output: `data/verification/layer8_player_impact_readiness_2026-11-30.json`.
- Tests: `tests/test_layer8_player_impact_readiness.py`.
