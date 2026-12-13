# Layer 6 bounded LALIGA Hypermotion as-of reconstruction validation — 1 December 2026

## Scope

A new offline validator checks the retained 28 November 2026 reconstruction for two Segunda División teams (Albacete BP and AD Ceuta FC) and one Real Sociedad B–Albacete head-to-head ordering observation.

It recomputes each team's wins, draws, losses, played matches and points from the retained dated league-result rows. It checks the strict pre-cutoff boundary, competition classification, score/result orientation, duplicate fixture rows, explicit cup exclusions, after-cutoff exclusions and exact agreement with the retained DataSportsAPI row.

It also checks the recorded RFEF Circular 84 Article 17 head-to-head observation and verifies that the report continues to state that a full table position was not independently reconstructed.

## Result

- The two team totals reconcile to 15 matches / 13 points for Albacete BP and 15 matches / 5 points for AD Ceuta FC.
- The head-to-head result remains scoped to the one recorded 22 August fixture.
- The official club-results pages do not expose an exact table capture timestamp; this is not re-labelled as an official table snapshot at the provider retrieval instant.
- DataSportsAPI upstream per-record lineage remains unknown.
- Canonical standings and model feature eligibility remain false.

## Boundaries

This validation does not reconstruct the full 22-team table, infer an unobserved timestamp, approve DataSportsAPI as an independent source, create correction overlays, promote canonical standings, activate features, train, predict, write to a database or change model weights. Layer 6 remains PARTIAL.
