# Specialist-source follow-up — Layers 4, 7 and 8

**Review date:** 27 November 2026  
**Purpose:** Continue the specialist-source programme using GitHub evidence and alternative research access while Firecrawl is unavailable.  
**Research routes:** Exa search/fetch and the GitHub repository/Actions API. No Firecrawl requests were made.  
**Status:** Documentation recheck completed; no new provider qualified and no new live provider calls made.

## Executive decisions

1. **Layer 4 — Football Charts timezone evidence is stronger than the earlier audit recorded.** Its current developer page and OpenAPI description explicitly state that API dates and times are UTC. The scheduled fixture example exposes `match_date` and `time`; the completed-results example additionally exposes `kickoff_utc`. Revise the gap from “timezone semantics undocumented” to “UTC contract documented; scheduled-row parser/date-boundary and cross-competition behaviour still require empirical verification.” Preserve raw values and do not claim all rows are prediction-ready.
2. **Layer 8 — SoccersAPI is a potentially useful three-layer specialist candidate, but its Free plan is limited to three dashboard-selected leagues.** First-party documentation lists fixture schedules, lineups, bench, sidelined players and match statistics on Free. The exact request allowance is account/dashboard-specific and not published as a fixed number in the reviewed documentation. A key is required. It is not a broad 20-competition solution.
3. **Layer 4/7 — GOAL API remains a candidate only.** Its public pricing page did not expose the numeric free quota in the retrieved page, and its terms place restrictions on authentication, quotas, bulk extraction and rights in underlying data. Do not create an account or infer an allowance from third-party summaries.
4. **Layer 7 — continue DataSportsAPI official field comparisons from retained raw snapshots.** The Saudi Pro League audit in PR #839 adds a separate 8/8 exact scalar comparison across possession, shots on goal, fouls and yellow cards. Keep it as a separately identified sample until the consolidated denominator is rebuilt.
5. **Layer 8 — deepen existing Sportmonks sidelined capability before adding another paid dependency.** The existing source-discovery report already identifies Sportmonks sidelined/history as the highest-priority existing-source extension. Only test if the project already has an authorized usable credential; do not create a new account or purchase.

## 1. Layer 4 — future fixtures

### Football Charts documentation recheck

First-party references:
- https://www.football-charts.com/developers
- https://api.football-charts.com/api/v1/openapi.json
- https://www.football-charts.com/terms

The developer page describes a no-key REST allowance of 25 requests/day and 20/minute per IP. A free key is described as 200 requests/day after email confirmation (100/day before confirmation), with current and previous seasons and personal-project use. The OpenAPI document independently states that all API dates and times are UTC. Its `/leagues/{league}/fixtures/` example contains `match_date`, `time` and `status`; the results example contains an explicit `kickoff_utc` field. Per-match advanced statistics (xG, shots, passes, possession, corners, cards and saves) are documented as paid-plan data, not part of the no-key/free fixture path.

### Evidence retained from the 27 November natural run

The existing audit records:
- 15/15 no-key league requests successful.
- 253 unique provider fixture keys; zero duplicate rows.
- 134 fixture rows in the 27 November–3 December source-calendar window.
- Daily distribution: 13, 53, 40, 7, 1, 16 and 4; peak 53; no day reached 90.
- The endpoint's scheduled fixture example does not expose an explicit UTC-offset field; the documentation's global UTC statement is the contract evidence.
- Three official-club checks already support UTC interpretation for three sampled fixtures across three countries. They do not independently prove every league's timezone/date-boundary behaviour.

### Updated interpretation and work

- Treat UTC as documented by the provider, not as an unverified assumption.
- Add parser tests that preserve `match_date` and `time` exactly, normalize only under the documented UTC contract, and test date-boundary behaviour.
- Empirically compare scheduled rows from multiple leagues with official schedules, including fixtures near midnight UTC and DST transition periods where available.
- Record whether the scheduled response includes a native stable match ID. The example uses a slug; do not silently equate slug identity with a permanent provider ID.
- Continue the natural scheduled collector. Do not spend extra requests or manually dispatch merely to manufacture acceptance evidence.
- Measure the deduplicated union by UTC calendar date across Football Charts, ESPN, football-data.org and the existing qualification sources. Do not count observations, mirror sources or unknown lifecycle rows as unique verified fixtures.
- Keep the 90 unique fixtures/day, 20 target competitions and two independent upstream-origin gates open.

## 2. Layer 8 — player availability

### SoccersAPI Free candidate

First-party references:
- https://docs.soccersapi.com/guides/plans-and-data-access/
- https://docs.soccersapi.com/fixtures/
- https://docs.soccersapi.com/guides/errors-and-request-limits/
- https://soccersapi.com/pricing

The public plan guide states:
- Free plan: three leagues selected in the account dashboard.
- Free includes the Standard datasets.
- Fixture schedules, lineups, bench, match sidelined players, statistics, team squads and team sidelined operations are listed as Free-capable operations/datasets.
- League and match coverage still varies. A successful response with an empty dataset is not proof that the player is available.
- API key authentication is required. The exact request allowance is exposed in the account dashboard/response metadata; the reviewed public documentation did not provide a fixed numeric Free quota.

This is a useful specialist adapter candidate for three carefully selected competitions, not a substitute for 20-competition coverage. If the owner supplies a key, test the three selected leagues against the same fixture/team sample already used by DataSportsAPI and Sportmonks. Keep injury reports, suspension records, predicted lineups, confirmed XI, bench, squad registration and appearances as distinct evidence types. Preserve timestamps and validity intervals. Stop on 401/403/429 as appropriate; never retry around limits.

### Existing-source priority

Sportmonks' documented sidelined and sidelined-history includes remain the preferred first test because Sportmonks is already in the project's provider ecosystem. Verify whether an authorized project credential is already available before any calls. No account creation or paid upgrade is part of this work.

### Next natural snapshots

- Inspect the scheduled FPL snapshot after its 27 November 23:00 UTC run (28 November 02:00 EAT).
- Inspect the DataSportsAPI squad snapshot after its 28 November 04:00 UTC run (07:00 EAT).
- Compare only overlapping teams/competitions and preserve each retrieval timestamp. A player with no injury object remains UNKNOWN/NOT_REPORTED, not AVAILABLE.
- Require repeated pre-kickoff observations and official corroboration before estimating availability impact. No player-impact score is ready.

## 3. Layer 7 — match statistics

### New evidence

PR #839 is merged and adds the Al-Ahli v Al-Nassr Saudi Pro League audit:
- 8/8 home/away scalar values exact.
- Four metric families: possession, shots on goal, fouls and yellow cards.
- xG excluded because metric methodology was not established as equivalent.
- Big chances excluded because definitions were not verified as equivalent.
- Passing accuracy excluded because the official denominator was not exposed.
- Raw provider response, official reference, retrieval timestamp and hashes are retained in the PR evidence.

Keep this 8/8 result as a separate fixture/competition sample until the consolidated audit explicitly de-duplicates and recomputes all denominators. Do not merge it into the previous 40-scalar denominator by assertion.

### Specialist candidate findings

SoccersAPI's public documentation lists match statistics among Free datasets, but its Free plan only covers three selected leagues and requires an API key. It could be considered for a bounded same-fixture comparison if the owner supplies a key.

Football Charts per-match advanced statistics remain paid-plan data and are excluded from the no-spend implementation path.

GOAL API documentation describes match statistics and lineups, but its official pricing page did not expose the numeric free allowance in the retrieved content. The November 2026 terms say access is key-based, quota-bound, and that the provider does not grant rights in underlying sports data; they also prohibit exceeding quotas or bulk extraction beyond the plan. Keep it unqualified pending a clear official quota/coverage confirmation and owner authorization.

### Next work

- Continue the deterministic, stratified sample from the 11 retained DataSportsAPI raw fixture responses; do not spend provider calls to enlarge the sample.
- Target at least 10 fixtures across five competitions and five comparable metric families, if retained evidence supports it.
- Record source-native key, definition, period, unit, home/away values, official URL, retrieval timestamp, raw hash and exact denominator.
- Keep xG excluded unless the methodology is documented and comparable. Keep semantic mismatches, missing official values and provider conflicts separate.
- Use official match centres for corroboration; do not infer team allocation from individual player events.

## 4. Execution order

1. **28 November natural fixture qualification:** inspect date-balanced pagination, the per-date deduplicated union, status/lifecycle, timezone-normalized scheduled rows, raw hashes and artifact publication. No manual dispatch.
2. **28 November natural availability collection:** inspect FPL and DataSportsAPI snapshots; compare freshness and status changes on overlapping teams; check official pre-kickoff corroboration.
3. **28 November natural statistics collection:** inspect the DataSportsAPI statistics artifact and extend official comparisons from retained fixtures.
4. **Offline Layer 7 consolidation:** build the deterministic stratified sample and recompute the denominator including the Saudi sample without double counting.
5. **Credential-gated candidates:** if the owner supplies a key, qualify SoccersAPI on at most three selected leagues; only consider GOAL API after its official Free quota and coverage are verified. No accounts, keys or paid tiers are created by this workflow.
6. **Capability matrix:** record configured, observed, non-empty, identity-valid, time-valid, official-checked and feature-ready coverage separately.

## 5. Non-negotiable safeguards

- Public accessibility remains blanket permission for private internal research, collection and retention under the agreed project rule; this does not override technical access controls or a provider's account/plan limits.
- No bypassing authentication, paywalls, rate limits, CAPTCHAs or anti-bot controls.
- No raw-data redistribution or public app use beyond the applicable provider/rights terms.
- No imputation, zero substitution, silent correction or conflation of missing with available.
- No source promotion, canonical feature activation, training, scoring or prediction from this research update.
- Preserve model weights and the ten-match latest-five 60% / preceding-five 40% split.

## Research references

- Football Charts developer page and OpenAPI: https://www.football-charts.com/developers ; https://api.football-charts.com/api/v1/openapi.json
- Football Charts terms: https://www.football-charts.com/terms
- SoccersAPI plans: https://docs.soccersapi.com/guides/plans-and-data-access/
- SoccersAPI fixture/lineup/sidelined/statistics operations: https://docs.soccersapi.com/fixtures/
- SoccersAPI rate-limit behaviour: https://docs.soccersapi.com/guides/errors-and-request-limits/
- GOAL API terms and pricing: https://goal-api.com/terms ; https://goal-api.com/pricing
- Existing OpenFooty specialist-source discovery: docs/SPECIALIST_SOURCE_DISCOVERY_LAYERS_4_7_8_2026-11-27.md
- Existing 27 November Layer 4/7/8 execution audit: docs/PRIORITY_EXECUTION_AUDIT_LAYERS_4_7_8_2026-11-27.md
- Existing Layer 7 statistics issue: https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/834
- Governing fixture-source priority: https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/654
