# Layer 4 — 2. Bundesliga alias-candidate official schedule review (28 November 2026)

## Decision summary

**Review result:** 8/8 candidate pairs are corroborated as the same scheduled fixtures by the official Bundesliga/DFB matchday schedules, with exact ordered home/away pairing and kickoff-instant agreement.

**Entity-link decision:** no provider alias or canonical team/fixture link is written by this review. The evidence supports fixture-pairing adjudication for this bounded sample; explicit season-scoped alias registration remains a separate controlled change requiring review against the canonical team register. No source is promoted and no prediction use is authorized.

## Evidence provenance

- Source qualification workflow: [run 46106135919](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46106135919)
- Artifact ID: `15247049886`
- Artifact ZIP SHA-256: `23b378e179963ee50ff8dc9b5a1057dfcdc7c75c965caf416a395e0b6e98d5d5`
- Reconciliation JSON SHA-256: `2c6d56e324a9365438acce1a51ee276f52d628abf02b1ebf13a2b4a77b89b1e5`
- Review scope: all eight `2. Bundesliga` entries in the 28 November manual-review queue (season `2026-27`).
- Provider observations: DataSportsAPI and Highlightly; both records in each pair report complete record provenance in the captured reconciliation.

## Official schedule sources

1. [DFB Datencenter — 2. Bundesliga 2026/27, Matchday 13](https://datencenter.dfb.de/en/competitions/3/seasons/current/current_matchweek) lists the 28–29 November pairings and local kickoff times.
2. [Bundesliga official — Matchday 13](https://www.bundesliga.com/en/2bundesliga/matchday/2026-2027/13) independently lists the same round and kickoff schedule.
3. [Bundesliga official — Matchday 14](https://www.bundesliga.com/en/2bundesliga/matchday/2026-2027/14) lists the 4–6 December pairings and kickoff times.
4. [Bundesliga official — confirmed kick-off times](https://www.bundesliga.com/en/bundesliga/news/confirmed-kick-off-times-dates-2026-27-fixtures-23955/) confirms Hannover–Hertha at 20:30 CET on 5 December.

The official schedules use CET (UTC+1) for the listed local times. The UTC comparison below is performed against the already normalized provider `kickoff_utc` values; no timezone is inferred from provider-local strings.

## Candidate adjudication

| Provider UTC kickoff | DataSportsAPI event / labels | Highlightly event / labels | Official schedule | Result |
|---|---|---|---|---|
| 2026-11-28 12:00Z | `1221776` — SG Dynamo Dresden vs FC St. Pauli | `1341388683` — Dynamo Dresden vs FC St. Pauli | Dynamo Dresden vs FC St. Pauli, 13:00 CET | Exact pairing and kickoff corroborated |
| 2026-11-28 12:00Z | `1221777` — Hertha BSC vs Karlsruher SC | `1341386130` — Hertha Berlin vs Karlsruher SC | Hertha BSC vs Karlsruher SC, 13:00 CET | Exact pairing and kickoff corroborated |
| 2026-11-28 12:00Z | `1221778` — Holstein Kiel vs 1. FC Kaiserslautern | `1341386981` — Holstein Kiel vs FC Kaiserslautern | Holstein Kiel vs 1. FC Kaiserslautern, 13:00 CET | Exact pairing and kickoff corroborated |
| 2026-11-29 12:30Z | `1221782` — 1. FC Magdeburg vs Energie Cottbus | `1341387832` — FC Magdeburg vs Energie Cottbus | 1. FC Magdeburg vs Energie Cottbus, 13:30 CET | Exact pairing and kickoff corroborated |
| 2026-12-04 17:30Z | `1221783` — Arminia Bielefeld vs SG Dynamo Dresden | `1341390385` — Arminia Bielefeld vs Dynamo Dresden | Arminia Bielefeld vs Dynamo Dresden, 18:30 CET | Exact pairing and kickoff corroborated |
| 2026-12-05 12:00Z | `1221785` — 1. FC Nürnberg vs VfL Bochum 1848 | `1341395491` — FC Nurnberg vs VfL Bochum | 1. FC Nürnberg vs VfL Bochum, 13:00 CET | Exact pairing and kickoff corroborated |
| 2026-12-05 12:00Z | `1221787` — 1. FC Kaiserslautern vs SpVgg Greuther Fürth | `1341393789` — FC Kaiserslautern vs SpVgg Greuther Fürth | 1. FC Kaiserslautern vs SpVgg Greuther Fürth, 13:00 CET | Exact pairing and kickoff corroborated |
| 2026-12-05 19:30Z | `1221788` — Hannover 96 vs Hertha BSC | `1341392938` — Hannover 96 vs Hertha Berlin | Hannover 96 vs Hertha Berlin, 20:30 CET | Exact pairing and kickoff corroborated |

**Result:** 8/8 ordered fixture pairings and kickoff instants agree with the official schedule. There is no kickoff conflict in this batch.

## Name-variant observations

The reviewed provider labels include these display-name variants:

- `SG Dynamo Dresden` / `Dynamo Dresden`
- `Hertha BSC` / `Hertha Berlin`
- `1. FC Kaiserslautern` / `FC Kaiserslautern`
- `1. FC Magdeburg` / `FC Magdeburg`
- `1. FC Nürnberg` / `FC Nurnberg`
- `VfL Bochum 1848` / `VfL Bochum`

These are evidence-backed candidate variants for the `2026-27` 2. Bundesliga scope. This review does not claim that a display-name match alone establishes a durable team identity across every season or competition.

## Controls and follow-up

- Keep all original provider labels, IDs, raw payloads, hashes and retrieval timestamps unchanged.
- Do not rewrite the historical reconciliation artifact or retroactively inflate its exact-match count.
- Record this as a separate official schedule adjudication report linked to the original candidate queue.
- If the canonical team register is reviewed and the exact provider team IDs are in scope, register only explicit, season-scoped aliases with a separate auditable change and regression tests.
- Leave all other 129 candidate pairs pending; this review does not extrapolate beyond the eight 2. Bundesliga candidates.
- This 28 November run predates the lifecycle-aware reconciliation merge. The next natural post-merge Layer 4 run remains the acceptance test for active fixture filtering.

## Authorization boundary

`canonical_promotion_authorized=false` and `prediction_use_authorized=false` remain unchanged. This report performs no database writes, source promotion, prediction execution, model training or weight changes.
