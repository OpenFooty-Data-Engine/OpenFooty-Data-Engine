# Competition qualification audit update — 18 November 2026

Research-only record. This document does not promote any provider or competition.

## World Cup — FIFA comparison status

Source artifact: OpenLigaDB qualification run 44320054682, artifact 14434122731, ZIP SHA-256 `d82369ce81d9d781d5875a64bb9be753505424bf58666492ae54d1d7bd28c895`.

The 104-row reconciliation report was generated from the provider-native ledger and FIFA's official match-report hubs:
- Group-stage hub: https://www.fifatrainingcentre.com/en/fifa-world-cup-2026/match-report-hub.php
- Knockout-stage hub: https://www.fifatrainingcentre.com/en/fifa-world-cup-2026/match-report-hub-knockout-stage.php

Recorded results:
- 104 provider rows; 104 FIFA pairings; 104 ordered-pairing matches.
- 104/104 match-score agreements under the report's stated score rule (match score after regulation/extra time).
- 4 penalty shootouts; 1/4 penalty-tally agreements; 3 discrepancies.
- Kickoff comparisons completed: 0/104.
- Provider result kind remains `Unknown` where supplied; score agreement does not establish provider result semantics.

Penalty discrepancies (provider vs FIFA, as recorded in the reconciliation report):
- Germany–Paraguay: 4–5 vs 3–4.
- Netherlands–Morocco: 3–4 vs 2–3.
- Australia–Egypt: 3–5 vs 2–4.
- Switzerland–Colombia: 4–3 vs 4–3 (agreement).

Qualification remains incomplete. The match-by-match report's kickoff comparison is explicitly not performed; a full timezone-aware schedule reconciliation and rights assessment remain outstanding.

## 2. Bundesliga — DFL source acquired; full diff still pending

Provider-native OpenLigaDB evidence (artifact 14433022672, observed 2026-11-18T13:51:59Z):
- 306 fixture rows, 18 team identities, 99 finished rows, 207 upcoming rows.
- The provider's 18 team names match the current official DFL/Bundesliga 2026/27 club register (18/18), allowing documented name normalization for Dynamo Dresden and Energie Cottbus.
- 306 unique ordered pairings were reported in the prior project audit.
- All 306 kickoff fields are parseable UTC timestamps in the artifact.

Official DFL 2026/27 club register: https://www.bundesliga.com/en/2bundesliga/clubs

Official DFL fixture-list PDF:
https://media.dfl.de/sites/3/2026/07/EN_uvW2SdCp_Bundesliga-2_Fixture-List_2026_27.pdf

The PDF is a 2026/27 full-season fixture list, status 2 July 2026 and explicitly subject to change. It contains matchdays 1–34 and 306 numbered fixtures. It is suitable as the initial pairing/calendar reference, but not as the sole authority for exact kickoff times after later scheduling changes.

Prior project notes record these spot checks (not newly rerun in this update):
- 18/18 matchday 1–2 ordered pairings matched.
- 9/9 matchday 1 results matched.
- 9/9 matchday 12 pairings and UTC kickoff instants matched against the later official schedule.
- The remaining 288 fixture pairings and 90 completed scores were still pending at the time of that note.

Next required work: a complete 306-row ordered-pairing diff against the DFL PDF, 99 completed-score checks against official match centres, and a kickoff audit that uses the latest DFL scheduling notices for exact dates/times. The PDF's provisional weekend windows must not be mistaken for confirmed kickoff instants.

## UEFA Champions League — confirmed roster identity anomaly

OpenLigaDB 2026/27 UCL artifact (run 44318059264; artifact 14433022672) lists 36 team identities but includes `Excelsior Rotterdam` and does not list `Barcelona`.

The same provider team ID 356 / `Excelsior Rotterdam` also appears in the LaLiga provider roster, where it is already one of the out-of-roster entities in the existing 140-row LaLiga contamination quarantine. This cross-competition recurrence strengthens the need to investigate the provider's entity catalogue/linkage rather than treating this as a one-off UCL display-name typo.

The eight OpenLigaDB fixtures attached to provider team ID 356 / `Excelsior Rotterdam` are:

| Provider match ID | Kickoff UTC | Opponent | Provider score/status |
|---:|---|---|---|
| 87394 | 2026-09-09 16:45 | Feyenoord | 5–1 |
| 87409 | 2026-10-13 19:00 | Galatasaray | 1–4 |
| 87432 | 2026-10-20 19:00 | Paris Saint-Germain | 4–2 |
| 87445 | 2026-11-03 20:00 | Aston Villa | 3–0 |
| 87469 | 2026-11-25 17:45 | Sabah | Upcoming |
| 87480 | 2026-12-08 20:00 | Manchester City | Upcoming |
| 87508 | 2027-01-20 20:00 | Sporting CP | Upcoming |
| 87517 | 2027-01-27 20:00 | Como | Upcoming |

UEFA's official Barcelona team schedule lists the same eight opponents and match outcomes:
https://www.uefa.com/uefachampionsleague/news/02a8-2176fa83582b-d99f0b27f405-1000--champions-league-league-phase-fixtures-by-team/

It records Barcelona 5–1 Feyenoord (9 Sep), Galatasaray 1–4 Barcelona (13 Oct), Paris Saint-Germain 4–2 Barcelona (20 Oct), Barcelona 3–0 Aston Villa (3 Nov), followed by Sabah, Manchester City, Sporting CP and Como on the same respective future dates.

This is strong evidence of an entity-label/identity mapping error in the provider's UCL population: the fixture sequence and scores correspond to Barcelona, but the provider roster and match rows identify team ID 356 as Excelsior Rotterdam. Do not silently rename the raw provider entity or promote the affected rows. Quarantine all eight fixtures and investigate provider team ID provenance and cross-competition identity collisions.

## UEFA Europa League and Conference League — Matchday 4 spot checks

The OpenLigaDB latest completed matchday rows were compared with UEFA's official matchday 4 reports:
- UEL official results: https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-the-league-phase-fixtures-and-results/
- UECL official results: https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--2026-27-conference-league-all-the-league-phase-fixtures/

The latest provider rows inspected include 18 Europa League and 18 Conference League matchday 4 fixtures/results. These are spot checks only, not full 144-row or 108-row season reconciliation. A complete team-roster, ordered-pairing, kickoff and result comparison remains required.

## Qualification decisions and safeguards

- OpenLigaDB remains `probe_only`.
- The World Cup result-kind semantics remain unresolved; the 3 penalty-tally discrepancies remain quarantined.
- 2. Bundesliga remains unqualified pending the full 306-fixture and 99-result reconciliation.
- UCL is not qualified; the Barcelona/Excelsior identity anomaly is a material roster-integrity failure until resolved.
- UEL and UECL are not qualified; recent matchday checks do not replace full-season validation.
- No canonical ingestion, standings, training, prediction use or production activation is authorized.
- No model weights, production data or prediction calculations are changed.

## Next actions

1. Produce the durable FIFA 104-row ledger with official evidence URLs, separate regulation/extra-time/penalty fields, and 104 kickoff comparisons.
2. Complete the DFL 2. Bundesliga 306-pairing diff and 99 official result checks; validate exact kickoff times only against current scheduling notices.
3. Investigate UCL provider team ID 356 and quarantine all eight affected Barcelona fixtures until the identity mapping is explained.
4. Complete full-roster and full-fixture reconciliation for UCL, UEL and UECL, retaining duplicate-row anomalies.
5. Continue Premier League, Bundesliga and La Liga discrepancies.
6. Perform separate-day correction-latency testing and finish source-rights review before any promotion proposal.
