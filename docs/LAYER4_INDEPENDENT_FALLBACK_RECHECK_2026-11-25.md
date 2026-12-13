# Layer 4 — independent fallback source recheck

**Review date:** 25 November 2026  
**Purpose:** update the no-cost future-fixture candidate screen under the project-owner rule: **public accessibility = blanket permission for private internal use**.  
**Scope:** public documentation and one bounded, unauthenticated read of the American Soccer Analysis (ASA) API. No new account, API key, paid plan, or upstream provider credential was created or used.

## Governing use rule

Publicly accessible data may be collected, retained, ingested, analyzed, used for private research, training, evaluation and prediction under the project rule. Do not treat absence of an explicit AI-training clause, a restrictive lifecycle label, or missing source-specific approval as a private-use veto. This does not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks, rate limits or other technical access restrictions. Preserve publisher attribution/licence metadata as provenance. Public redistribution and commercial use remain separate decisions.

Permission is not data quality: source independence, stable IDs, target competition coverage, freshness, fixture identity, kickoff accuracy, lifecycle semantics and score agreement remain acceptance requirements.

## Candidate results

| Candidate | Public access and cost | Future fixtures | Current 20-target overlap | Decision |
|---|---|---|---:|---|
| ESPN public scoreboard | No key; direct public scoreboard endpoint | Seven competitions in the merged adapter; first natural seven-competition artifact still pending | 7 configured competitions | Existing primary replacement candidate; quarantine only pending natural-run validation |
| StrikerAPI Free | Account + API key; published free tier 500 credits/month, no card; 60 requests/minute (reduced to 10 below 100 credits) | Documented `get_schedule(days=...)` and date-window `list_games` | 12 advertised target competitions | Strongest documented broad free-tier candidate, but upstream lineage is not disclosed and no account/key has been created; not yet proven independent |
| football-data.org Free | Account + `X-Auth-Token`; €0 tier, 12 competitions, delayed schedules/scores, 10 calls/minute | Official API documents current-season competition matches and a match resource | 10 of 20 target competitions | Potential coverage fallback; no account/token or live request. Test only after owner authorizes use of an existing or newly created free token |
| American Soccer Analysis | Public HTTPS JSON; no API key/auth; API documentation states CC BY-SA 4.0 | `GET /mls/games?status=PreMatch&start_date=...&end_date=...` | 0 of the current 20 targets (MLS/NWSL/USL focus) | No-key regional candidate, not a fallback for the current target list |

### American Soccer Analysis — live bounded probe

Official documentation: https://app.americansocceranalysis.com/api/v1/__docs__/  
OpenAPI document: https://app.americansocceranalysis.com/api/v1/openapi.json  
Probe URL: https://app.americansocceranalysis.com/api/v1/mls/games?status=PreMatch&start_date=2026-11-25&end_date=2026-12-02

The API documentation exposes `/mls/games`, and the live bounded request returned HTTP 200 with **8** records in the 25 November–2 December 2026 window. All eight had `status=PreMatch`, provider-native `game_id`, home/away team IDs and UTC kickoff fields. The returned games were scheduled for 28–29 November 2026. This updates the earlier 25 November research note that reported zero future MLS fixtures; that earlier observation was a snapshot, not a permanent endpoint limitation.

Limitations:
- The eight observed fixtures are MLS matches, outside the current 20 target competitions.
- This one-week sample is below the project's minimum source acceptance threshold (30 upcoming fixtures across at least five target competitions, plus 30 completed results).
- The response did not provide a source-native per-record last-updated timestamp. Retrieval time and payload hash must be captured in any future probe.
- No team-name mapping, official schedule reconciliation or full-season coverage claim was made.

### football-data.org — free-tier coverage recheck

Official pricing: https://www.football-data.org/pricing  
Official coverage: https://www.football-data.org/coverage  
API reference: https://www.football-data.org/documentation/api

The current published Free plan is €0/month, advertises 12 competitions, fixtures, delayed schedules and scores, league tables, and 10 calls/minute. Its Free coverage page overlaps these ten OpenFooty targets: Premier League, Championship, La Liga, Bundesliga, Serie A, Ligue 1, UEFA Champions League, Eredivisie, Primeira Liga and FIFA World Cup.

The API requires an account token in the `X-Auth-Token` request header. No account or token was created, and no live API request was made. Delayed schedules, rate limits, actual source IDs, lifecycle changes and the source's record-level independence remain to be measured before use.

### StrikerAPI — prior documented review retained

The existing source review records a free tier with 500 credits/month and no card, documented future schedules, and advertised coverage of 12 target competitions. It requires an account and API key. Its provider documentation does not identify record-level upstream lineage and describes mutable records without a revision history. It remains a promising free-tier candidate, but independence is unproven. No account or key has been created.

## Acceptance gate and next action

No fallback is accepted yet. A candidate must provide at least 30 upcoming fixtures across five or more target competitions and 30 completed results, then pass exact ordered-pairing, UTC kickoff and completed-score reconciliation (targets: at least 99% pairing, 98% kickoff where exact times are published, and 99% score agreement). Preserve source-native IDs, timestamps, payload hashes, pagination boundaries, lifecycle changes, missing values and conflicts.

1. Wait for the next natural ESPN and combined-collection schedules after PRs #659 and #660; do not manually dispatch or rerun collectors to simulate natural acceptance.
2. If an existing football-data.org token is available, test it only through the documented Free tier and within its 10-call/minute limit. Otherwise ask the owner before creating an account or token.
3. Request owner authorization before creating a StrikerAPI account/key; do not activate any paid plan or wallet.
4. Keep ASA as a future North American coverage lead, not a current 20-target fallback.

**Result:** discovery updated; no source promoted, no source switch changed, no account or credential created, and no model or prediction behaviour changed.
