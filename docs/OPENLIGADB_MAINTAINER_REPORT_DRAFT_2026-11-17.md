# OpenLigaDB maintainer report draft — 2026 `la1` contamination

**Status:** Draft only. No external report has been submitted.

**Prepared:** 2026-11-17  
**Provider:** OpenLigaDB  
**Relevant provider endpoints:**
- `GET /getmatchdata/la1/2026`
- `GET /getmatchdata/{matchId}`

## Summary

The 2026 OpenLigaDB season response labelled `la1` (league ID `4936`, LaLiga EA Sports 2026/2027) contains 380 unique match records. A total of 140 records involve four clubs outside the La Liga 2026/27 roster: AFC Ajax, AZ Alkmaar, Excelsior Rotterdam and SC Cambuur.

Of the 140 affected rows, 40 are marked completed and 100 upcoming. The remaining 240 ordered pairings match the official LALIGA calendar.

## Provenance findings

The read-only provenance audit compared the 140 affected records in the retained collector CSV, fresh season endpoint records and individual match endpoint responses:

- 140/140 matched on the compared core fields: league identity, match ID, kickoff, finished flag, team IDs/names, result JSON and last-update time.
- Fresh season and individual-match endpoints agreed on those core fields for 140/140.
- The same out-of-roster teams are present in both provider-native responses. This supports that the anomaly exists in provider responses rather than being introduced by CSV parsing/upsert logic.
- This does not establish how the records entered the provider database.
- The retained CSV stores raw-payload hashes but not the original full JSON. Its historical hash differences therefore cannot be attributed to individual fields.
- Fresh season and single-match raw payload hashes agreed for 139/140 records. Match 85382 is the sole full-payload mismatch.

Evidence artifact: [OpenLigaDB provenance audit artifact](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44141785002/artifacts/14355166916)

## Separate match 85382 goal-array ordering difference

Match 85382 (Real Sociedad vs AZ Alkmaar; 2026-09-13) has matching core fixture/result fields between the season and single-match endpoints, including a 0-3 full-time result. A repeated audit found no difference in the actual goal-event records.

The first provenance comparison reported positional differences under `goals[1]` and `goals[2]`. A repeated read-only audit then queried the season and single-match endpoints three times, with 60 seconds between every request. All six requests returned HTTP 200.

The endpoints consistently returned the same three goal records and identical per-goal fields when matched by `goalID`, but the array order differed:
- Season endpoint: `148052, 148054, 148053`
- Individual-match endpoint: `148052, 148053, 148054`

The raw payload hashes therefore differ, but the repeated audit found no event-content mismatch after matching records by `goalID`. The initial positional comparison was misleading; consumers should compare goal records by their stable `goalID`, not by array index. This does not verify the fixture's competition assignment or the correctness of the score against an independent source.

Repeated audit artifact: [match 85382 endpoint comparison](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44155045595/artifacts/14360133868).

## Questions for maintainers

1. Is it expected that the 2026 `la1` season response contains fixtures involving AFC Ajax, AZ Alkmaar, Excelsior Rotterdam and SC Cambuur?
2. Can you determine whether these records were assigned to the wrong league, copied/merged from another competition, or affected by another provider-side data issue?
3. Is a correction planned? If so, when should consumers re-run the comparison?
4. Does OpenLigaDB define a stable ordering guarantee for the `goals` array, or should consumers always match events by `goalID`?

## Affected match IDs

The 140 affected match IDs from the retained audit artifact are:

```text
85341, 85347, 85350, 85352, 85353, 85339, 85344, 85359, 85362, 85363, 85364, 85366, 85373, 85365, 85379, 85375, 85378, 85382, 85386, 85390, 85401, 85395, 85402, 85396, 85405, 85408, 85406, 85418, 85415, 85423, 85421, 85391, 85427, 85426, 85429, 85433, 85441, 85439, 85435, 85437, 85450, 85445, 85456, 85457, 85460, 85458, 85467, 85468, 85471, 85474, 85476, 85477, 85478, 85480, 88583, 85485, 85487, 85491, 85492, 85496, 85497, 85499, 85501, 85507, 85510, 85511, 85513, 85516, 85517, 85521, 85525, 85528, 85529, 85532, 85535, 85536, 85537, 85540, 85545, 85548, 85551, 85553, 85556, 85561, 85568, 85570, 85574, 85576, 85577, 85579, 85580, 85585, 85590, 85591, 85595, 85596, 85600, 85601, 85606, 85609, 85612, 85613, 85615, 85617, 85618, 85620, 85625, 85629, 85632, 85633, 85636, 85639, 85640, 85644, 85646, 85647, 85649, 85650, 85655, 85656, 85659, 85664, 85665, 85670, 85674, 85676, 85679, 85682, 85683, 85685, 85687, 85691, 85693, 85696, 85699, 85704, 85705, 85706, 85709, 85712
```

## Consumer-side safeguards

OpenFooty has kept all 380 observations from this `la1` season quarantined, with result verification status `unverified`. No canonical mappings were created; no scores were promoted; no standings were derived; and no models were trained or predictions generated from these observations.

The focused follow-up diagnostic is read-only and spaces requests conservatively. The repeated endpoint audit completed successfully under Actions run [#44155045595](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44155045595). It was read-only, made three paired comparisons with 60-second spacing, and uploaded the evidence artifact linked above. The audit confirmed stable endpoint-specific payloads and identical goal records by `goalID`, with ordering as the only observed difference.

## Suggested submission destination

The OpenLigaDB Samples repository describes itself as the API issue tracker: https://github.com/OpenLigaDB/OpenLigaDB-Samples

A related historical issue, [#54 — Teamvergleich enthält Spiele aus doppelte Ligen](https://github.com/OpenLigaDB/OpenLigaDB-Samples/issues/54), concerns cross-league mixing in a different team-comparison endpoint. It is relevant background but does not establish the cause of this 2026 season/single-match anomaly.

Official terms list `info@openligadb.de` for questions and problem reports: https://www.openligadb.de/en/terms-of-use
