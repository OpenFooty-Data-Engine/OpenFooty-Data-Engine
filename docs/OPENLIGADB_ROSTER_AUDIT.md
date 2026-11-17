# OpenLigaDB La Liga roster audit — 2026/27

## Finding

The OpenLigaDB `la1` 2026-season payload contained 380 match observations and 20 distinct team names. Comparison with the official LALIGA EA SPORTS 2026/27 club register found:

- 16 of the 20 observed club identities align after explicit alias normalization.
- Four out-of-competition clubs appear: AFC Ajax, AZ Alkmaar, Excelsior Rotterdam and SC Cambuur.
- Four official clubs are absent: Athletic Club, Atlético de Madrid, CA Osasuna and FC Barcelona.
- Each foreign club appears in 38 fixtures.
- 140 of the 380 fixtures contain at least one out-of-roster participant. The count is fixture-based, so a fixture with two foreign clubs is counted once.

The official reference is the LALIGA EA SPORTS 2026/27 club register:
https://www.laliga.com/en-US/laliga-easports/clubs

The Racing Santander / R. Racing Club naming difference is an alias, not contamination. The validator applies explicit aliases and does not use fuzzy matching.

## Implementation

The season-scoped reference and deterministic comparison live in `src/openfooty/roster_validation.py`.

Each collection run audits the complete persisted La Liga observation set, including when the provider change marker is unchanged. Results are written to the separate `provider_roster_audits.csv` dataset and `openligadb_roster_audit.json` report.

Fixture-level statuses:

- `HELD_OUT_OF_ROSTER_TEAM`: at least one participant is not in the official season roster.
- `HELD_COMPETITION_ROSTER_MISMATCH`: both participants are individually on the roster, but the competition's overall observed roster does not reconcile.
- `ROSTER_MATCH`: the observed competition roster reconciles with the reference.

When the competition roster fails, every fixture is held. This prevents apparently normal fixtures from the contaminated competition payload being treated as trusted simply because their two teams happen to be legitimate clubs.

## Preservation and limitations

- The original `provider_match_observations.csv` rows are not deleted, remapped, or silently corrected.
- The separate audit dataset retains provider-native match/team IDs and source provenance.
- All OpenLigaDB result observations remain `unverified`; this roster audit does not validate scores, kickoff instants, fixture pairings, or season completeness.
- No canonical fixture/team mapping, derived standings, model training, or prediction use is authorized.
- Premier League and Bundesliga roster comparisons remain roster-only evidence; this La Liga gate does not promote either competition or the provider.
- The reference is specific to 2026/27 and must be reviewed before use for another season.

## Regression evidence

The tests construct a 380-fixture scenario with four foreign clubs, four missing official clubs and the documented 140 affected fixtures. An adapter-level test verifies that all 380 provider observations remain stored while all 380 fixtures receive a held status in the separate audit dataset.


## Provider-name alias correction and fixture-structure recheck — 2026-11-17

A reinspection of the exact 380-row collection artifact found that the original season-scoped alias table did not include several spellings actually emitted by OpenLigaDB. The omitted variants included `FC Getafe`, `FC Sevilla`, `FC Malaga`, `FC Valencia`, `FC Villareal`, `Espanyol Barcelona`, `Deportivo Alaves`, and `Deportivo A Coruña`. In particular, `Deportivo A Coruña` is an alias of the official `RC Deportivo` identity. Without these exact aliases, the code-level roster result could disagree with the documented 16/20 alignment.

The alias table is being corrected using explicit, deterministic provider-name mappings only. This does not relax the roster gate or use fuzzy matching. A regression test uses the provider's observed club-name spellings and the observed 20-club double-round-robin structure.

### Full payload structure and cross-source discrepancy

The captured OpenLigaDB `la1` payload has:
- 380 distinct match IDs and 20 distinct club identities;
- 19 home and 19 away fixtures per observed club;
- 190 unordered club pairings, each appearing exactly twice (once in each home/away direction);
- four out-of-roster clubs (AFC Ajax, AZ Alkmaar, Excelsior Rotterdam, SC Cambuur) and four official clubs absent (Athletic Club, Atlético de Madrid, CA Osasuna, FC Barcelona);
- 140/380 fixtures involving at least one out-of-roster club.

A conservative ordered home/away pairing comparison against the same-season OpenFootball La Liga file found 110/380 pairings present in both datasets (101 with the same calendar date and 9 with a date difference). The other 270 do not have an ordered-pair match in that file: 140 contain an out-of-roster OpenLigaDB participant, and 130 contain only roster-listed participants but still disagree on the ordered pairing. OpenFootball is itself only `parser_tested` and is not ground truth; these are cross-source discrepancies, not proof that either provider is correct.

**Safety decision unchanged:** do not filter and promote the 240 fixtures that happen to contain only roster-listed clubs. The 130 additional ordered-pair discrepancies show that participant membership alone is insufficient. Keep all 380 OpenLigaDB La Liga observations quarantined until official fixture-by-fixture reconciliation and broader result verification are complete. No canonical mappings, standings, training, or predictions are authorized.
