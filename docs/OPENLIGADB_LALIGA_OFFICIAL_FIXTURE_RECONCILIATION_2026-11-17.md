# OpenLigaDB La Liga official fixture-pairing reconciliation — 2026-11-17

## Scope

This is a read-only comparison of the retained OpenLigaDB 2026-season `la1` observations against the official LALIGA EA SPORTS 2026/27 full-season calendar.

- Official fixture reference: https://www.laliga.com/calendar-2026-2027/laliga-easports
- Official season club register: https://www.laliga.com/en-US/laliga-easports/clubs
- OpenLigaDB artifact: workflow run [44079406971](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44079406971), artifact ID `14327160033`, file `provider_match_observations.csv`.
- Snapshot retrieval date: 2026-11-17.
- Artifact ZIP SHA-256: `594111b12c840ed49a31a3a12b00321de94243a8d5f0334047431da8ce901b78`.
- CSV SHA-256: `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`.

The official calendar was transcribed as 38 matchdays with ten ordered home/away pairings per matchday. Internal structural checks confirmed 380 unique pairings, exactly 20 official clubs, and 19 home plus 19 away fixtures for every club. Explicit deterministic aliases were applied to provider spellings (including `FC Getafe`, `FC Sevilla`, `FC Malaga`, `FC Valencia`, `FC Villareal`, `Espanyol Barcelona`, `Deportivo Alaves`, `Deportivo A Coruña`, and `RC Celta`). No fuzzy matching was used.

## Provider catalogue identity and contamination context

The retained La Liga observations carry `league_shortcut=la1`, `league_id=4936`, `league_name=LaLiga EA Sports 2026/2027` and `league_season=2026`. The OpenLigaDB public 2026 league catalogue independently lists LaLiga EA Sports 2026/2027 as shortcut `la1`, league ID 4936, and lists Eredivisie separately as shortcut `ERE`, league ID 6027: https://openligadb.de/Leagues?season=2026.

The four out-of-roster clubs (AFC Ajax, AZ Alkmaar, Excelsior Rotterdam and SC Cambuur) are named as Eredivisie clubs by the official league organisation: https://eredivisie.nl/meer/merk/schrijfwijzen/.

This supports a **cross-league contamination diagnosis inside the fixture records returned under the correctly identified La Liga season**. It does not prove which upstream process introduced the contamination, whether the source API response itself was mixed, or whether a later cache/import stage merged records. Do not attribute root cause until provider-native per-match retrieval and collection logs are independently compared.

## Results

| Check | Result |
|---|---:|
| Official LALIGA ordered pairings | 380 |
| OpenLigaDB La Liga observations | 380 |
| Unique provider match IDs | 380 |
| Unique provider ordered pairings | 380 |
| Provider pairings matching official calendar | 240 |
| Provider pairings absent from official calendar | 140 |
| Official pairings absent from OpenLigaDB | 140 |
| Unmatched provider pairings with both participants on the official roster | 0 |

**All 240 OpenLigaDB fixtures whose two participants belong to the official 2026/27 LALIGA roster match an ordered home/away pairing in the official LALIGA calendar. All 140 unmatched OpenLigaDB fixture rows contain at least one out-of-roster club.** This resolves the earlier 130 roster-only pairing discrepancies against the OpenFootball file: those pairings are present in the official LALIGA schedule, so OpenFootball is not ground truth for this comparison.

The four out-of-roster teams are AFC Ajax, AZ Alkmaar, Excelsior Rotterdam and SC Cambuur. Each appears 19 times as home team and 19 times as away team (38 participant appearances). Four official LALIGA clubs are absent from the provider roster: Athletic Club, Atlético de Madrid, CA Osasuna and FC Barcelona. The fixture-level 140 count is not the sum of participant appearances; fixtures containing two out-of-roster participants are counted once.

## Traceability of the 140 held provider observations

The following provider-native OpenLigaDB match IDs are the 140 unmatched rows. They remain in the original observation CSV and are not deleted or rewritten.

```text
85339,85341,85344,85347,85350,85352,85353,85359,85362,85363,85364,85365,85366,85373,85375,85378,85379,85382,85386,85390,85391,85395,85396,85401,85402,85405,85406,85408,85415,85418,85421,85423,85426,85427,85429,85433,85435,85437,85439,85441,85445,85450,85456,85457,85458,85460,85467,85468,85471,85474,85476,85477,85478,85480,85485,85487,85491,85492,85496,85497,85499,85501,85507,85510,85511,85513,85516,85517,85521,85525,85528,85529,85532,85535,85536,85537,85540,85545,85548,85551,85553,85556,85561,85568,85570,85574,85576,85577,85579,85580,85585,85590,85591,85595,85596,85600,85601,85606,85609,85612,85613,85615,85617,85618,85620,85625,85629,85632,85633,85636,85639,85640,85644,85646,85647,85649,85650,85655,85656,85659,85664,85665,85670,85674,85676,85679,85682,85683,85685,85687,85691,85693,85696,85699,85704,85705,85706,85709,85712,88583
```

## Interpretation and limits

This verifies ordered fixture-pair identity for 240 provider observations against the official season calendar. It does **not** verify:
- the exact kickoff UTC instant or whether each displayed date/time was subsequently amended;
- the correctness of any score or result-type interpretation;
- match status, postponement/cancellation history, venue, or season completeness;
- the provider's update/correction latency or dataset-wide reliability.

The official calendar is the reference for fixture pairings, not permission to rewrite provider observations. Preserve the raw provider rows, source-native IDs, retrieval metadata and hashes.

## Current handling — 24 November 2026

- Preserve all 380 raw OpenLigaDB observations and their provider-native IDs.
- Classify the 240 rows whose two participants and ordered pairing match the official calendar as `ROSTER_MATCH`.
- Classify only the 140 rows containing at least one out-of-roster Dutch participant as `OUT_OF_ROSTER_TEAM`; do not classify them as La Liga fixtures or silently reassign them to another competition.
- The 240 fixture identities remain available for private analysis and model features subject to field-level kickoff/result validation. The aggregate roster mismatch is descriptive data-quality metadata, not a permission or prediction-use gate.
- The official calendar contains 140 La Liga fixture pairings absent from this provider snapshot. This report retains the 140 OpenLigaDB event IDs only; it does not reproduce the official 380-row fixture calendar.
- Kickoff audit status: 77 actual kickoff instants verified, six schedule-only, 157 without kickoff evidence; 163/240 actual kickoff instants remain unverified. No kickoff time is imputed.
- OpenFooty project policy permits private use of publicly accessible data without per-source operation allowlists. The official LALIGA website terms separately limit content to personal/noncommercial use and restrict public redistribution; this report does not turn the LALIGA site into a commercial/public data feed.

Next work is to verify the remaining 163 kickoff instants as official times are published, and to source the 140 missing La Liga fixtures from a provider whose terms permit the intended production use.
