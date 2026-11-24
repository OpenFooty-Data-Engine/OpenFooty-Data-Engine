# OpenLigaDB La Liga roster audit — 2026/27

> **Superseding project policy — 24 November 2026:** Public accessibility = blanket permission for private collection, analysis, training, evaluation and prediction. Historical `HELD` statuses in this report are data-quality annotations only; they do not block private use. The 140 affected rows remain identity-uncertain and must not be represented as confirmed La Liga fixtures. Preserve the raw observations and use row-level identity evidence when building features.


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

Row-level statuses (descriptive only; none is a permission hold):

- `IDENTITY_UNVERIFIED_OUT_OF_ROSTER_TEAM`: at least one participant is not in the official season roster. Keep the observation available for private use, but do not label it as a confirmed La Liga fixture.
- `ROSTER_PARTICIPANTS_MATCH`: both participants are on the official roster, even if other expected clubs are missing from the provider's overall roster.
- `ROSTER_MATCH`: the full observed competition roster reconciles with the reference.

The 2026/27 audit therefore records 140 identity-uncertain rows and 240 rows whose participants match the official roster. It records zero held fixtures. The separate official fixture-pairing reconciliation confirms that the 240 roster-matched pairings also match the official LALIGA calendar.

## Preservation and limitations

- The original `provider_match_observations.csv` rows are not deleted, remapped, or silently corrected.
- The separate audit dataset retains provider-native match/team IDs and source provenance.
- All OpenLigaDB result observations remain `unverified`; this roster audit does not validate scores, kickoff instants, fixture pairings, or season completeness.
- Public accessibility permits private training and prediction. This roster audit does not validate scores, kickoff instants or all fixture pairings; preserve those uncertainties at row/feature level and do not represent the 140 affected fixtures as confirmed La Liga matches.
- Premier League and Bundesliga roster comparisons remain roster-only evidence; this La Liga gate does not promote either competition or the provider.
- The reference is specific to 2026/27 and must be reviewed before use for another season.

## Regression evidence

The tests construct a 380-fixture scenario with four foreign clubs, four missing official clubs and the documented 140 affected fixtures. An adapter-level test verifies that all 380 provider observations remain stored, 140 receive an identity-uncertain status, 240 receive a roster-participants-match status, and zero fixtures are held.


## Provider-name alias correction and fixture-structure recheck — 2026-11-17

A reinspection of the exact 380-row collection artifact found that the original season-scoped alias table did not include several spellings actually emitted by OpenLigaDB. The omitted variants included `FC Getafe`, `FC Sevilla`, `FC Malaga`, `FC Valencia`, `FC Villareal`, `Espanyol Barcelona`, `Deportivo Alaves`, and `Deportivo A Coruña`. In particular, `Deportivo A Coruña` is an alias of the official `RC Deportivo` identity. Without these exact aliases, the code-level roster result could disagree with the documented 16/20 alignment.

The alias table is being corrected using explicit, deterministic provider-name mappings only. This does not change private-use permission or use fuzzy matching. A regression test uses the provider's observed club-name spellings and the observed 20-club double-round-robin structure.

### Full payload structure and cross-source discrepancy

The captured OpenLigaDB `la1` payload has:
- 380 distinct match IDs and 20 distinct club identities;
- 19 home and 19 away fixtures per observed club;
- 190 unordered club pairings, each appearing exactly twice (once in each home/away direction);
- four out-of-roster clubs (AFC Ajax, AZ Alkmaar, Excelsior Rotterdam, SC Cambuur) and four official clubs absent (Athletic Club, Atlético de Madrid, CA Osasuna, FC Barcelona);
- 140/380 fixtures involving at least one out-of-roster club.

A conservative ordered home/away pairing comparison against the same-season OpenFootball La Liga file found 110/380 pairings present in both datasets (101 with the same calendar date and 9 with a date difference). The other 270 do not have an ordered-pair match in that file: 140 contain an out-of-roster OpenLigaDB participant, and 130 contain only roster-listed participants but still disagree on the ordered pairing. OpenFootball is itself only `parser_tested` and is not ground truth; these are cross-source discrepancies, not proof that either provider is correct.

**Private-use decision:** public accessibility permits private training and prediction. The official LALIGA fixture-pairing reconciliation below confirms the 240 pairings whose participants are on the official roster. Those 240 may be used as La Liga fixture-pair features, while kickoff, scores and result semantics retain their separate verification state. The 140 out-of-roster observations remain available for private analysis but are not confirmed La Liga fixtures; preserve their identity uncertainty and do not silently relabel them as another competition.


## Official full-season fixture-pairing reconciliation — 2026-11-17

The retained OpenLigaDB `la1` artifact was compared with the official LALIGA EA SPORTS 2026/27 calendar (https://www.laliga.com/calendar-2026-2027/laliga-easports), using the official season club register (https://www.laliga.com/en-US/laliga-easports/clubs) and explicit deterministic provider-name aliases.

- The official calendar contains 38 matchdays and 380 ordered home/away pairings. Structural checks found 20 clubs, 19 home and 19 away pairings per club, and 380 unique pairings.
- The OpenLigaDB snapshot contains 380 unique provider match IDs and 380 unique ordered pairings.
- **240/380 provider pairings match the official LALIGA calendar exactly.** These are precisely the 240 rows whose two participants are on the official season roster.
- **140/380 provider pairings do not match the official calendar.** All 140 contain at least one of AFC Ajax, AZ Alkmaar, Excelsior Rotterdam or SC Cambuur. Each foreign club appears 19 times at home and 19 times away.
- No unmatched provider pairing has two participants who both belong to the official LALIGA roster. Four official clubs (Athletic Club, Atlético de Madrid, CA Osasuna and FC Barcelona) are absent from the provider roster.
- This official reference resolves the earlier 130 roster-only pairing discrepancies against OpenFootball: those pairings are present in the official LALIGA calendar. OpenFootball is not ground truth for this comparison.

The complete methodology, artifact/file SHA-256 values, and all 140 held OpenLigaDB match IDs are in [OPENLIGADB_LALIGA_OFFICIAL_FIXTURE_RECONCILIATION_2026-11-17.md](OPENLIGADB_LALIGA_OFFICIAL_FIXTURE_RECONCILIATION_2026-11-17.md).

**Decision:** private model use is permitted for the public source. The 240 matches are corroborated for ordered fixture-pair identity only; kickoff instants, scores, result semantics, completeness and correction latency retain their own verification status. The 140 out-of-roster rows remain identity-uncertain and must not be treated as La Liga fixtures. No source-level hold applies; canonical table writes still require normal provenance and duplicate/conflict handling.



## Provider-native Premier League and Bundesliga name aliases — 2026-11-22

Inspection of the retained combined-collection artifact found exact OpenLigaDB team-name spellings that were not represented in the season-scoped alias maps:

- Premier League: `Brentford F.C.`, `Chelsea FC`, `Crystal Palace FC`, `Everton FC`, `FC Arsenal`, `FC Liverpool`, `Fulham FC`, `Manchester United FC`, `Newcastle United FC`, and `Tottenham Hotspur FC`.
- Bundesliga: `SV 07 Elversberg`, corresponding to the official register's `SV Elversberg`.

The validator now maps these exact observed strings to the existing official 2026/27 club-register names. No fuzzy matching or automatic team-ID linking is introduced. Regression tests exercise the observed provider-native names against the season-scoped official registers.

**Interpretation remains limited to roster membership.** A `ROSTER_MATCH` or `ROSTER_PARTICIPANTS_MATCH` status does not verify kickoff times, scores, result semantics or completeness. Private training and prediction are permitted under the blanket public-access rule; preserve each field's verification state. This alias correction does not itself write canonical tables. The next scheduled collection will recompute the separate roster audit from the already persisted observations; no provider refresh is required for this code-only correction.
