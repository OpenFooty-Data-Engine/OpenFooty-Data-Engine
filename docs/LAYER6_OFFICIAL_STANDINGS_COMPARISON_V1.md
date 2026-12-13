# Layer 6 — official standings comparison v1

The offline comparator evaluates a reconstructed table against a retained official snapshot only when the official snapshot is explicitly complete, primary-publisher sourced, reviewed, and timestamped at the exact same competition, season and as-of instant as the reconstruction.

## Required official snapshot evidence

- Competition and season exactly match the reconstruction.
- Official as-of timestamp exactly matches the reconstruction cutoff.
- Coverage is explicitly `OFFICIAL_STANDINGS_REGISTER_COMPLETE`.
- Source authority is the competition organiser or governing body.
- Publisher, HTTPS URL, raw SHA-256, retrieval timestamp, retained artifact reference, evidence references, reviewer and approved review timestamp are present.
- Retrieval and review are known by the reconstruction's knowledge cutoff.
- Team row count matches the declared count; each row has a verified canonical team identity.

## Comparison

For every team, the comparator checks played, wins, draws, losses, goals for, goals against, goal difference and points. It reports exact values, mismatches, missing official fields, unavailable reconstructed values and missing team rows separately.

A missing or incomplete official snapshot blocks the comparison rather than being treated as an exact match. A mismatch remains machine-readable in `unresolved_conflicts`.

Official positions are preserved separately but never compared or used as sporting ranks until competition/season tie-break rules are adjudicated. The comparator never writes canonical standings or enables model features.

## Contract and implementation

- Schema: `contracts/official-standings-comparison.v1.schema.json`
- Comparator: `src/openfooty/layer6_standings_comparison.py`
- Tests: `tests/test_layer6_standings_comparison.py`

Offline only; no provider requests or natural collection.
