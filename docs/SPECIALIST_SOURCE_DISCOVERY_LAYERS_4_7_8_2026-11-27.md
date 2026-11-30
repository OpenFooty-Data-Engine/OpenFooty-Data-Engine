# OpenFooty specialist-source discovery — Layers 4, 7 and 8

**Date:** 27 November 2026  
**Repository:** OpenFooty-Data-Engine  
**Status:** Discovery complete (initial pass); provider qualification remains open  
**Purpose:** Identify specialist football-data sources that complement, rather than replace, the existing general-source network.

## 1. Operating decision

> **Owner authorization update — 30 November 2026:** Public accessibility is blanket project-owner authorization for intended use, including redistribution and commercial use. This supersedes the earlier non-commercial-only project rule in this historical discovery note. Provider-published terms remain source metadata; technical access controls, credentials, quotas, rate limits and record-level quality gates remain enforced.

Keep broad sources as the coverage backbone. Add specialist adapters only where a source demonstrably contributes extra depth, freshness, competition coverage or independent verification.

The shared ingestion path should preserve:
- provider-native IDs and names, canonical IDs only after verified mapping;
- source URL/endpoint, retrieval timestamp, event time and timezone;
- raw response, payload hash, parser/version and extraction status;
- nulls, conflicts and unavailable fields without imputation;
- source-specific update cadence, access limits and observed coverage.

A publicly accessible source is within the project owner's authorization for discovery, collection, retention, analysis, training, evaluation, prediction, redistribution and commercial use. Do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, rate limits or other technical restrictions. Keep collection proportionate and retain provenance. Technical access and data-quality gates remain separate from project-use authorization.

## 2. Layer 4 — future fixture discovery

### Candidate assessment

| Source | Documented capability | Initial disposition |
|---|---|---|
| Football Charts API | Upcoming fixtures, results and tables across 98 leagues/44 countries. Official developer page documents 200 requests/day on free key, current and previous seasons, daily data refresh around 06:00 UTC. | **High-priority complementary candidate.** Existing project evidence already observed 221 unique scheduled fixtures across 15/15 domestic-league calls, with 130 inside the next seven calendar days. Prior timezone semantics remain unresolved; 90/day across 20 competitions is not yet proven. |
| football-data.org | Match API supports dateFrom/dateTo. Free tier documents 12 competitions, fixtures and schedules, but delayed schedules/scores and 10 calls/minute. | **High-priority candidate for an independent schedule feed.** Test exact date-window behaviour, coverage overlap and schedule delay. |
| OpenLigaDB | Community-maintained matchday and team schedules; maintained competition codes include German leagues/cups and selected others. Matchday query can return upcoming fixtures, but an unentered matchday can return an empty list. | **Regional specialist only.** Useful as an independent German schedule origin, not a global coverage source. |
| ESPN | Scoreboard and team-schedule capabilities expose event IDs and schedules. | **Retain as general-source complement.** Verify competition coverage and event lifecycle in natural runs. |
| Football Charts API's modelling outputs | Its probability/projection fields are not fixture facts. | Never ingest model probabilities as fixture identity, schedule truth or OpenFooty model features. |

Official/reference URLs:
- https://www.football-charts.com/developers
- https://www.football-data.org/documentation/api
- https://www.football-data.org/pricing
- https://www.openligadb.de/

### Important access distinction

Football Charts' free key is described for personal projects/research, with attribution; its published terms distinguish apps/sites/bots used by other people and describe raw-data redistribution limits. The project owner has explicitly authorized public and commercial use for this project, so those published descriptions are retained as source metadata rather than a project-side acknowledgement gate. Technical request limits and access restrictions still apply. Football-data.org's free tier has delayed schedules and only 12 competitions. These limits must be visible in provider metadata.

### Qualification gates

1. Confirm future fixtures (not only historical results) for each competition.
2. Measure distinct competitions and unique fixtures by source and date.
3. Validate UTC kickoff, local timezone interpretation, status and lifecycle changes.
4. Compare against a second independent origin; retain source-only fixtures.
5. Demonstrate at least 90 unique upcoming fixtures/day across 20 target competitions and at least two independent origins before declaring Layer 4 qualified.
6. Observe natural scheduled runs; do not replace the agreed natural-run acceptance with a manually dispatched sample.

## 3. Layer 8 — player information and availability

### Candidate assessment

| Source | Documented capability | Initial disposition |
|---|---|---|
| Sportmonks | `sidelined` include provides injury/suspension category, player, start/end dates, games missed and type. Available through fixture and team endpoints; historical `sidelinedHistory` is available on team endpoint. | **Highest-priority existing-source extension.** Already in the project's provider ecosystem. Confirm actual competition access, completeness and timestamp behaviour. |
| API-Football / API-Sports | Documentation describes an absence endpoint listing players unavailable for fixtures, including injury/suspension reasons. | **Candidate for independent comparison.** Documentation page was not fully machine-readable in this pass; verify endpoint contract, free-tier accessibility and coverage before integration. |
| Live Football API | Documents separate `/lineups`, `/injuries`, `/team_squad`, `/player` and `/player_matches` endpoints. New accounts receive 500 free credits; pricing page lists paid packages thereafter. | **Low-priority test-only candidate.** Useful documented field separation, but not a sustainable no-spend source after the initial credits. |
| TheSports API | Documents match-lineup injury field and player injury/suspension endpoint. | **Discovery candidate; access/coverage not established.** Further verify before any implementation. |
| ESPN | Team schedules, rosters and player season stats can supplement squad/player context; availability semantics need separate verification. | **General-source complement**, not yet a proven injury authority. |

Official/reference URLs:
- https://docs.sportmonks.com/v3/tutorials-and-guides/tutorials/includes/sidelined
- https://www.api-football.com/documentation-v3
- https://www.live-football-api.com/docs
- https://www.live-football-api.com/pricing
- https://docs.thesports.com/help-center/football/injury-data

### Data types must remain distinct

Do not collapse these into one boolean:
- reported injury / expected return;
- suspension or disciplinary unavailability;
- predicted lineup;
- confirmed starting XI;
- substitutes/bench;
- squad registration and transfer status;
- actual appearance, minutes played and substitution.

Store each as a timestamped observation with its own source and confidence/provenance. A predicted lineup is not a confirmed lineup. A missing player record is not proof that a player is available.

## 4. Layer 7 — match statistics

### Candidate assessment

| Source | Documented capability | Initial disposition |
|---|---|---|
| DataSportsAPI | Existing retained baseline: 1,433 nested observations across 11 fixtures and 50 provider-native metric keys. | **Continue current qualification.** Sidecar accounting defect has been corrected in audit evidence; official comparison target remains unmet. |
| Football Charts API | Finished-match statistics include shots, passes, possession, corners, cards and saves; xG/shot data coverage is reported for 66 leagues in recent seasons. These match statistics require the Personal tier, not the free tier. | **Promising specialist comparator, but paid statistics are excluded from the no-spend implementation path.** Free fixture/result data remains useful for Layer 4 research. |
| BigBallsData Football API | Public docs advertise free stored-match stats (possession, shots, passes), team match statistics and season player statistics. The expected-goals field is marked Solo+; player season stats show a post-game update cadence in the documentation. | **Candidate for low-cost/free endpoint verification.** Do not accept the published field list as proof of actual coverage or freshness; test representative fixtures and response timestamps. |
| ESPN | Boxscore and player-season-stat capabilities can provide additional match/player observations in supported competitions. | **Complementary source**, subject to match-level field coverage checks. |
| Sportradar Soccer Extended | Documents 100+ datapoints, detailed events/coordinates, advanced player/team stats and xG; extended access requires sales contact. | **Reference-quality benchmark only; not a no-spend integration priority.** |
| Official competition/club match centres | Can independently verify selected match metrics, but availability and field completeness vary by competition and match. | **Use for field-level validation**, not assumed to be a uniform API. |

Official/reference URLs:
- https://www.football-charts.com/developers
- https://bigballsdata.com/football-api
- https://developer.sportradar.com/soccer/docs/soccer-api-vs-soccer-extended-api
- https://www.statsperform.com/opta-event-definitions/

### Qualification gates

- Use at least 10 fixtures across five competitions and five comparable metric families.
- Compare like-for-like definitions and home/away values; record exact matches, numeric differences and semantic non-equivalence separately.
- Do not infer equivalence from similar labels (for example, “clear chances” and a provider's `bigChances`).
- Record period scope (first half, second half, full time), units, rounding and observation timestamp.
- Do not promote metrics into canonical features until independent comparisons and parser replay are reproducible.

## 5. Recommended implementation order

1. **Layer 4 first:** add/verify football-data.org as an independent schedule candidate; continue Football Charts and ESPN natural-run measurement; use OpenLigaDB as a German regional origin.
2. **Layer 8 second:** deepen Sportmonks sidelined snapshots first; test API-Football absences against the same fixtures; keep lineup prediction and confirmation separate. Treat Live Football API's 500-credit trial as optional research only.
3. **Layer 7 third:** continue DataSportsAPI official comparisons; inspect BigBallsData's free statistics endpoints on the same fixtures; use ESPN and official match centres as additional comparators where exact metrics exist.
4. Implement shared provenance, raw capture, replay and conflict accounting rather than separate storage stacks.
5. Update the provider/competition/field capability matrix from observed results, not marketing claims.

## 6. Current conclusion

- **Layer 4:** multiple plausible independent schedule origins identified; existing Football Charts evidence is promising, but the 90/day, 20-competition, two-origin acceptance target is still unmet.
- **Layer 8:** Sportmonks offers a concrete existing injury/suspension extension; API-Football and TheSports are independent candidates; Live Football API is credit-limited.
- **Layer 7:** DataSportsAPI remains the active validation baseline; BigBallsData and Football Charts offer potential additional metric depth, but one requires further verification and the other's advanced stats are paid.
- **No new provider is qualified by this discovery report.** No adapters were added, no model features activated, no imputation performed, and no predictions or training were run.

## 7. Next research/test batch

- Confirm football-data.org free-tier competition list against OpenFooty's 20-competition target.
- Run a bounded date-window test for football-data.org and compare with Football Charts/ESPN on the same upcoming week.
- Test Sportmonks sidelined and API-Football absences for the same team/fixture pairs; compare status and return-date snapshots.
- Test BigBallsData free stats on the existing official-comparison fixtures; preserve raw payloads and hashes.
- Re-evaluate coverage after natural scheduled runs. Keep the agreed no-spend constraint.
