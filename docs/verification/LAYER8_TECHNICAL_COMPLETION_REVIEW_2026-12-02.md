# Layer 8 technical completion review — 2 December 2026

## Decision

**P7 — Player availability (Layer 8): TECHNICAL CONTROLS COMPLETE for the retained evidence scope.**

The data coverage and player-impact feature remain **PARTIAL / NOT READY**. This review does not approve a player-impact score, activate the 5% model component or authorize prediction/training use.

## Existing implementation checked before changes

The following components already existed on main and were retained rather than duplicated:

- `src/openfooty/adapters/fpl_availability.py` — minimal-field FPL availability snapshot collection, source status/chance validation, timestamp validation, append-only archive and hashes.
- `src/openfooty/fpl_pre_match_availability.py` — integrity-verified snapshot selection strictly before kickoff, exact canonical-team-to-FPL mapping, caller-supplied freshness, EPL-only support and aggregate team observations.
- `src/openfooty/layer8_availability_timeline.py` — name-free adjacent-snapshot timelines, status/chance/timestamp change counts, missingness and future timestamp detection.
- `src/openfooty/layer8_prematch_availability.py` — aggregate DataSportsAPI team/fixture audits and separate official comparison categories.
- `src/openfooty/layer8_role_importance_contract.py` — provider-scoped identity, role evidence, expected minutes, approved performance metrics, replacement context and prospective multi-round validation gates.
- `src/openfooty/layer8_player_impact_readiness.py` — aggregate readiness decision that keeps scoring/training/prediction disabled.
- Existing reports: `data/verification/layer8_availability_timeline_2026-11-30.json`, `data/verification/layer8_player_impact_readiness_2026-11-30.json`, `data/verification/layer8_prematch_availability_aggregate_2026-11-29.json` and `data/verification/layer8_role_importance_contract_2026-12-01.json`.

## Technical corrections merged

### PR #1098 — source vocabulary consistency

The FPL collector accepts raw status codes `a,d,i,s,u,n`, but the Layer 8 timeline had a duplicate list omitting `n`. The timeline now reuses the adapter's status and chance vocabularies. Raw codes remain unchanged; no new normalized availability interpretation is introduced.

### PR #1099 — missing counts remain unknown

The aggregate audit previously defaulted missing squad, injury, suspension and official-comparison counts to zero. It now:
- preserves missing counts as null;
- preserves explicit zero values;
- emits aggregate totals only when all fixture values are valid non-negative integers;
- reports expected, observed, missing and invalid fixture counts per field;
- preserves explicit zero snapshot lead time instead of replacing it through a truthiness fallback.

### PR #1100 — exact numeric identity validation

Python booleans compare as integers. The collector and archive consumer now reject boolean team/player IDs, boolean player team IDs and boolean chance values (including `false`, which otherwise compares equal to integer zero). Regression tests cover each case.

## Retained evidence totals

| Evidence | Retained result |
|---|---:|
| FPL snapshots | 5 |
| Unique FPL players | 675 |
| FPL player records | 3,371 |
| Latest FPL teams | 20 |
| Latest missing news timestamps | 275 |
| Latest future news timestamps | 0 |
| Latest missing minutes / starts | 0 / 0 |
| DataSportsAPI team/fixture audits | 4 / 4 |
| Competitions in those audits | 4 |
| Squad player records | 118 |
| Records with injury object | 17 |
| Records without injury object | 101 |
| Suspension entries observed | 0 |

The four selected team audits are not a representative competition-wide sample. The absence of suspension entries does not prove suspension completeness.

## Semantic and chronology controls

- FPL snapshots are hash-verified and selected strictly before target kickoff.
- Canonical-team-to-FPL mappings must be exact and one-to-one.
- Unsupported competitions are not silently covered by the EPL-only FPL source.
- Freshness thresholds are caller-supplied; no arbitrary age limit is invented.
- Raw provider status codes and chance values are retained. Unknown codes and missing values are not coerced.
- Missing or stale news remains unknown. A null injury object does not mean fit.
- Matchday call-up, predicted lineup, confirmed starting XI, roster position and match tactical role are distinct evidence types.
- Player names and free-text injury descriptions are excluded from aggregate reports.
- Minutes and starts are participation context, not player quality or impact.
- The role/importance gate requires pre-kickoff evidence, approved identity and role mappings, validated metric semantics, same-team/season/role replacement context and prospective multi-round validation.
- No impact score is produced by the role/importance contract.

## Remaining evidence and readiness blockers

- FPL coverage is Premier League only. The four DataSportsAPI audits cover four selected teams/fixtures across four competitions, not the full supported competition catalogue.
- 275 latest FPL player records have no news timestamp, preventing complete pre-kickoff freshness assessment.
- The retained readiness report does not provide a missing-chance count; this remains unreported, not zero.
- Approved player-to-canonical-team/season identity mappings are not available across the retained Layer 8 evidence.
- Official starting-XI and fixture-specific tactical-role evidence is not joined to the retained timeline.
- Expected minutes, player importance, replacement-adjusted impact and prospective player-to-team outcome impact remain unvalidated.
- Suspension completeness and DataSportsAPI upstream publisher independence remain unresolved.

These are retained-evidence and model-readiness limitations. The technical pipeline preserves and blocks them rather than fabricating a value.

## Validation

OpenFooty main commit `29a7483a2bec7fce8c1f03a5e660f2b8dbc46cb8` passed:
- 1,655 pytest tests;
- 87 subtests;
- Ruff.

## Model and collection guardrails

- The player-availability weight remains 5%.
- No player-impact score, feature activation, training or prediction was performed.
- No model weights or the ten-match 60/40 history contract changed.
- No new player-availability natural collection or source snapshot write was initiated by these corrections.
- No canonical data was modified.

## Next priority

P8 — App feature adapter and standard readiness: connect only validated, versioned engine contracts to the existing app feature schema, preserving provenance, freshness, exclusions and strict fail-closed readiness. No partial standard prediction.
