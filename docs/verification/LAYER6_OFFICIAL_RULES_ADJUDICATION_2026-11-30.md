# Layer 6 official standings rules adjudication — 30 November 2026

**Layer 6 remains PARTIAL.** This register separates provider-supplied tie-break metadata from official competition rules. It does not authorize canonical standings interpretation.

## Retained provider evidence

- DataSportsAPI workflow run [#45955383797](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45955383797), artifact #15179070900.
- 13 competition snapshots, 282 standing rows, 40 raw responses; all 13 standings responses returned HTTP 200 and their raw hashes verified.
- Provider retrieval timestamps and raw SHA-256 hashes are retained per snapshot.
- The raw response metadata label is only `meta.source = "upstream"`. It does not identify the underlying publisher.
- No official publisher as-of timestamp is exposed. The HTTP Date header is a provider response timestamp, not the official table's as-of time.
- Provider tie-break rules and score units are table-level fields in `data[*]`, not `meta`. Engine PR #1052 fixes the offline summary collector; it does not make a new provider request.

## Competition rule status

| Competition | Official-rule evidence | Provider equivalence | Canonical rule use |
|---|---|---|---|
| 2. Bundesliga | VERIFIED_CURRENT_SEASON | CONDITIONAL_EQUIVALENCE_ONLY | No |
| Bundesliga | VERIFIED_CURRENT_SEASON | CONDITIONAL_EQUIVALENCE_ONLY | No |
| Championship | CURRENT_SEASON_REGULATIONS_INDEX_LOCATED_CONTENT_NOT_RETRIEVED | NOT_VERIFIED_CURRENT_SEASON | No |
| La Liga | OFFICIAL_CIRCULAR_LOCATED_PRIMERA_SCOPE_NOT_EXTRACTED | NOT_VERIFIED_PRIMERA_SCOPE | No |
| Ligue 1 | PRIOR_SEASON_ONLY | PRIOR_SEASON_COMPARISON_ONLY | No |
| Premier League | CURRENT_SEASON_HANDBOOK_LOCATED_CONTENT_NOT_RETRIEVED | NOT_VERIFIED_CURRENT_SEASON | No |
| Premiership | NOT_VERIFIED | NOT_VERIFIED | No |
| Saudi Pro League | NOT_VERIFIED | NOT_VERIFIED | No |
| Segunda División | VERIFIED_CURRENT_SEASON_FINAL_CLASSIFICATION | INCOMPLETE_OR_NOT_EQUIVALENT | No |
| Serie A | VERIFIED_CURRENT_SEASON_PARTIAL_SCOPE | INCOMPLETE_OR_NOT_EQUIVALENT | No |
| Serie B | NOT_VERIFIED | NOT_VERIFIED | No |
| UEFA Conference League | VERIFIED_CURRENT_SEASON | INCOMPLETE | No |
| UEFA Europa League | VERIFIED_CURRENT_SEASON | INCOMPLETE | No |

## Verified current-season rule evidence

### Bundesliga and 2. Bundesliga — DFL

The DFL Spielordnung (version 6 March 2026), §2(3)(c), applies to both license leagues. The sequence is overall goal difference, goals scored, aggregate head-to-head result, head-to-head away goals, total away goals, then a neutral-venue deciding match if still tied.

During the season, before both head-to-head fixtures have been played, only the first two criteria apply; unresolved clubs share the table position. After both fixtures have been played, criteria 3–5 apply. The neutral-venue match does not apply during the season. Section §2(3)(d) also defines 2–0 result treatment for matches subsequently awarded and for matches missed by a suspended club.

Official source: [DFL Spielordnung, 06.03.2026, §2](https://media.dfl.de/sites/2/2026/03/Spielordnung-SpOL-2026-03-06-Stand.pdf).

The DataSportsAPI summary only includes goal difference and goals scored. It is therefore conditionally equivalent, not generally equivalent, because the retained table does not include the completion status of both head-to-head fixtures for each tied pair.

### Serie A — 2026/27

Section 9 of the 2026/27 Regolamento Generale, incorporating FIGC Comunicato Ufficiale 244/A of 26 May 2026, specifies:
- a one-match playoff for a two-team tie for first place;
- a two-leg playoff for a tie between 17th and 18th;
- for more than two tied teams, a mini-table ordered by head-to-head points, head-to-head goal difference, overall goal difference, overall goals scored, then draw.

This is a partial current-season rule scope. Section 9 does not fully establish every two-team tie outside the title and 17th/18th cases, and it is framed around final championship classification. The provider's generic tie-break string is not equivalent.

Official source: [Lega Serie A — Regolamento Generale Competizioni 2026/2027, Section 9](https://images.legaseriea.it/image/private/fl_attachment/prd/aegoankwttfmjaamki5o.pdf).

### Segunda División — RFEF Circular 84

The retained transcription of RFEF Circular 84 (2026/27) covers Segunda División:
- two-team tie: head-to-head goal difference, overall goal difference, overall goals, fair-play classification, neutral-venue match;
- more-than-two-team tie: points in a mini-table among tied clubs, followed by head-to-head goal difference, overall goal difference, goals, fair play and neutral-venue match, subject to the clause's stated stop condition.

Article 18 defines the consequence for exclusion after two non-appearances (except force majeure) or withdrawal: last place with zero points and relegation consequences. This is not a general discretionary points-deduction rule.

Article 31 addresses suspended matches: the away team remains in or near the locality so play can resume within 24 hours if the cause ends; otherwise LALIGA sets a new date after consultation. The force-majeure provision for changes to competition bases has a specified RFEF process.

Official source: [RFEF Circular 84, 2026/27](https://rfef.es/sites/default/files/pdf/circulares/1._Circular_84_-_CNL_Primera_y_Segunda_Division___Anexo.pdf?cb=6df81e55). Retained transcription: [RFEF Circular 84 rules audit](RFEF_CIRCULAR_84_STANDINGS_RULES_2026-27.md).

The local transcription does not yet extract the Primera rule section. The Segunda rules must not be transferred to La Liga Primera by assumption.

## UEFA Europa League and Conference League — 2026/27

The official UEFA 2026/27 regulations were located for both competitions. Article 18 uses ten criteria after completion of the league phase: goal difference, goals scored, away goals, wins, away wins, opponents' points, opponents' collective goal difference, opponents' goals, disciplinary points and club coefficient.

The DataSportsAPI summary contains only the first five criteria. It is therefore incomplete for final league-phase ranking. Article 18 applies after league-phase completion; a mid-phase table remains provisional.

Articles 27 and 28 also provide the rescheduling and suspended-match rules. A match that cannot start or finish on matchday is normally completed the next day; if that is not possible, UEFA fixes a new date. Article 28 preserves applicable sanctions and defines player eligibility and the restart point when a suspended match resumes.

Official sources:
- [Europa League 2026/27 Article 18](https://documents.uefa.com/r/Regulations-of-the-UEFA-Europa-League-2026/27/Article-18-Equality-of-points-league-phase-Online?contentId=d~m2tmtG82UhZujMH0i~aQ)
- [Conference League 2026/27 Article 18](https://documents.uefa.com/r/Regulations-of-the-UEFA-Conference-League-2026/27/Article-18-Equality-of-points-league-phase-Online?contentId=d~m2tmtG82UhZujMH0i~aQ)
- [Europa League Article 27 — Rescheduling](https://documents.uefa.com/r/Regulations-of-the-UEFA-Europa-League-2026/27/Article-27-Rescheduling-of-matches-Online?contentId=i3Ttkw4aFF2NlRjOQDb3yw)
- [Conference League Article 27 — Rescheduling](https://documents.uefa.com/r/Regulations-of-the-UEFA-Conference-League-2026/27/Article-27-Rescheduling-of-matches-Online?contentId=i3Ttkw4aFF2NlRjOQDb3yw)
- [Europa League Article 28 — Suspended matches](https://documents.uefa.com/r/Regulations-of-the-UEFA-Europa-League-2026/27/Article-28-Completion-of-suspended-matches-Online?contentId=JPk7Ltwo5tad5wvXjGvc~Q)
- [Conference League Article 28 — Suspended matches](https://documents.uefa.com/r/Regulations-of-the-UEFA-Conference-League-2026/27/Article-28-Completion-of-suspended-matches-Online?contentId=JPk7Ltwo5tad5wvXjGvc~Q)

## Located but not verified for 2026/27

- **Premier League:** the official 2026/27 handbook is listed as published 31 July 2026, but its 14.6 MB PDF content was not retrieved for clause-level review.
- **Championship:** the EFL official regulations index is located, but the exact 2026/27 clauses were not extracted.
- **Ligue 1:** the located Article 518 ter text is from the 2025/26 regulations only; it is not carried forward to 2026/27.
- **Eredivisie:** the located KNVB paid-football regulations are the 2025/26 version; current 2026/27 table rules remain unverified.
- **Premiership, Saudi Pro League and Serie B:** current official tie-break rules have not been adjudicated. UEFA Europa League and Conference League are covered above.

Provider zone labels are retained separately. For example, the Premiership response contains “Championship round” and “Relegation Round”; those provider labels are not treated as proof of official split-table semantics.

## Lineage and promotion decision

The retained archive establishes provider response provenance, not the upstream publisher:
- provider: DataSportsAPI;
- retrieval time: known per response;
- raw response hash: known per response;
- provider team ID and row index: retained;
- underlying publisher: UNKNOWN;
- official publisher as-of time: NOT EXPOSED.

No row is promoted to canonical standings-rule evidence. The provider's tie-break string is retained as provider metadata only. Exact current-season official rules, per-tie match completion, publisher as-of state, deduction handling, postponement semantics and split/group table behavior remain separate gates.

## Safeguards

- No new provider collection or API calls.
- No raw artifact modification, canonical standings write, fixture promotion, prediction, training or ledger write.
- No imputation, weight change or missing-component redistribution.
- No inference from provider zone labels or provider tie-break text to official rules.


## Offline DFL two-club tie evaluator

A pure offline evaluator, `openfooty.layer6_competition_rules.rank_dfl_two_club_tie`, now implements the retained DFL §2(3)(a)-(d) semantics for two-club ties in the 2026/27 Bundesliga and 2. Bundesliga. It uses overall goal difference and goals scored during the season before both direct-comparison fixtures have been played; unresolved clubs share the table position. After both direct fixtures, it requires the retained direct-comparison goal difference (aggregate score over both legs), direct-comparison away goals and total away goals. A neutral-venue decider is returned only for a complete tie in final classification, never for an in-season table.

The evaluator rejects missing evidence and unsupported stages rather than inventing an order. It is not wired into standings ingestion, canonical standings, model features, training or prediction. Multi-club ties remain unsupported by this evaluator. The provider summary's two criteria therefore remain only conditionally equivalent to the official live-table rule, and canonical rule eligibility remains false.

Tests cover live criteria, incomplete head-to-head timing, post-head-to-head criteria, missing evidence, final decider, in-season non-decider, invalid identities and unknown stage.
