# Competition qualification audit update — 18 November 2026

Research-only record. This document does not promote any provider or competition.

## World Cup — FIFA comparison status (artifact recheck)

Source artifact: OpenLigaDB qualification run 44320054682, artifact 14434122731, ZIP SHA-256 `d82369ce81d9d781d5875a64bb9be753505424bf58666492ae54d1d7bd28c895`.

The downloaded ZIP contains:
- `openligadb_2026.json`
- `openligadb_worldcup_2026_ledger.json`

The ledger integrity check confirms 104 rows, 104 unique provider match IDs, and no duplicate provider match IDs. However, the official-reconciliation fields in the actual artifact are not populated:
- FIFA regulation scores: 0/104 populated.
- FIFA after-extra-time scores: 0/104 populated.
- FIFA penalty outcomes: 0/104 populated.
- FIFA evidence URLs: 0/104 populated.
- `comparison_status=awaiting_official_reconciliation`: 104/104.
- `result_verification_status=unverified`: 104/104.
- Provider result kind `Unknown`: 104/104.
- No explicit `After90Minutes` row: 95/104.

**Correction to the earlier narrative:** the earlier statement that 104/104 pairings and scores had been independently matched to FIFA is not reproducible from the cited artifact. It must not be counted as completed until a row-level reconciliation report with official FIFA URLs and score fields is produced and retained. The earlier three penalty-tally discrepancies remain investigation leads, not verified ledger outcomes, because the cited ledger does not contain the FIFA comparison evidence.

FIFA's official schedule states that kick-off times are listed in Eastern Time (ET): https://www.fifa.com/en/articles/match-schedule-fixtures-results-teams-stadiums. The artifact contains provider UTC kickoffs, but no row-level timezone conversion or official kickoff comparison has been recorded. Kickoff reconciliation remains 0/104.

Provider semantics remain unresolved. OpenLigaDB's own explanation of `Unknown` means the result slot's meaning has not been recorded; it cannot be treated as a regulation-time score. Keep all 104 observations held, and all 95 rows without an explicit `After90Minutes` value excluded from regulation-time score evaluation.

## 2. Bundesliga — additional independent checks

Provider-native OpenLigaDB artifact: run 44318059264, artifact 14433022672, observed 2026-11-18T13:51:59Z.

The artifact records 306 fixture rows, 18 team identities, 99 finished rows and 207 upcoming rows. The provider roster contains the 18 expected clubs after documented name normalization for Dynamo Dresden and Energie Cottbus. All 306 provider kickoff fields are parseable UTC timestamps. These structural checks do not by themselves establish exact fixture correctness.

### Cumulative official fixture/result baseline

The earlier DFL reconciliation established 18/306 ordered home/away pairings across Matchdays 1–2 and 9/99 completed scores for Matchday 1. The current pass adds all nine Matchday 11 ordered pairings from the DFL fixture list and all nine Matchday 11 results from the official DFL Matchday 11 report. Matchday 12 adds a further nine ordered pairings and exact kickoff instants.

Cumulative independently checked counts:
- Ordered fixture pairings: 27/306 (Matchdays 1, 2, 11 and 12).
- Completed regulation-time results: 18/99 (Matchdays 1 and 11).
- Exact UTC kickoff instants: 9/306 (Matchday 12 only).
- The remaining 279 fixture pairings, 81 completed results and 297 exact kickoff checks remain open. Matchday 11's original PDF lists a weekend date window, so its exact kickoff times are not counted as verified.

Official references:
- DFL club register: https://www.bundesliga.com/en/2bundesliga/clubs
- Official 2026/27 fixture-list PDF (status 2 July 2026; explicitly subject to change): https://media.dfl.de/sites/3/2026/07/EN_uvW2SdCp_Bundesliga-2_Fixture-List_2026_27.pdf
- Official Matchday 11 results: https://www.bundesliga.com/en/2bundesliga/news/second-division-matchday-11-highlights-hertha-wolfsburg-heidenheim-hannover-bochum-39854
- Official Matchday 12 schedule: https://www.bundesliga.com/en/2bundesliga/news/second-division-matchday-12-highlights-cottbus-hertha-wolfsburg-kiel-40013

### Newly rechecked Matchday 11 results

All nine provider `After90Minutes` scores for Matchday 11 (6–8 November) agree with the official Bundesliga Matchday 11 results:

| Match | OpenLigaDB | Official DFL |
|---|---:|---:|
| Dynamo Dresden–Greuther Fürth | 3–0 | 3–0 |
| Eintracht Braunschweig–Energie Cottbus | 0–0 | 0–0 |
| Nürnberg–Darmstadt | 2–0 | 2–0 |
| Holstein Kiel–Arminia Bielefeld | 1–2 | 1–2 |
| Osnabrück–Kaiserslautern | 0–1 | 0–1 |
| Hertha–Wolfsburg | 2–1 | 2–1 |
| Heidenheim–Hannover | 2–2 | 2–2 |
| Bochum–Karlsruhe | 3–2 | 3–2 |
| Magdeburg–St. Pauli | 4–1 | 4–1 |

Result check: 9/9 exact agreements for this matchday. This is a sample, not completion of the 99-result audit.

### Newly rechecked Matchday 12 fixtures and kickoffs

All nine ordered home/away pairings and exact kickoff instants in the provider artifact match the official DFL Matchday 12 schedule (20–22 November). DFL's announcement gives local CET times; the provider UTC values are one hour earlier, as expected for CET:

| Fixture | Provider kickoff UTC | Official DFL local time |
|---|---:|---:|
| Arminia Bielefeld–Magdeburg | 20 Nov 17:30 | 18:30 CET |
| Darmstadt–Heidenheim | 20 Nov 17:30 | 18:30 CET |
| Nürnberg–Eintracht Braunschweig | 21 Nov 12:00 | 13:00 CET |
| Hannover–Greuther Fürth | 21 Nov 12:00 | 13:00 CET |
| Wolfsburg–Holstein Kiel | 21 Nov 12:00 | 13:00 CET |
| St. Pauli–Bochum | 21 Nov 19:30 | 20:30 CET |
| Energie Cottbus–Hertha | 22 Nov 12:30 | 13:30 CET |
| Karlsruhe–Osnabrück | 22 Nov 12:30 | 13:30 CET |
| Kaiserslautern–Dynamo Dresden | 22 Nov 12:30 | 13:30 CET |

Fixture/kickoff check: 9/9 exact agreements for this matchday. The DFL PDF's provisional weekend windows are not used as exact kickoff evidence.

The full 306 ordered-pairing diff and remaining 90 result checks are still pending. The 99-result and full-season kickoff gates are therefore open. No promotion is justified.

## UEFA Champions League — Barcelona/Excelsior identity anomaly

The OpenLigaDB 2026/27 UCL artifact (run 44318059264; artifact 14433022672) records 36 team identities, including `Excelsior Rotterdam` (provider team ID 356), while `Barcelona` is absent.

The eight fixtures attached to team ID 356 are:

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

UEFA's official Barcelona schedule lists the same eight opponents, dates and four completed scores: https://www.uefa.com/uefachampionsleague/news/02a8-2176fa83582b-d99f0b27f405-1000--champions-league-league-phase-fixtures-by-team/. FC Barcelona independently confirms the same eight fixtures and local kick-off times: https://www.fcbarcelona.com/en/news/4568631/dates-and-times-for-uefa-cl-league-phase-fixtures-confirmed.

The same provider team ID 356 / `Excelsior Rotterdam` appears in the LaLiga 2026/27 provider roster and in 38 LaLiga fixture rows. This cross-competition recurrence supports investigating the provider's shared entity identity/catalogue, not treating the UCL anomaly as an isolated display typo.

**What is established:** provider-native season evidence labels ID 356 as Excelsior in both competitions; the eight UCL fixtures correspond to Barcelona's official schedule; Barcelona is absent from the provider's UCL roster.

**What remains unresolved:** the provider-side origin of the incorrect identity association, the history of team ID 356, and whether a provider catalogue/linking operation or an earlier data-entry process caused it. The downloaded qualification artifact contains normalized match evidence and hashes, not the complete original nested API payloads or a provider maintainer explanation. Do not silently rename ID 356 to Barcelona. Keep all eight fixtures quarantined pending original payload and provider-side provenance evidence.

## UEFA Europa League and Conference League — Matchday 4 spot checks

The OpenLigaDB latest completed matchday rows were compared with UEFA's official matchday 4 reports:
- UEL: https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-the-league-phase-fixtures-and-results/
- UECL: https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--2026-27-conference-league-all-the-league-phase-fixtures/

The inspected sample includes 18 UEL and 18 UECL Matchday 4 fixtures/results. These are spot checks only, not full 144-row or 108-row season reconciliation. Full roster, ordered-pairing, kickoff and result audits remain required.

## Qualification decisions and safeguards

- OpenLigaDB remains `probe_only`.
- World Cup 2026 remains held: 104/104 ledger rows are unverified, 95 lack explicit `After90Minutes`, and 0/104 official kickoff comparisons are recorded.
- 2. Bundesliga remains unqualified: new checks establish 9/9 Matchday 11 score agreements and 9/9 Matchday 12 fixture/kickoff agreements, but not the full 306/306 and 99/99 gates.
- UCL remains unqualified; eight Barcelona schedule fixtures are attached to provider ID 356 labelled Excelsior.
- UEL and UECL remain unqualified; matchday spot checks do not replace full-season validation.
- No canonical ingestion, standings, training, prediction use or production activation is authorized.
- No model weights, production data or prediction calculations are changed.

## Next actions

1. Obtain and preserve the original nested provider API payloads and team-ID provenance for UCL matches 87394, 87409, 87432, 87445, 87469, 87480, 87508 and 87517; request provider explanation for ID 356.
2. Complete the 2. Bundesliga 306-pairing comparison, remaining 90 score checks, and exact kickoff verification using the latest DFL scheduling notices.
3. Build the actual 104-row FIFA comparison ledger with official evidence URLs, explicit score-type semantics, and timezone-aware kickoff conversions. Correct the earlier narrative/artifact mismatch before reporting any World Cup agreement rate.
4. Complete full-roster and full-fixture reconciliation for UCL, UEL and UECL, retaining duplicate-row anomalies.
5. Continue Premier League, Bundesliga and LaLiga discrepancies.
6. Perform separate-day correction-latency testing and finish source-rights review before any promotion proposal.
