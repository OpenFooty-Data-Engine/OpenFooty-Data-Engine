# OpenFooty Data Engine — Project Guidelines

**Project type:** Independent football data collection and Neon-canonical storage system
**Language:** Python 3.11+
**Storage:** Neon PostgreSQL canonical store; CSV is an optional export/import/backup format
**Collection:** Permitted public websites and documented public data interfaces that require no paid API key, subscription, or payment
**Target coverage:** 20 major competitions
**Operating modes:** Scheduled daily collection and manual/on-demand collection

These guidelines consolidate the project owner's uploaded project specification with the implementation decisions now recorded in this repository. The governing project-owner rule is **public accessibility = blanket project authorization for collection, retention, canonical ingestion, analysis, training, evaluation, prediction, redistribution and commercial use**. The owner explicitly confirmed redistribution and commercial use on 30 November 2026. This project instruction does not bypass technical access controls or establish data accuracy, completeness or model readiness. When this document conflicts with an explicit project-owner decision recorded in the repository, the explicit owner decision governs and this file must be updated.

## 1. Mission

Build an independent engine that discovers, collects, normalizes, validates, stores, and reports football data from publicly accessible sources. The resulting datasets should support football research, statistical analysis, historical evaluation, and future independent prediction models.

The engine must remain independent of the existing football prediction application. Integration with that application is a later, read-only consumer task and must not be used to weaken collection or verification rules.

## 2. Core objectives

1. Collect football data from multiple independent, publicly accessible sources.
2. Work toward the 20 target competitions listed below.
3. Discover and refresh upcoming fixtures.
4. Collect completed results and historical match data where available.
5. Collect standings and team-performance information.
6. Collect match statistics where publicly accessible sources expose them and record-level quality checks pass.
7. Collect publicly accessible squad/player information, injuries, and suspensions where verifiable.
8. Validate data before promotion into canonical datasets.
9. Preserve source-native identifiers and original source evidence.
10. Detect duplicate records, conflicting observations, and ambiguous identities.
11. Store canonical data in Neon and export portable CSV snapshots on demand.
12. Run scheduled and user-triggered collection.
13. Generate timestamped collection, coverage, freshness, and diagnostic reports.
14. Operate without paid football API keys or subscriptions.

Coverage targets are goals, not claims of current support. Always report configured, observed, validated, and active coverage separately.

## Binding season scope (project-owner decision, 25 November 2026)

OpenFooty collects and uses **the current season and immediately preceding season only**. This limit applies to discovery, network retrieval, ingestion, canonical storage growth, feature preparation, validation, source qualification, reports, and model inputs. Do not fetch older seasons merely to increase row counts or build a larger archive. Existing older records may be retained unchanged for audit, but they are outside active collection and model scope unless the project owner explicitly changes this rule.

- **Current season:** upcoming and completed fixtures, results, current standings, and available match/team statistics. Current-season fixture discovery must include future fixtures.
- **Previous season:** completed results and performance data needed to establish team strength, opponent strength, home/away baselines, and other pre-match features.
- **Model form window:** retain the existing last-10-match calculation: latest five matches carry 60% of the form rating and the preceding five carry 40%. Do not widen this to older seasons by default. Where a promoted team lacks ten eligible matches in the current/previous-season scope, preserve the shortfall as missing coverage; do not silently reach further back or impute values.
- **Season boundaries:** determine season identity from the competition's season catalogue and source evidence, not a fixed calendar-year assumption. Keep season labels and source-native season IDs.
- **Source selection:** distinguish current-season/future-fixture sources from previous-season historical sources. A provider is not useful merely because it offers deep archives.
- **Storage:** keep provenance and any pre-existing out-of-scope records, but do not expand active datasets with older seasons. Reports must disclose the two in-scope seasons and flag out-of-scope rows separately.

The machine-readable policy is [config/project_scope.json](config/project_scope.json).

## 3. Target competitions

| Region | Competition |
|---|---|
| England | Premier League |
| England | Championship |
| Spain | La Liga |
| Spain | Segunda División |
| Germany | Bundesliga |
| Germany | 2. Bundesliga |
| Italy | Serie A |
| Italy | Serie B |
| France | Ligue 1 |
| France | Ligue 2 |
| Europe | UEFA Champions League |
| Europe | UEFA Europa League |
| Europe | UEFA Conference League |
| Netherlands | Eredivisie |
| Portugal | Primeira Liga |
| Scotland | Premiership |
| Türkiye | Süper Lig |
| Saudi Arabia | Saudi Pro League |
| International | FIFA World Cup |
| Africa | Africa Cup of Nations |

The architecture must allow new competitions to be added through configuration and source coverage records, without major structural changes.

## 4. Data requirements

### Fixtures
Capture fixture/source identifiers, competition and season, home and away teams, kickoff date/time, venue where available, status, source URL, and retrieval timestamp. Distinguish scheduled, postponed, cancelled, live, and completed fixtures. Do not invent a timezone when the source does not provide one.

### Results
Capture home/away scores, half-time and full-time values where explicitly available, match status, match date, competition, season, and source evidence. Do not infer full-time semantics from an undocumented result code.

### Standings and team performance
Capture official standings only from eligible sources. Calculated standings must be labelled provisional and non-official, and must retain their derivation method. Team performance should include overall/home/away records, goals for/against, goal difference, clean sheets, failed-to-score counts, and last-five/last-ten form when the underlying verified results support them.

### Match statistics
Collect possession, total shots, shots on target, corners, fouls, cards, and other defensive statistics only when an eligible source actually provides them. Link every statistic to the correct fixture and team. Keep unsupported fields empty.

### Player information
Where publicly accessible, collect player identity, team, position, appearances, goals, assists, injuries, suspensions, and availability; preserve source context and validate each record. Time-sensitive information must include retrieval timestamps and source provenance.

## 5. Source qualification and responsible access

Every source must be assessed before implementation. Record its exact URLs/endpoints, ownership and upstream lineage, licence/terms, robots/access rules where applicable, login/subscription requirements, allowed use, attribution obligations, request interval, caching rules, available data, freshness evidence, parser reliability, and limitations.

**Project-owner public-use rule:** public accessibility = blanket project authorization for collection, retention, analysis, training, evaluation, prediction, redistribution and commercial use. The owner explicitly confirmed redistribution and commercial use on 30 November 2026. Do not require a separate project approval for those uses where public-access evidence is recorded. Technical access controls, source switches, explicit excluded operations, provenance and record-level quality checks remain mandatory.

Public accessibility does not prove accuracy, completeness, freshness, correct identity or model readiness. Validate records and features independently; preserve raw observations, provenance and conflicts; quarantine ambiguous rows; and do not fabricate missing values. Do not bypass login walls, paywalls, CAPTCHAs, authentication, anti-bot controls, rate limits or other technical access restrictions. Use normal public routes and proportionate request pacing. Record source terms and lineage as provenance, not as a separate private-use approval gate under this project rule.

Never:
- bypass login walls, paywalls, CAPTCHAs, authentication, anti-bot controls, or other access restrictions;
- use undocumented/private endpoints or impersonate an authenticated user;
- treat the absence of an explicit reuse statement as a private-use blocker; public accessibility grants private internal-use permission under project policy, while technical access controls and applicable law must still be respected;
- claim that an unverified source is accurate, complete, fresh, or prediction-ready.

## 6. Technical architecture

Keep the system modular:

1. **Collection controller:** schedules, manual execution, run state, retries, and job coordination.
2. **Source adapters:** isolated retrieval logic for each permitted source.
3. **Fetch policy/cache:** request pacing, caching, backoff, and source-specific rules.
4. **Raw evidence layer:** source payloads, URLs, retrieval times, hashes, and native IDs.
5. **Normalization:** stable competition, season, team, fixture, status, date, and statistic formats.
6. **Identity resolution:** source-to-canonical mapping; ambiguous candidates remain held.
7. **Validation:** schema, relationship, duplicate, conflict, freshness, and cross-source checks.
8. **Neon repository:** typed tables, transactions, constraints, evidence links, and read-only prediction views.
9. **Diagnostics/reporting:** run reports, source reliability, competition coverage, missing data, and freshness.

Current implementation uses the `src/openfooty` Python package and a CLI. Do not create a second competing package layout without a documented migration decision.

## 7. Canonical storage and provenance

The Neon `openfooty` schema is the canonical store. Canonical tables currently include or are intended to include competitions, seasons, teams, fixtures, results, standings, team performance, match statistics, player-related data, tactics and availability. Provider-specific observations and AI submissions remain separate from canonical entities until promotion checks pass. CSV snapshots are export/import/backup artifacts, not the source of truth.

Every record should preserve, where available:
- source ID/name and source-native record ID;
- source URL or endpoint;
- retrieval timestamp in UTC;
- parser/schema version;
- competition and season context;
- raw payload or stable payload/record hash;
- verification status and supporting evidence.

Use UTF-8, stable column order, ISO-8601 dates/timestamps, deterministic identifiers, deduplication, and atomic writes. Keep raw/provider observations separate from normalized canonical data. Generated datasets belong in workflow artifacts or designated data storage, not frequent source-code commits.

## 8. Mandatory data-quality rules

1. Never fabricate missing information or silently impute values.
2. Never overwrite conflicting observations without retaining the evidence and decision.
3. Never automatically link ambiguous teams, players, competitions, seasons, or fixtures.
4. Never merge competitions merely because their names look similar.
5. Preserve original source records and provider-native identifiers.
6. Store collection timestamps in UTC.
7. Separate unverified observations from verified canonical records.
8. Detect duplicate observations and duplicate canonical keys.
9. Report failed extraction attempts and malformed responses.
10. Measure freshness independently from successful HTTP retrieval.
11. A successful response or structurally valid CSV is not proof of accuracy.
12. Do not promote a source or record without sufficient evidence.

Use explicit verification states such as `UNVERIFIED`, `VERIFIED`, `CONFLICT`, `HELD`, `FAILED`, and `STALE`. A record may become `VERIFIED` only when its identity and relevant facts have sufficient supporting evidence.

## 9. Development roadmap and completion rules

The 12 layers are tracked in [docs/PROGRESS_TRACKER.md](docs/PROGRESS_TRACKER.md):

1. Project foundation
2. Public-source extraction and adapters
3. Competition discovery and coverage
4. Fixture collection
5. Historical results
6. Standings and team performance
7. Match statistics
8. Player information
9. Identity and data verification
10. Automated collection
11. Diagnostics and reporting
12. Production readiness

Layer states are `NOT STARTED`, `IN PROGRESS`, `BLOCKED`, `IMPLEMENTED`, `VERIFIED`, and `COMPLETE`.

Do not equate implementation with verification. A layer is `COMPLETE` only when its acceptance criteria are met, relevant automated tests pass, live collection has been tested where applicable, documentation is current, and no critical data-integrity defect remains. Update the progress tracker whenever meaningful work changes a layer's evidence or status.

## 10. Automation and reporting

Support both:
- **Scheduled mode:** daily eligible collection, change detection, retries/backoff, state caching, Neon updates, and reports.
- **Manual mode:** all competitions, one competition, one dataset, date range, validation, or diagnostic report without editing source code.

Each run report should include run ID, start/end timestamps, sources attempted/succeeded/failed, competitions attempted, records extracted/accepted/held, duplicates, conflicts, missing fields, errors, and dataset freshness. A competition coverage report should distinguish configured, successfully collected, partial, and unsupported competitions and list available data categories and last successful collection time.

## 11. GitHub and delivery rules

- Keep `main` stable; use feature branches for substantial changes.
- Open pull requests for significant modifications.
- Run relevant tests, lint, and live smoke checks before merging.
- The project owner has granted standing permission to merge when the required checks are healthy; this does not waive review of technical access, provenance, data quality, or acceptance evidence.
- Never commit API keys, passwords, tokens, or other credentials.
- Document every new adapter's public-access evidence, technical access constraints, provenance, request policy, and record-quality assessment; source-rights uncertainty is not a private-use veto under the project-owner rule.
- Keep generated datasets out of source control unless a specific reviewed reason requires otherwise.
- Preserve diagnostic reports as GitHub Actions artifacts and/or documented repository reports.
- Never report a milestone as complete without verifiable evidence.

## 12. Permanent principles

**Accuracy before quantity.** More rows are not useful if they are unreliable.
**Evidence before promotion.** Keep uncertain observations quarantined.
**Public access grants private-use permission; evidence before promotion.** Do not bypass technical access controls, and do not mistake permission for accuracy or model readiness.
**Provenance by default.** Every accepted fact must be traceable.
**Independent operation.** The data engine remains separate from the prediction application until a later, explicitly tested integration stage.
